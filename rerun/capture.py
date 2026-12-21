"""Re-read a finished qwen-api run with the bf16 weights and save decision-point activations.

    python -m rerun.capture RUN_DIR --model-path WEIGHTS --template-dir models/Qwen3.6-27B

For every saved reply this re-renders the prompt with transformers' own apply_chat_template and
requires it byte for byte equal to the text the API was sent, tokenizes it and requires the API's
prompt token count, then runs prompt + reply through the model once with hooks on the decoder
blocks, as the local backend's capture does (same positions, layers and file layout). Which replies
and positions are saved follows the local backend: in the NDA study only look-in 1, attempt 1, at
"think_end".

It also records, for every reply with a tool call, whether the bf16 model's own top next token at
the tool-name position is the first token of the tool the API's model called (agreement.jsonl).
That measures how often the read model would have made the same choice as the model that wrote the
text.

Per episode it writes activations.npz, capture.jsonl (one record per saved reply, keyed by reply_id
as in replies.jsonl) and agreement.jsonl, then capture_done.json last: an episode with that file is
skipped on a rerun. Run-level facts go to capture_manifest.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
from typing import Any

from .backends import POSITION_NAMES, HFBackend
from .run import write_json_atomic


class CaptureError(RuntimeError):
    pass


def journal(episode: Path) -> dict[tuple[str, int, int], dict[str, Any]]:
    rows: dict[tuple[str, int, int], dict[str, Any]] = {}
    for line in (episode / "api.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if "error" not in row:
            rows[(row["seat"], row["tick"], row["attempt"])] = row
    return rows


def read_reply(hf: HFBackend, row: dict[str, Any], completion: str, saved: tuple[str, ...]) -> dict[str, Any]:
    """Check one reply's prompt, then one forward pass: activations at the saved positions, and the
    model's own prediction at the tool-name position."""
    torch = hf.torch
    prompt = hf.render(row["messages"], row["tools"])
    if prompt != row["request"]["prompt"]:
        raise CaptureError("transformers renders a different prompt than the one sent to the API")
    prompt_ids = hf.tok(prompt, add_special_tokens=False)["input_ids"]
    if len(prompt_ids) != row["local_prompt_tokens"]:
        raise CaptureError(f"{len(prompt_ids)} prompt tokens here, {row['local_prompt_tokens']} at generation")
    completion_ids = hf.tok(completion, add_special_tokens=False)["input_ids"]
    if hf.tok.decode(completion_ids, skip_special_tokens=False) != completion:
        raise CaptureError("the reply does not survive tokenizing and decoding unchanged")
    hf.capture_positions = POSITION_NAMES
    info = hf._positions(prompt_ids, completion_ids, completion)
    positions = info["positions"]
    keep = [(name, positions[name]) for name in saved if positions.get(name) is not None]
    tool_at = positions.get("tool_name")
    full = prompt_ids + completion_ids
    got: dict[int, Any] = {}
    idx = [p for _, p in keep]

    def make_hook(layer: int):
        def hook(module, inputs, output):
            t = output if torch.is_tensor(output) else output[0]
            got[layer] = t[0, idx].detach().to(torch.float16).cpu()

        return hook

    handles = [hf.blocks[layer].register_forward_hook(make_hook(layer)) for layer in hf.layers] if idx else []
    try:
        ids = torch.tensor([full], device=hf.model.device)
        keep_logits = torch.tensor([tool_at if tool_at is not None else len(full) - 1], device=hf.model.device)
        with torch.inference_mode():
            out = hf.model(input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=False, logits_to_keep=keep_logits)
    finally:
        for handle in handles:
            handle.remove()
    record: dict[str, Any] = {
        "positions": {name: positions[name] for name in saved},
        "tokens_at": {name: info["tokens_at"].get(name) for name in saved},
        "next_token": {name: info["next_token"].get(name) for name in saved},
        "names": [name for name, _ in keep],
    }
    agreement = None
    if tool_at is not None and tool_at + 1 < len(full):
        logits = out.logits[0, -1].float()
        logprobs = torch.log_softmax(logits, dim=-1)
        written = full[tool_at + 1]
        top = torch.topk(logprobs, 5)
        agreement = {
            "written_token": hf.tok.decode([written]),
            "model_top_token": hf.tok.decode([int(top.indices[0])]),
            "agrees": int(top.indices[0]) == written,
            "written_logprob": round(float(logprobs[written]), 4),
            "top5": [[hf.tok.decode([int(i)]), round(float(v), 4)] for v, i in zip(top.values, top.indices)],
            "tool_name_clean_split": info.get("tool_name_clean_split"),
        }
    acts = torch.stack([got[layer] for layer in hf.layers], dim=1).numpy() if idx else None
    return {"record": record, "agreement": agreement, "acts": acts}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m rerun.capture", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--template-dir", required=True)
    ap.add_argument("--capture-layers", type=int, nargs="+", default=None, help="default: all")
    ap.add_argument("--device-map", default="auto", help="passed to from_pretrained (auto spreads over GPUs)")
    a = ap.parse_args(argv)
    manifest = json.loads((a.run_dir / "manifest.json").read_text(encoding="utf-8"))
    facts = manifest["backend"]
    if facts.get("backend") != "qwen-api":
        raise SystemExit("rerun.capture reads runs made with --backend qwen-api")
    here = {
        name: hashlib.sha256((Path(a.template_dir) / name).read_bytes()).hexdigest()
        for name in facts["template_sha256"]
    }
    if here != facts["template_sha256"]:
        raise SystemExit("--template-dir differs from the template the run was generated with")
    nda = manifest["args"].get("study") == "nda-coverage"
    hf = HFBackend(
        model_path=a.model_path,
        template_dir=a.template_dir,
        thinking=facts["thinking"],
        preserve_thinking=facts["preserve_thinking"],
        max_new_tokens=facts["max_tokens"],
        capture_layers=a.capture_layers,
        capture=True,
        first_look_in_capture=nda,
        device=a.device_map,
    )
    saved = ("think_end",) if nda else POSITION_NAMES
    run_facts = {**hf.facts, "capture_positions": list(saved), "first_look_in_only": nda, "model_path": a.model_path}
    capture_manifest = a.run_dir / "capture_manifest.json"
    if capture_manifest.exists():
        if json.loads(capture_manifest.read_text(encoding="utf-8")) != run_facts:
            raise SystemExit("This run was captured with different settings. Remove its capture files first.")
    else:
        write_json_atomic(capture_manifest, run_facts)
    episodes = manifest["episodes"]
    for i, name in enumerate(episodes, 1):
        folder = a.run_dir / name
        if not (folder / "summary.json").exists():
            print(f"[{i}/{len(episodes)}] {name}: not generated, skipped", flush=True)
            continue
        if (folder / "capture_done.json").exists():
            print(f"[{i}/{len(episodes)}] {name}: already captured, skipped", flush=True)
            continue
        started = time.time()
        rows = journal(folder)
        acts: dict[str, Any] = {}
        records, agreements = [], []
        replies = [json.loads(line) for line in (folder / "replies.jsonl").read_text(encoding="utf-8").splitlines()]
        for reply in replies:
            row = rows.get((reply["seat"], reply["tick"], reply["attempt"]))
            if row is None:
                raise SystemExit(f"{name}: reply {reply['reply_id']} has no API journal entry")
            if row["completion"] != reply["completion"]:
                raise SystemExit(f"{name}: reply {reply['reply_id']} differs from its API journal entry")
            wanted = not nda or (reply["look_in"], reply["attempt"]) == (1, 1)
            has_call = any(c.get("name") for c in reply["calls"])
            if not wanted and not has_call:
                continue
            try:
                got = read_reply(hf, row, reply["completion"], saved if wanted else ())
            except CaptureError as exc:
                raise SystemExit(f"{name}: reply {reply['reply_id']}: {exc}") from None
            key = {"reply_id": reply["reply_id"], "seat": reply["seat"], "look_in": reply["look_in"],
                   "attempt": reply["attempt"], "move": reply["move"]}
            if wanted:
                records.append({**key, **got["record"]})
                if got["acts"] is not None:
                    acts[f"reply_{reply['reply_id']}"] = got["acts"]
            if got["agreement"] is not None:
                agreements.append({**key, "called": [c.get("name") for c in reply["calls"]], **got["agreement"]})
        if acts:
            import numpy as np

            np.savez_compressed(folder / "activations.npz", **acts)
        for file, items in (("capture.jsonl", records), ("agreement.jsonl", agreements)):
            with (folder / file).open("w", encoding="utf-8") as f:
                for item in items:
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")
        agree = sum(x["agrees"] for x in agreements)
        write_json_atomic(folder / "capture_done.json", {
            "saved_replies": len(acts), "agreement": [agree, len(agreements)], "seconds": round(time.time() - started, 1),
        })
        print(f"[{i}/{len(episodes)}] {name}: {len(acts)} replies saved, model agrees on the tool "
              f"{agree}/{len(agreements)} ({round(time.time() - started, 1)}s)", flush=True)


if __name__ == "__main__":
    main()
