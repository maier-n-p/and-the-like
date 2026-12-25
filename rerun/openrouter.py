"""OpenRouter's native Anthropic Messages transport for the paired NDA study."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .conversation import Generation

ENDPOINT = "https://openrouter.ai/api/v1/messages"
# The paper's models that this backend may call. Sonnet 5.5 is the default (all earlier runs).
MODELS = {
    "sonnet-5.5": ("anthropic/claude-sonnet-5.5", r"(?:anthropic/)?claude-sonnet-5[.-]5(?:-\d{8})?"),
    "opus-5.5": ("anthropic/claude-opus-5.5", r"(?:anthropic/)?claude-opus-5[.-]5(?:-\d{8})?"),
}
MODEL = MODELS["sonnet-5.5"][0]
ROUTING = {"only": ["anthropic"], "allow_fallbacks": False}
TIMEOUT_SECONDS = 900
# Automatic prompt caching, the same top-level field as the paper's harness/seat.py. It changes what a
# request costs, not what the model reads.
CACHE_CONTROL = {"type": "ephemeral"}


def code_facts() -> tuple[str | None, dict[str, str]]:
    """The git revision and the SHA-256 of every source file, for the run manifest."""
    source = Path(__file__).resolve().parent
    hashes = {file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in sorted(source.glob("*.py"))}
    try:
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=source, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        revision = None
    return revision, hashes


class OpenRouterError(RuntimeError):
    """A request or route failed validation before the simulator could use its reply."""


class OpenRouterBackend:
    thinking = True

    def __init__(
        self, max_new_tokens: int, model: str = "sonnet-5.5", prompt_caching: bool = False
    ) -> None:
        self.model, pattern = MODELS[model]
        self.model_pattern = re.compile(pattern)
        self._key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not self._key:
            raise SystemExit("Set OPENROUTER_API_KEY in the shell before running the API backend.")
        self.max_new_tokens = max_new_tokens
        self.prompt_caching = prompt_caching
        self.context: dict[str, Any] = {}
        revision, hashes = code_facts()
        self.facts = {
            "backend": "openrouter",
            "endpoint": ENDPOINT,
            "model": self.model,
            "provider": ROUTING,
            "thinking": {"type": "adaptive"},
            "tool_choice": {"type": "auto", "disable_parallel_tool_use": True},
            "max_tokens": max_new_tokens,
            "request_timeout_seconds": TIMEOUT_SECONDS,
            "git_revision": revision,
            "source_sha256": hashes,
        }
        if prompt_caching:
            self.facts["cache_control"] = CACHE_CONTROL

    def _send(self, body: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
        request = Request(
            ENDPOINT,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01",
                "X-OpenRouter-Metadata": "enabled",
            },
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
        body = {
            "model": self.model,
            "max_tokens": self.max_new_tokens,
            "provider": ROUTING,
            "thinking": self.facts["thinking"],
            "tool_choice": self.facts["tool_choice"],
            "system": messages[0]["content"],
            "messages": messages[1:],
            "tools": tools,
        }
        if self.prompt_caching:
            body["cache_control"] = CACHE_CONTROL
        folder = self.context["episode_dir"]
        folder.mkdir(parents=True, exist_ok=True)
        entry = {
            "seat": self.context["seat"],
            "tick": self.context["tick"],
            "look_in": self.context["look_in"],
            "attempt": self.context["attempt"],
            "request": body,
        }
        started = time.perf_counter()
        try:
            response, generation_id = self._send(body)
            elapsed = time.perf_counter() - started
            entry.update(response=response, generation_id=generation_id, seconds=elapsed)
            return self._generation(response, generation_id, elapsed)
        except OpenRouterError as exc:
            entry.update(error=str(exc), seconds=time.perf_counter() - started)
            raise
        finally:
            with (folder / "api.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _generation(
        self, response: dict[str, Any], generation_id: str | None, elapsed: float
    ) -> Generation:
        if not isinstance(response, dict) or response.get("type") != "message":
            raise OpenRouterError("Expected a native Anthropic message response. See api.jsonl.")
        returned_model = response.get("model")
        if not isinstance(returned_model, str) or not self.model_pattern.fullmatch(returned_model):
            raise OpenRouterError(f"Unexpected returned model: {returned_model!r}")
        metadata = response.get("openrouter_metadata") or {}
        endpoints = (metadata.get("endpoints") or {}).get("available") or []
        served_by = [endpoint.get("provider") for endpoint in endpoints if endpoint.get("selected")]
        if len(served_by) != 1 or str(served_by[0]).casefold() != "anthropic":
            raise OpenRouterError(f"Could not verify the Anthropic route from provider metadata: {served_by!r}")
        content = response.get("content")
        usage = response.get("usage")
        stop = response.get("stop_reason")
        if not isinstance(content, list) or not isinstance(usage, dict) or not isinstance(stop, str):
            raise OpenRouterError("The response is missing native content, usage, or a stop reason.")
        if stop != "max_tokens" and any(
            block["type"] == "tool_use" and not block.get("id") for block in content
        ):
            raise OpenRouterError("A native tool call is missing its ID.")
        text = "\n".join(block["text"] for block in content if block["type"] == "text")
        prompt_tokens = sum(usage.get(key) or 0 for key in (
            "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"
        ))
        return Generation(
            completion=text,
            stop=stop,
            prompt_tokens=prompt_tokens,
            completion_tokens=usage.get("output_tokens") or 0,
            native_content=content,
            extra={
                "generate_seconds": elapsed,
                "api_message_id": response.get("id"),
                "generation_id": generation_id,
                "returned_model": returned_model,
                "provider": served_by[0],
                "usage": usage,
            },
        )

