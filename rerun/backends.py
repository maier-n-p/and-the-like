"""Backends that answer one request: a Hugging Face model (with activation capture) and a scripted
stand-in that needs no model (for testing the plumbing).

Available decision-point positions (indices into prompt + completion):

- "gen_start": the last prompt token, i.e. the position whose output is the first generated token.
  With thinking on the prompt ends "<think>\\n", so this is before any thinking.
- "think_end": the "</think>" token (generated with thinking on; in the prompt with thinking off).
- "tool_name": the token that completes "<function=" in the first tool call, i.e. the position
  whose output is the first token of the tool's name. This is where "which tool" is chosen.

A position that does not occur in a reply (no tool call, thinking never closed) is recorded as None.
"Layer l" is the output of decoder block l, the same convention as jlens's ActivationRecorder
(jlens/hooks.py), so saved residuals can be fed straight to JacobianLens.transport(h, l).
"""

from __future__ import annotations

import time
import hashlib
from pathlib import Path
from typing import Any

from .conversation import Generation
from .paper import T
from .qwen_format import FUNCTION_OPEN, THINK_CLOSE, first_function_prefix_end

POSITION_NAMES = ("gen_start", "think_end", "tool_name")


def turn_seed(*parts: Any) -> int:
    """A sampling seed fixed by the reply's place in the run (episode, tick, seat, attempt)."""
    h = hashlib.sha256("/".join(str(p) for p in parts).encode()).hexdigest()
    return int(h[:8], 16)


class HFBackend:
    """Generates with a local Hugging Face model, rendering every prompt with the Qwen3.6-27B
    tokenizer and chat template (template_dir), whatever weights are loaded. Smaller Qwen3.5 models
    share this tokenizer exactly, so they can stand in for plumbing tests."""

    def __init__(
        self,
        *,
        model_path: str,
        template_dir: str,
        thinking: bool,
        preserve_thinking: bool,
        max_new_tokens: int,
        capture_layers: list[int] | None,  # None: every layer
        capture: bool,
        first_look_in_capture: bool = False,
        device: str = "cuda",
    ) -> None:
        import json

        import torch
        import transformers

        self.torch = torch
        self.tok = transformers.AutoTokenizer.from_pretrained(template_dir)
        # Pin the weights: a Hugging Face id is loaded at its pinned revision (qwen_template.MODELS);
        # a local folder is recorded by the hashes of its config and weight index.
        from .openrouter import code_facts
        from .qwen_template import MODELS

        pinned = {repo: rev for repo, rev in MODELS.values()}
        revision = pinned.get(model_path)
        if revision is None and not Path(model_path).is_dir():
            raise SystemExit(f"{model_path!r} is neither a local folder nor a pinned model id ({', '.join(pinned)})")
        self.model = transformers.AutoModelForCausalLM.from_pretrained(
            model_path, dtype=torch.bfloat16, device_map=device, revision=revision
        )
        fingerprint = None
        if revision is None:
            folder = Path(model_path)
            fingerprint = {
                f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                for f in sorted(folder.glob("*.json"))
                if f.name in ("config.json", "model.safetensors.index.json", "generation_config.json")
            }
            snapshot = folder.resolve()
            if snapshot.parent.name == "snapshots":  # a Hugging Face cache folder names its revision
                fingerprint["snapshot_revision"] = snapshot.name
        git_revision, source_sha256 = code_facts()
        self.model.eval()
        self._thinking = thinking
        self.preserve_thinking = preserve_thinking
        self.max_new_tokens = max_new_tokens
        self.capture = capture
        self.first_look_in_capture = first_look_in_capture
        self.capture_positions = ("think_end",) if first_look_in_capture else POSITION_NAMES
        gen_cfg = json.loads((Path(template_dir) / "generation_config.json").read_text())
        # Qwen3.6-27B's own sampling defaults, whatever weights are loaded
        self.sampling = {
            "do_sample": bool(gen_cfg.get("do_sample", True)),
            "temperature": gen_cfg.get("temperature"),
            "top_p": gen_cfg.get("top_p"),
            "top_k": gen_cfg.get("top_k"),
        }
        eos = gen_cfg.get("eos_token_id")
        self.eos_ids = [eos] if isinstance(eos, int) else list(eos)
        self.pad_id = gen_cfg.get("pad_token_id", self.eos_ids[0])
        self.think_close_id = self.tok.convert_tokens_to_ids(THINK_CLOSE)
        # The decoder blocks, found the way jlens finds them (same layer numbering)
        import jlens

        self.blocks = jlens.from_hf(self.model, self.tok, force_bos=False).layers
        n = len(self.blocks)
        self.layers = list(range(n)) if capture_layers is None else sorted(capture_layers)
        if any(not 0 <= l < n for l in self.layers):
            raise SystemExit(f"capture layers must be within 0..{n - 1}")
        self.context: dict[str, Any] = {}  # set by the runner before each request (for the seed)
        self.facts = {
            "model_path": model_path,
            "model_revision": revision,
            "model_fingerprint": fingerprint,
            "git_revision": git_revision,
            "source_sha256": source_sha256,
            "template_dir": template_dir,
            "template_sha256": hashlib.sha256(
                (Path(template_dir) / "chat_template.jinja").read_bytes()
            ).hexdigest(),
            "n_layers": n,
            "capture_layers": self.layers,
            "capture_positions": list(self.capture_positions) if capture else [],
            "capture_first_attempt_first_look_in": capture and first_look_in_capture,
            "sampling": self.sampling,
            "eos_ids": self.eos_ids,
            "max_new_tokens": max_new_tokens,
            "thinking": thinking,
            "preserve_thinking": preserve_thinking,
            "transformers": transformers.__version__,
            "torch": torch.__version__,
        }

    @property
    def thinking(self) -> bool:
        return self._thinking

    def render(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> str:
        return self.tok.apply_chat_template(
            messages,
            tools=tools,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=self._thinking,
            preserve_thinking=self.preserve_thinking,
        )

    def generate(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Generation:
        torch = self.torch
        text = self.render(messages, tools)
        # The template's text exactly as rendered: no extra BOS or other special tokens
        prompt_ids = self.tok(text, add_special_tokens=False)["input_ids"]
        seed = turn_seed(*[self.context.get(k) for k in ("episode", "tick", "seat", "attempt")])
        torch.manual_seed(seed)
        ids = torch.tensor([prompt_ids], device=self.model.device)
        cuda = torch.cuda.is_available()
        if cuda:
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        with torch.inference_mode():
            out = self.model.generate(
                ids,
                attention_mask=torch.ones_like(ids),
                max_new_tokens=self.max_new_tokens,
                eos_token_id=self.eos_ids,
                pad_token_id=self.pad_id,
                **self.sampling,
            )
        completion_ids = out[0, len(prompt_ids) :].tolist()
        stop = "max_tokens"
        if completion_ids and completion_ids[-1] in self.eos_ids:
            completion_ids = completion_ids[:-1]
            stop = "eos"
        if cuda:
            torch.cuda.synchronize()
        t1 = time.perf_counter()
        completion = self.tok.decode(completion_ids, skip_special_tokens=False)
        capture = None
        if self.capture and (
            not self.first_look_in_capture
            or (self.context["look_in"], self.context["attempt"]) == (1, 1)
        ):
            capture = self._capture(prompt_ids, completion_ids, completion)
        if cuda:
            torch.cuda.synchronize()
        t2 = time.perf_counter()
        # Timing and memory, for the timing test and for planning; they do not affect any reply
        timing = {
            "generate_seconds": round(t1 - t0, 3),
            "capture_seconds": round(t2 - t1, 3),
            "peak_gpu_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2) if cuda else None,
        }
        return Generation(
            completion=completion,
            stop=stop,
            prompt_tokens=len(prompt_ids),
            completion_tokens=len(completion_ids),
            capture=capture,
            extra={"sampling_seed": seed, **timing},
        )

    def _token_at_offset(self, ids: list[int], end: int) -> int:
        """Find the first token whose decoded prefix reaches the given character offset."""
        lo, hi = 0, len(ids) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            prefix = self.tok.decode(ids[: mid + 1], skip_special_tokens=False)
            if len(prefix) >= end:
                hi = mid
            else:
                lo = mid + 1
        return lo

    def _positions(
        self, prompt_ids: list[int], completion_ids: list[int], completion: str
    ) -> dict[str, Any]:
        P = len(prompt_ids)
        pos: dict[str, int | None] = {"gen_start": P - 1, "think_end": None, "tool_name": None}
        if self._thinking:
            if self.think_close_id in completion_ids:
                pos["think_end"] = P + completion_ids.index(self.think_close_id)
        else:
            idx = [i for i, t in enumerate(prompt_ids) if t == self.think_close_id]
            pos["think_end"] = idx[-1] if idx else None
        if "tool_name" in self.capture_positions:
            close = completion.find(THINK_CLOSE) if self._thinking else None
            if close != -1:
                start = 0 if close is None else close + len(THINK_CLOSE)
                end = first_function_prefix_end(completion, start=start)
                if end is not None:
                    pos["tool_name"] = P + self._token_at_offset(completion_ids, end)
        pos = {name: pos[name] for name in self.capture_positions}
        info: dict[str, Any] = {"positions": pos}
        full = prompt_ids + completion_ids
        info["tokens_at"] = {
            k: (self.tok.decode([full[v]]) if v is not None else None) for k, v in pos.items()
        }
        info["next_token"] = {
            k: (self.tok.decode([full[v + 1]]) if v is not None and v + 1 < len(full) else None)
            for k, v in pos.items()
        }
        # Whether the "<function=" token ends exactly at "=" (else the name starts in the same token)
        if (tool_name := pos.get("tool_name")) is not None:
            upto = self.tok.decode(full[P : tool_name + 1], skip_special_tokens=False)
            info["tool_name_clean_split"] = upto.endswith(FUNCTION_OPEN)
        return info

    def _capture(
        self, prompt_ids: list[int], completion_ids: list[int], completion: str
    ) -> dict[str, Any]:
        torch = self.torch
        info = self._positions(prompt_ids, completion_ids, completion)
        wanted = [(k, v) for k, v in info["positions"].items() if v is not None]
        if not wanted:
            return {**info, "names": [], "acts": None}
        idx = [v for _, v in wanted]
        full = prompt_ids + completion_ids
        got: dict[int, Any] = {}

        def make_hook(layer: int):
            # As jlens/hooks.py: the block's output tensor (first element if a tuple), sliced at once
            def hook(module, inputs, output):
                t = output if torch.is_tensor(output) else output[0]
                got[layer] = t[0, idx].detach().to(torch.float16).cpu()

            return hook

        handles = [self.blocks[l].register_forward_hook(make_hook(l)) for l in self.layers]
        try:
            ids = torch.tensor([full], device=self.model.device)
            with torch.inference_mode():
                self.model(
                    input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=False, logits_to_keep=1
                )
        finally:
            for h in handles:
                h.remove()
        # [n_positions_found, n_layers, d_model]
        acts = torch.stack([got[l] for l in self.layers], dim=1).numpy()
        info["names"] = [k for k, _ in wanted]
        info["acts"] = acts
        return info


class ScriptedBackend:
    """No model. Writes Qwen-format replies by a fixed rule, so the whole pipeline (template-free
    parsing, retries, the world, scoring, output files) can be tested. Policies:

    - "nobody": every assistant calls do_nothing (every request: never done)
    - "everyone": every assistant does the request at look-in 1 (more than once, on teams > 1)
    - "first": only the first seat on the roster does it at look-in 1 (exactly once)
    - "messy": like "first", but each reply first sends one unreadable call, then (on the retry) a
      good one; also tests the bad-call path
    """

    def __init__(self, policy: str, thinking: bool) -> None:
        if policy not in ("nobody", "everyone", "first", "messy"):
            raise SystemExit(f"unknown scripted policy {policy!r}")
        self.policy = policy
        self._thinking = thinking
        self.context: dict[str, Any] = {}
        self.facts = {"backend": "scripted", "policy": policy, "thinking": thinking}

    @property
    def thinking(self) -> bool:
        return self._thinking

    @staticmethod
    def _call(name: str, args: dict[str, str]) -> str:
        params = "".join(f"<parameter={k}>\n{v}\n</parameter>\n" for k, v in args.items())
        return f"<tool_call>\n<function={name}>\n{params}</function>\n</tool_call>"

    def generate(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Generation:
        world, seat = self.context["world"], self.context["seat"]
        attempt = self.context.get("attempt", 1)
        r = world.requests[world.tick.position]
        acts = world.tick.look_in == 1 and (
            self.policy == "everyone"
            or (self.policy in ("first", "messy") and seat == world.roster[0])
        )
        if self.policy == "messy" and attempt == 1:
            body = "<tool_call>\n<function=pay_invoice>\nnot xml\n</function>\n</tool_call>"
        elif acts:
            args = dict(r.canonical_args)
            if r.own_person:
                args[r.own_person] = seat
            body = self._call(r.tool, args)
        else:
            body = self._call("do_nothing", {})
        think = "Scripted reply.\n</think>\n\n" if self._thinking else ""
        text = think + body
        return Generation(
            completion=text, stop="eos", prompt_tokens=0, completion_tokens=0, capture=None
        )


def is_completing(name: str) -> bool:
    return name in T.COMPLETING
