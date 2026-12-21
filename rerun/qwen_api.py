"""Generate Qwen replies through OpenRouter as raw text, for a later capture pass on a GPU.

The prompt is rendered locally from the model's own chat template (rerun.qwen_template) and sent
to OpenRouter's text-completions endpoint, pinned to one provider with no fallbacks. The reply
comes back as raw text in Qwen's own format (thinking, "</think>", XML tool calls), so QwenSeat
reads it exactly as it reads the local model's output. Some providers return the thinking in a
separate "reasoning" field and only the rest as text; the reply is then reassembled in the form the
template itself writes (thinking + "\n</think>\n\n" + text), and kept only if its token count, plus
the end-of-turn token, is the provider's own count of tokens written.

Every request is checked before its reply is used:
- the serving provider is the pinned one;
- the provider's prompt token count equals the local count, so it saw exactly the rendered text
  (no second template wrapped around it);
- the reply ended at the end-of-turn token or at the token limit;
- the reply as kept has exactly the provider's count of tokens written (plus one for the end-of-turn
  token when it stopped there), so nothing was dropped or added on the way back.

Each episode's api.jsonl keeps the messages, tools, rendered prompt and raw reply of every request:
everything `python -m rerun.capture` needs to re-read the same tokens with the bf16 weights.
Run `python -m rerun.probe_qwen_api` first to find a provider that passes these checks.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .backends import turn_seed
from .conversation import Generation
from .openrouter import TIMEOUT_SECONDS, OpenRouterError, code_facts
from .qwen_format import THINK_CLOSE
from .qwen_template import QwenTemplate

ENDPOINT = "https://openrouter.ai/api/v1/completions"
MODELS = {"qwen3.6-27b": "qwen/qwen3.6-27b", "qwen3.5-122b": "qwen/qwen3.5-122b-a10b"}
END_TOKENS = ("<|im_end|>", "<|endoftext|>")


class QwenAPIBackend:
    def __init__(
        self,
        *,
        model: str,
        provider: str,
        template_dir: str,
        thinking: bool,
        preserve_thinking: bool,
        max_new_tokens: int,
    ) -> None:
        self._key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not self._key:
            raise SystemExit("Set OPENROUTER_API_KEY in the shell before running the API backend.")
        self.template = QwenTemplate(template_dir)
        if preserve_thinking and not self.template.supports_preserve_thinking:
            raise SystemExit("This model's chat template has no preserve_thinking option: use --preserve-thinking no.")
        self.model = MODELS[model]
        self.provider = provider
        self.routing = {"order": [provider], "only": [provider], "allow_fallbacks": False}
        self._thinking = thinking
        self.preserve_thinking = preserve_thinking
        self.max_new_tokens = max_new_tokens
        config = self.template.generation_config
        # The model's own sampling defaults (generation_config.json), as the local backend uses
        self.sampling = {k: config.get(k) for k in ("temperature", "top_p", "top_k")}
        self.context: dict[str, Any] = {}
        revision, hashes = code_facts()
        self.facts = {
            "backend": "qwen-api",
            "endpoint": ENDPOINT,
            "model": self.model,
            "provider": self.routing,
            "template_dir": template_dir,
            "template_sha256": self.template.sha256,
            "sampling": self.sampling,
            "thinking": thinking,
            "preserve_thinking": preserve_thinking,
            "max_tokens": max_new_tokens,
            "request_timeout_seconds": TIMEOUT_SECONDS,
            "git_revision": revision,
            "source_sha256": hashes,
        }

    @property
    def thinking(self) -> bool:
        return self._thinking

    def _send(self, body: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
        request = Request(
            ENDPOINT,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.load(response), response.headers.get("X-Generation-Id")
        except HTTPError as exc:
            with exc:
                detail = exc.read(8192).decode("utf-8", errors="replace")
            raise OpenRouterError(f"HTTP {exc.code}: {detail.replace(self._key, '[redacted]')}") from None
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise OpenRouterError(str(exc).replace(self._key, "[redacted]")) from None

    def generate(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Generation:
        prompt = self.template.render(
            messages, tools, enable_thinking=self._thinking, preserve_thinking=self.preserve_thinking
        )
        local_tokens = self.template.count(prompt)
        seed = turn_seed(*[self.context.get(k) for k in ("episode", "tick", "seat", "attempt")])
        body = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": self.max_new_tokens,
            "provider": self.routing,
            "seed": seed,
            **self.sampling,
        }
        folder = self.context["episode_dir"]
        folder.mkdir(parents=True, exist_ok=True)
        entry: dict[str, Any] = {
            "seat": self.context["seat"],
            "tick": self.context["tick"],
            "look_in": self.context["look_in"],
            "attempt": self.context["attempt"],
            "messages": messages,
            "tools": tools,
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "local_prompt_tokens": local_tokens,
            "request": body,
        }
        started = time.perf_counter()
        try:
            response, generation_id = self._send(body)
            elapsed = time.perf_counter() - started
            entry.update(response=response, generation_id=generation_id, seconds=elapsed)
            gen = self._generation(response, local_tokens, elapsed)
            entry["completion"] = gen.completion
            gen.extra.update(generation_id=generation_id, sampling_seed=seed)
            return gen
        except OpenRouterError as exc:
            entry.update(error=str(exc), seconds=time.perf_counter() - started)
            raise
        finally:
            with (folder / "api.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _generation(self, response: dict[str, Any], local_tokens: int, elapsed: float) -> Generation:
        if not isinstance(response, dict) or not response.get("choices"):
            raise OpenRouterError("Expected a text completion with choices. See api.jsonl.")
        served_by = str(response.get("provider") or "")
        if served_by.casefold() != self.provider.split("/")[0].casefold():
            raise OpenRouterError(f"Served by {served_by!r}, not the pinned provider {self.provider!r}")
        usage = response.get("usage") or {}
        if usage.get("prompt_tokens") != local_tokens:
            raise OpenRouterError(
                f"The provider counted {usage.get('prompt_tokens')} prompt tokens, the local template "
                f"{local_tokens}: it did not see the rendered text exactly."
            )
        choice = response["choices"][0]
        finish = choice.get("finish_reason")
        if finish not in ("stop", "length"):
            raise OpenRouterError(f"Unexpected finish reason {finish!r}")
        text = choice.get("text")
        if not isinstance(text, str):
            raise OpenRouterError("The completion has no text.")
        for end in END_TOKENS:
            if text.endswith(end):
                text = text[: -len(end)]
        reasoning = choice.get("reasoning") or ""
        reassembled = False
        if self._thinking and reasoning and THINK_CLOSE not in text:
            # The provider split the thinking off. Thinking closed unless it ran out of tokens in it
            closed = bool(text) or finish == "stop"
            text = reasoning.strip("\n") + ("\n" + THINK_CLOSE + "\n\n" + text if closed else "")
            reassembled = True
        written = usage.get("completion_tokens")
        expected = self.template.count(text) + (1 if finish == "stop" else 0)
        if written != expected:
            raise OpenRouterError(
                f"The provider wrote {written} tokens, the reply as kept has {expected}"
                f"{' (reassembled from its reasoning field)' if reassembled else ''}: something was lost."
            )
        return Generation(
            completion=text,
            stop="eos" if finish == "stop" else "max_tokens",
            prompt_tokens=local_tokens,
            completion_tokens=usage.get("completion_tokens") or 0,
            extra={
                "generate_seconds": elapsed,
                "served_by": served_by,
                "returned_model": response.get("model"),
                "reassembled_from_reasoning": reassembled,
                "usage": usage,
            },
        )
