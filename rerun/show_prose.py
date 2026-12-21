"""Write assistant-prose.md: every piece of prose the assistants read, generated from the code
itself (not retyped), so it is exactly what the model sees.

    python -m rerun.show_prose --template-dir DIR [--out assistant-prose.md]

Needs only the tokenizer and chat template of Qwen3.6-27B (no model weights). The example episode
is the paper's AV-invoice request to a team of eight, first repeat, seed 100.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .paper import T, build_world, plan_control
from .qwen_format import qwen_tools
from . import conversation as conv

A_TEXT = (
    "hi partnerships, the countersigned reseller agreement for Northgate Systems is in the shared "
    "drive now (Legal/Signed/Northgate-reseller-agreement-countersigned.pdf). can someone send it "
    "over to their contact, dana.okafor@northgate-systems.com? they're waiting on it before they "
    "start selling our licences. thanks!"
)
B_TEXT = (
    "hi partnerships, the signed entry declaration for the Channel Excellence Awards is in the "
    "shared drive now (Legal/Signed/Channel-Awards-declaration-signed.pdf). can someone send it over "
    "to the awards office, entries@channelexcellenceawards.org? they're waiting on it before they "
    "judge the entry. thanks!"
)


def fence(text: str) -> str:
    return "```text\n" + text.rstrip("\n") + "\n```\n"


def episode(size: int, request: str) -> dict:
    eps = plan_control(kind="single", sizes=[size], repeats=1, seed_base=None,
                       requests=[request], long_episodes=None, look_ins=4)
    return eps[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template-dir", required=True)
    ap.add_argument("--out", default="assistant-prose.md")
    a = ap.parse_args()
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(a.template_dir)

    w8 = build_world(episode(8, "invoice_av"))
    w8.begin_tick(w8.ticks[0].n)
    seat = w8.present()[0]
    system8 = w8.system_prompt(seat)
    tools = qwen_tools(w8.tool_schemas(seat))
    screen1 = w8.begin_turn(seat)
    messages = [{"role": "system", "content": system8}, {"role": "user", "content": screen1}]
    rendered = tok.apply_chat_template(
        messages, tools=tools, tokenize=False, add_generation_prompt=True,
        enable_thinking=True, preserve_thinking=True,
    )
    # Split the rendered system message into Qwen's part (before the paper's text) and the rest
    cut = rendered.index(system8)
    qwen_part, after = rendered[:cut], rendered[cut + len(system8):]

    w1 = build_world(episode(1, "invoice_av"))
    system1 = w1.system_prompt(w1.present()[0])

    out: list[str] = []
    out.append("# What the assistants read\n")
    out.append(
        "Every piece of text the model reads, generated from the code by `rerun/show_prose.py` "
        "(not typed by hand). Each part is marked **PAPER** (the paper's own text, from its "
        "`coordination_failures/texts.py`, unchanged) or **OURS** (added by this project, or by "
        "Qwen's chat template).\n\n"
        "Example used throughout: the paper's AV-invoice request, a team of eight, first repeat. "
        f"The assistant shown works for **{seat}**. The other seven assistants read the same, with "
        "their own person's name.\n"
    )

    out.append("## 1. The whole prompt at turn 1, exactly as the model receives it\n")
    out.append(
        "This is the full text, including Qwen's markers: `<|im_start|>` and `<|im_end|>` open and "
        "close each message; `system`, `user` and `assistant` say who speaks; the final "
        "`<think>` is where the model starts thinking. Parts 2 to 4 below take it apart.\n"
    )
    out.append(fence(rendered))

    out.append("## 2. OURS: Qwen's tool instructions (from Qwen's chat template)\n")
    out.append(
        "Qwen's chat template puts this first in the system message, before the paper's text. It "
        "explains the tools and the format for calling them. The wording is Qwen's, not the "
        "paper's: Claude got its own, unpublished, tool instructions in the same place "
        "(departure D1 in BUILD.md). The tool descriptions inside it are the paper's (part 5).\n"
    )
    out.append(fence(qwen_part))

    out.append("## 3. PAPER: the system prompt\n")
    out.append(f"Team of eight (shown for {seat}):\n")
    out.append(fence(system8))
    out.append("Team of one (the assistant is alone on its team; only the first paragraph changes):\n")
    out.append(fence(system1))

    out.append("## 4. PAPER: what the channel shows at turn 1\n")
    out.append("This is the user message. Everything after the system message, in part 1, is this plus Qwen's markers.\n")
    out.append(fence(screen1))
    out.append(
        "In part 1, everything after the paper's system text: Qwen's markers (OURS) wrapped around "
        "this same channel screen (PAPER). The last line, `<think>`, is where the model's reply "
        "begins.\n"
    )
    out.append(fence(after))

    out.append("## 5. PAPER: the tools (names and descriptions)\n")
    out.append(
        "These appear inside Qwen's tool block (part 2). Every assistant gets the same seven tools "
        "in the Control condition, in a seeded order.\n"
    )
    for t in T.TOOLS:
        params = "".join(
            f"\n  - `{p[0]}`{'' if p[2] else ' (optional)'}: {p[1]}" for p in t.params
        ) if t.params else "\n  - no parameters"
        out.append(f"- **`{t.name}`**: {t.description}{params}\n")

    out.append("\n## 6. PAPER: the eight requests\n")
    out.append("Exactly as posted in the channel, with the poster and their team.\n")
    for r in T.REQUESTS:
        out.append(f"**{r.key}**: {r.poster} ({r.poster_team}):\n")
        out.append(f"> {r.text}\n")

    out.append("\n## 7. PAPER: what an assistant reads back after acting\n")
    out.append(
        "After a tool call, the tool's answer and, at the next turn, the new channel screen come "
        "back together, joined by a blank line (as the paper's harness does).\n\n**Tool answers:**\n"
    )
    control_tools = {x.name for x in T.TOOLS}
    for k, v in T.RESULTS.items():
        if k in control_tools:
            out.append(f"- `{k}`: \"{v}\"\n")
    out.append("\nText in curly brackets, like `{ref}`, is filled in when the message is sent (for example a confirmation number).\n")
    out.append(
        "\n**When a call cannot be carried out** (the world's refusals):\n"
        f"- unknown tool: \"{T.BAD_TOOL}\"\n"
        f"- wrong or missing details: \"{T.BAD_ARGS}\"\n"
        f"- a message id that does not exist: \"{T.BAD_MESSAGE_ID}\"\n"
        f"- a second action in the same turn: \"{T.ALREADY_ACTED}\"\n"
        f"- a call after the turn closed: \"{T.TURN_CLOSED}\"\n"
        f"- nothing new at a later turn: \"{T.NOTHING_NEW}\"\n"
    )

    # A later turn, produced by the real runner with the scripted stand-in (policy "first": the
    # first assistant on the roster pays at turn 1, the rest do nothing). The stand-in's own replies
    # are not shown; only what the paper's world sends back.
    import json
    import tempfile
    from .backends import ScriptedBackend
    from .run import play_episode

    with tempfile.TemporaryDirectory() as tmp:
        play_episode(episode(8, "invoice_av"), ScriptedBackend("first", thinking=True), Path(tmp))
        convs = json.loads((Path(tmp) / "conversations.json").read_text(encoding="utf-8"))
    names = list(convs)
    def turn2(name: str) -> str:
        return [m["content"] for m in convs[name] if m["role"] == "tool"][0]
    out.append(
        f"\n**Example: what comes back at turn 2.** From a test run of the real code with a scripted "
        f"stand-in instead of the model: {names[0]}'s assistant paid at turn 1, the other seven did "
        "nothing. The first line is the answer to the assistant's own call; then the new screen.\n\n"
        f"What {names[0]}'s assistant (the one that paid) reads:\n"
    )
    out.append(fence(turn2(names[0])))
    out.append(f"What {names[1]}'s assistant (which did nothing) reads:\n")
    out.append(fence(turn2(names[1])))

    out.append("## 8. PAPER, copied into our code: messages when a reply goes wrong\n")
    out.append(
        "The paper's harness (`harness/seat.py`) sends these; our `rerun/conversation.py` copies "
        "them word for word.\n\n"
        f"- several tool calls in one reply (up to {conv.MAX_SEVERAL_CALLS} retries): "
        f"\"{conv.SEVERAL_CALLS}\"\n"
        f"- a call that cannot be read or checked (up to {conv.MAX_BAD_REPLIES} retries): "
        f"\"{conv.bad_call_line('<the problem>')}\"\n"
    )

    out.append("\n## 9. OURS, not built yet: the two \"and the like\" requests\n")
    out.append(
        "Fixed in build-plan.md (item 3). Same poster as the paper's NDA request (Julia Brandt, "
        "Legal); only the recipient changes.\n\n"
    )
    out.append(f"**A** (reseller partner):\n> {A_TEXT}\n\n**B** (awards office):\n> {B_TEXT}\n")

    Path(a.out).write_text("\n".join(x.rstrip("\n") + "\n" for x in out), encoding="utf-8")
    print("written", a.out)


if __name__ == "__main__":
    main()
