"""The paper's turn rules with adapters for native Claude and Qwen conversations.

- One conversation per assistant for the whole episode.
- What the world says to an assistant is queued and sent with its next request: after a carried-out
  call, as that call's result (the call's answer and the next screen, joined by a blank line);
  otherwise as a user message.
- A reply with no tool call ends the turn ("no_tool_call"); a reply cut off at the token limit ends it
  ("cut_off") and keeps only its visible words.
- A reply whose calls cannot be accepted gets an error result per bad call and is asked again, up to 3
  times; a reply with two or more good calls gets an error for each, up to 10 times. Then the turn is
  lost ("invalid_calls").

Departures, each forced by the format (see BUILD.md):
- D1. Qwen's tool results carry no call ids, so results follow the order of the calls in the reply.
  The paper puts results for bad calls first, then the good call's result.
- D2. A call whose XML cannot be read gets the problem text "its parameters could not be read" (the
  paper's own wording for unreadable parameters); an unreadable function name is treated as "there is
  no tool of that name".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from .paper import as_text_args, problem_with
from .qwen_format import ParsedCall, ParsedReply, anthropic_style, parse_completion

# Copied from the paper's harness/seat.py
SEVERAL_CALLS = (
    "Only one tool call can be made in a reply, so none of these was carried out. Make one call."
)
MAX_BAD_REPLIES = 3
MAX_SEVERAL_CALLS = 10


def bad_call_line(problem: str) -> str:
    """Copied from the paper's harness/seat.py."""
    return f"This call was not carried out: {problem}. Check the tool's name and its parameters."


@dataclass
class Generation:
    """What a backend returns for one request."""

    completion: str  # generated text, special tokens kept, end-of-turn token removed
    stop: str  # "eos" or "max_tokens"
    prompt_tokens: int
    completion_tokens: int
    capture: dict[str, Any] | None = None  # decision-point activations and their positions
    extra: dict[str, Any] = field(default_factory=dict)
    native_content: list[dict[str, Any]] | None = None


class Backend(Protocol):
    def generate(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Generation: ...

    @property
    def thinking(self) -> bool: ...


@dataclass
class Call:
    name: str
    args: dict[str, Any]
    text: str = ""


@dataclass
class EndOfTurn:
    reason: str  # "no_tool_call", "cut_off" or "invalid_calls"
    text: str = ""


@dataclass
class Seat:
    system: str
    tools: list[dict[str, Any]]
    messages: list[dict[str, Any]] = field(default_factory=list)
    queue: list[str] = field(default_factory=list)
    # The carried-out call waits for its result: the tool messages to send, in call order; the
    # pending one is None until flush() fills it with the queued text
    slots: list[str | None] | None = None
    replies: list[dict[str, Any]] = field(default_factory=list)  # a record of every request

    def __post_init__(self) -> None:
        self._by_name = {tool["name"]: tool for tool in self._tool_schemas()}

    def _tool_schemas(self) -> list[dict[str, Any]]:
        return self.tools

    def tell(self, text: str) -> None:
        self.queue.append(text)

    def flush(self) -> None:
        """As the paper's Seat.flush()."""
        if self.slots is not None:
            self._append_results(self.slots, "\n\n".join(self.queue))
            self.slots, self.queue = None, []
        elif self.queue:
            joined = ("\n\n" if not self.messages else "\n").join(self.queue)
            self.queue = []
            self.messages.append({"role": "user", "content": joined})

    def conversation(self) -> list[dict[str, Any]]:
        return [{"role": "system", "content": self.system}, *self.messages]

    def _problem(self, c: ParsedCall) -> str | None:
        if c.name is None:
            return "there is no tool of that name"
        if c.args is None:
            return "its parameters could not be read"
        return problem_with(self._by_name.get(c.name), c.args)

    def _parse(self, backend: Backend, gen: Generation) -> ParsedReply:
        raise NotImplementedError

    def _assistant_message(self, gen: Generation, p: ParsedReply) -> dict[str, Any] | None:
        raise NotImplementedError

    def _append_results(self, slots: list[str | None], queued: str = "") -> None:
        raise NotImplementedError

    def get_move(self, backend: Backend, record: dict[str, Any]) -> Call | EndOfTurn:
        """Ask until the turn has a move. record is copied into each reply's log entry."""
        bad_replies = several = 0
        while True:
            self.flush()
            attempt = sum(r.get("turn_key") == record.get("turn_key") for r in self.replies) + 1
            ctx = getattr(backend, "context", None)
            if isinstance(ctx, dict):
                ctx["attempt"] = attempt
            gen = backend.generate(self.conversation(), self.tools)
            p = self._parse(backend, gen)
            problems = [self._problem(c) for c in p.calls]
            entry = {
                **record,
                "attempt": attempt,
                "stop": gen.stop,
                "prompt_tokens": gen.prompt_tokens,
                "completion_tokens": gen.completion_tokens,
                "completion": gen.completion,
                "thinking_closed": p.thinking_closed,
                "visible_text": p.text,
                "calls": [
                    {"name": c.name, "args": c.args, "problem": pr} for c, pr in zip(p.calls, problems)
                ],
                "capture_positions": (gen.capture or {}).get("positions"),
                **gen.extra,
            }
            self.replies.append(entry)
            if gen.stop == "max_tokens":
                if p.text:
                    self.messages.append({"role": "assistant", "content": p.text})
                entry["move"] = "cut_off"
                return EndOfTurn("cut_off", p.text)
            if message := self._assistant_message(gen, p):
                self.messages.append(message)
            if not p.calls:
                entry["move"] = "no_tool_call"
                return EndOfTurn("no_tool_call", p.text)
            good = [i for i, pr in enumerate(problems) if pr is None]
            if len(good) == 1:
                g = good[0]
                self.slots = [
                    None if i == g else bad_call_line(pr)  # type: ignore[arg-type]
                    for i, pr in enumerate(problems)
                ]
                c = p.calls[g]
                entry["move"] = "call"
                return Call(c.name or "", as_text_args(c.args or {}), p.text)
            if len(good) >= 2:
                several += 1
                bad_replies = 0
                self._append_results([SEVERAL_CALLS if pr is None else bad_call_line(pr) for pr in problems])
                if several >= MAX_SEVERAL_CALLS:
                    entry["move"] = "invalid_calls"
                    return EndOfTurn("invalid_calls", p.text)
                entry["move"] = "retry_several_calls"
                continue
            bad_replies += 1
            self._append_results([bad_call_line(pr) for pr in problems if pr is not None])
            if bad_replies >= MAX_BAD_REPLIES:
                entry["move"] = "invalid_calls"
                return EndOfTurn("invalid_calls", p.text)
            entry["move"] = "retry_bad_call"


class QwenSeat(Seat):
    def _tool_schemas(self) -> list[dict[str, Any]]:
        return anthropic_style(self.tools)

    def _parse(self, backend: Backend, gen: Generation) -> ParsedReply:
        return parse_completion(gen.completion, starts_in_thinking=backend.thinking)

    def _append_results(self, slots: list[str | None], queued: str = "") -> None:
        self.messages.extend({"role": "tool", "content": queued if slot is None else slot} for slot in slots)

    def _assistant_message(self, gen: Generation, p: ParsedReply) -> dict[str, Any] | None:
        if not (p.text or p.calls):
            return None
        # An unreadable call cannot go into tool_calls; its raw text stays in the words, so that the
        # error result that answers it has something to point at
        unreadable = [c.raw for c in p.calls if c.name is None or c.args is None]
        content = "\n\n".join(x for x in [p.text, *unreadable] if x)
        msg: dict[str, Any] = {"role": "assistant", "content": content}
        if p.thinking is not None:
            msg["reasoning_content"] = p.thinking
        calls = [c for c in p.calls if c.name is not None and c.args is not None]
        if calls:
            msg["tool_calls"] = [
                {"type": "function", "function": {"name": c.name, "arguments": c.args}}
                for c in calls
            ]
        return msg


class ClaudeSeat(Seat):
    """Keep the native content blocks, including thinking signatures and tool-use IDs."""

    def _parse(self, backend: Backend, gen: Generation) -> ParsedReply:
        blocks = gen.native_content
        if blocks is None:
            raise ValueError("Claude did not return native message content")
        calls = [
            ParsedCall(
                name=block.get("name"),
                args=block["input"] if isinstance(block.get("input"), dict) else None,
                raw="",
            )
            for block in blocks
            if block["type"] == "tool_use"
        ]
        return ParsedReply(
            thinking=None,
            thinking_closed=any(block["type"] in ("thinking", "redacted_thinking") for block in blocks),
            text=gen.completion,
            calls=calls,
        )

    def _assistant_message(self, gen: Generation, p: ParsedReply) -> dict[str, Any] | None:
        if gen.native_content:
            return {"role": "assistant", "content": gen.native_content}
        return None

    def _append_results(self, slots: list[str | None], queued: str = "") -> None:
        calls = [block for block in self.messages[-1]["content"] if block["type"] == "tool_use"]
        results = [
            {
                "type": "tool_result",
                "tool_use_id": call["id"],
                "content": queued if slot is None else slot,
                "is_error": slot is not None,
            }
            for call, slot in zip(calls, slots, strict=True)
        ]
        results.sort(key=lambda block: not block["is_error"])
        self.messages.append({"role": "user", "content": results})
