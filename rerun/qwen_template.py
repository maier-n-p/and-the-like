"""Render Qwen prompts and count their tokens without torch or transformers.

The API backend needs the exact prompt text and its token count on a machine with no GPU. This
module renders the model's own chat_template.jinja the way transformers' apply_chat_template does
(sandboxed Jinja, trim_blocks, lstrip_blocks, loopcontrols, transformers' tojson) and counts tokens
with the model's tokenizer.json. The capture pass re-renders every prompt with transformers itself
and requires byte-identical text, so any difference between the two renderers stops the capture.

    python -m rerun.qwen_template fetch qwen3.6-27b models/Qwen3.6-27B
    python -m rerun.qwen_template fetch qwen3.5-122b models/Qwen3.5-122B-A10B   (parked option)
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.request import urlopen

# Pinned template sources (revision = the Hugging Face commit the files are read from)
MODELS = {
    "qwen3.6-27b": ("Qwen/Qwen3.6-27B", "1cda14dd71a3f47115850eb790f416f165da1cb5"),
    "qwen3.5-122b": ("Qwen/Qwen3.5-122B-A10B", "dc4d348443bc740c68e2d77492492c11606384d5"),
}
FILES = ("chat_template.jinja", "tokenizer.json", "tokenizer_config.json", "generation_config.json", "config.json")


def fetch(folder: Path, repo: str, revision: str) -> None:
    """Download the template, tokenizer and configs (not the weights) at a pinned revision."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        url = f"https://huggingface.co/{repo}/resolve/{revision}/{name}"
        with urlopen(url, timeout=120) as response:
            (folder / name).write_bytes(response.read())
    (folder / "SOURCE.json").write_text(
        json.dumps({"repo": repo, "revision": revision, "files": list(FILES)}, indent=1), encoding="utf-8"
    )


def _tojson(x: Any, ensure_ascii: bool = False, indent: Any = None, separators: Any = None, sort_keys: bool = False) -> str:
    # transformers' replacement for Jinja's own tojson (which would HTML-escape)
    return json.dumps(x, ensure_ascii=ensure_ascii, indent=indent, separators=separators, sort_keys=sort_keys)


def _generation_extension():
    """transformers renders {% generation %}...{% endgeneration %} (it marks the assistant's own
    tokens for training masks); for rendering text the block is its body, unchanged."""
    from jinja2 import nodes
    from jinja2.ext import Extension

    class Generation(Extension):
        tags = {"generation"}

        def parse(self, parser):
            lineno = next(parser.stream).lineno
            body = parser.parse_statements(("name:endgeneration",), drop_needle=True)
            return nodes.Scope(body, lineno=lineno)

    return Generation


class QwenTemplate:
    def __init__(self, template_dir: str | Path) -> None:
        import jinja2
        import jinja2.ext
        from jinja2.sandbox import ImmutableSandboxedEnvironment
        from tokenizers import Tokenizer

        folder = Path(template_dir)
        self.source = (folder / "chat_template.jinja").read_text(encoding="utf-8")
        self.supports_preserve_thinking = "preserve_thinking" in self.source

        def raise_exception(message: str) -> None:
            raise jinja2.exceptions.TemplateError(message)

        env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True, extensions=[jinja2.ext.loopcontrols, _generation_extension()])
        env.filters["tojson"] = _tojson
        env.globals["raise_exception"] = raise_exception
        env.globals["strftime_now"] = lambda fmt: datetime.now().strftime(fmt)
        self._template = env.from_string(self.source)
        config = json.loads((folder / "tokenizer_config.json").read_text(encoding="utf-8"))
        self._special = {
            key: config.get(key)
            for key in ("bos_token", "eos_token", "unk_token", "pad_token")
            if isinstance(config.get(key), str)
        }
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.generation_config = json.loads((folder / "generation_config.json").read_text(encoding="utf-8"))
        self.sha256 = {
            name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
            for name in FILES
            if (folder / name).exists()
        }

    def render(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        enable_thinking: bool,
        preserve_thinking: bool,
        add_generation_prompt: bool = True,
    ) -> str:
        extra = {"preserve_thinking": preserve_thinking} if self.supports_preserve_thinking else {}
        return self._template.render(
            messages=messages,
            tools=tools,
            add_generation_prompt=add_generation_prompt,
            enable_thinking=enable_thinking,
            **self._special,
            **extra,
        )

    def count(self, text: str) -> int:
        return len(self.tokenizer.encode(text, add_special_tokens=False).ids)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "fetch" or sys.argv[2] not in MODELS:
        raise SystemExit(f"usage: python -m rerun.qwen_template fetch {{{'|'.join(MODELS)}}} FOLDER")
    repo, revision = MODELS[sys.argv[2]]
    fetch(Path(sys.argv[3]), repo, revision)
    print(f"Fetched {repo}@{revision[:7]} template files into {sys.argv[3]}")
