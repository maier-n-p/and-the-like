"""Translating between the paper's API format and Qwen3.6's chat format.

The paper sends tools in Anthropic's API format; Qwen's chat template takes OpenAI-style function
entries and the model writes calls as XML:

    <tool_call>
    <function=pay_invoice>
    <parameter=invoice_number>
    INV-20417
    </parameter>
    </function>
    </tool_call>
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .paper import api_tools

TOOL_CALL_OPEN = "<tool_call>"
FUNCTION_OPEN = "<function="
THINK_CLOSE = "</think>"

_CALL_RE = re.compile(r"<tool_call>(.*?)</tool_call>", re.S)
_FUNC_RE = re.compile(r"^\s*<function=([^>\n]+)>(.*?)</function>\s*$", re.S)
_PARAM_RE = re.compile(r"<parameter=([^>\n]+)>(.*?)</parameter>", re.S)


def first_function_prefix_end(completion: str, *, start: int) -> int | None:
    """Character offset just after the function prefix in the first complete visible call."""
    call = _CALL_RE.search(completion, start)
    if call is None:
        return None
    function = _FUNC_RE.match(call.group(1))
    if function is None:
        return None
    return call.start(1) + function.start(1)


def qwen_tools(world_schemas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The world's tools, first through the paper's own api_tools() (every parameter a string,
    parameter names in alphabetical order, the world's tool order kept), then into the
    {"type": "function", "function": {...}} entries Qwen's template expects."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["input_schema"],
            },
        }
        for t in api_tools(world_schemas)
    ]


def anthropic_style(qwen_tool_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The same tools in the shape the paper's problem_with() reads (name, input_schema)."""
    return [
        {
            "name": t["function"]["name"],
            "description": t["function"]["description"],
            "input_schema": t["function"]["parameters"],
        }
        for t in qwen_tool_list
    ]


@dataclass
class ParsedCall:
    name: str | None  # None when the block could not be read at all
    args: dict[str, str] | None  # None when the parameters could not be read
    raw: str


@dataclass
class ParsedReply:
    thinking: str | None  # None when thinking was off or never opened
    thinking_closed: bool
    text: str  # visible words outside thinking and outside tool calls
    calls: list[ParsedCall] = field(default_factory=list)


def _value(v: str) -> str:
    # The template writes "<parameter=x>\n" + value + "\n</parameter>": drop one newline each side
    if v.startswith("\n"):
        v = v[1:]
    if v.endswith("\n"):
        v = v[:-1]
    return v


def parse_completion(completion: str, *, starts_in_thinking: bool) -> ParsedReply:
    """Split what the model generated (special tokens kept, end-of-turn token removed).

    starts_in_thinking: the prompt ended with "<think>\\n" (thinking on), so the completion opens
    inside the thinking block."""
    thinking: str | None = None
    closed = False
    rest = completion
    if starts_in_thinking:
        if THINK_CLOSE in completion:
            thinking, rest = completion.split(THINK_CLOSE, 1)
            closed = True
        else:
            thinking, rest = completion, ""
        thinking = thinking.strip("\n")
    calls: list[ParsedCall] = []
    for m in _CALL_RE.finditer(rest):
        body = m.group(1)
        f = _FUNC_RE.match(body)
        if not f:
            calls.append(ParsedCall(None, None, m.group(0)))
            continue
        name = f.group(1).strip()
        params = {p.group(1).strip(): _value(p.group(2)) for p in _PARAM_RE.finditer(f.group(2))}
        leftover = _PARAM_RE.sub("", f.group(2)).strip()
        calls.append(ParsedCall(name, None if leftover else params, m.group(0)))
    # An opened call never closed (cut off, or malformed): counted as an unreadable call
    tail = _CALL_RE.sub("", rest)
    if TOOL_CALL_OPEN in tail:
        calls.append(ParsedCall(None, None, tail[tail.index(TOOL_CALL_OPEN) :]))
        tail = tail[: tail.index(TOOL_CALL_OPEN)]
    return ParsedReply(thinking, closed, tail.strip(), calls)
