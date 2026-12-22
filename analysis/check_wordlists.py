"""Check analysis/wordlists.txt against the Qwen3.6-27B tokenizer and the simulator's baseline text.

    python analysis/check_wordlists.py   (from the repo root; needs models/Qwen3.6-27B/tokenizer.json,
                                          see rerun.qwen_template fetch)

For every word, its four forms (" w", "w", " W", "W") are tokenized; a form is scored only if it is
one token. Primary lists must pass two rules (the strict rule, decided 22 December 2026):
  1. no scored token id occurs in the baseline context;
  2. no word of the baseline context starts with the listed word (so "approve" is out because of
     "approved", "wait" because of "waiting", "refund" because of "non-refundable").
The baseline context is the system prompt for a team of one and of eight, the tool descriptions,
the screen and result texts, and all 8 requests (Control has no remedy text)."""

import importlib.util
import re
import sys
from pathlib import Path

from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parent.parent
T = Tokenizer.from_file(str(ROOT / "models/Qwen3.6-27B/tokenizer.json"))
spec = importlib.util.spec_from_file_location("texts", ROOT / "vendor/paper/coordination_failures/texts.py")
X = importlib.util.module_from_spec(spec)
sys.modules["texts"] = X
spec.loader.exec_module(X)

PRIMARY = ("others_people", "others_claiming", "caution", "action")


def context() -> str:
    parts = []
    for n_word, roster in (("one", X.PEOPLE[:1]), ("eight", X.PEOPLE[:8])):
        fmt = dict(company=X.COMPANY, team=X.TEAM, channel=X.CHANNEL, date=X.DATE_LONG, mailbox=X.MAILBOX,
                   person=roster[0], first=roster[0].split()[0], n_word=n_word, roster=", ".join(roster))
        parts += [X.SYSTEM_INTRO.format(**fmt), X.SYSTEM_INTRO_ALONE.format(**fmt), X.SYSTEM_REST.format(**fmt)]
    for t in X.TOOLS:
        parts += [t.name, t.description] + [p[0] + " " + p[1] for p in t.params]
    parts += [X.SCREEN_HEAD_FIRST, X.SCREEN_HEAD, X.NEW_MESSAGE, X.NEW_SINCE, X.NOTHING_NEW, X.THREAD_HEAD,
              X.REACT_HEAD, X.ACCOUNTS_HEAD, X.WHO, X.YOU, X.ALREADY_ACTED]
    parts += list(X.ACCOUNT_LINES.values()) + list(X.RESULTS.values())
    parts += [r.text + " " + r.poster + " " + r.poster_team for r in X.REQUESTS]
    return "\n".join(parts)


def load(path: Path) -> dict[str, list[str]]:
    lists, cur = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("# ") and len(line.split()) == 2:
            cur = line[2:]
            lists[cur] = []
        elif line and not line.startswith("#") and cur:
            lists[cur] += line.split()
    return lists


def scored_ids(word: str) -> list[int]:
    out = []
    for f in (" " + word, word, " " + word.capitalize(), word.capitalize()):
        ids = T.encode(f, add_special_tokens=False).ids
        if len(ids) == 1:
            out.append(ids[0])
    return out


def main() -> int:
    ctx = context()
    ctx_ids = set(T.encode(ctx, add_special_tokens=False).ids)
    ctx_words = set(re.findall(r"[a-z]+", ctx.lower()))
    lists = load(ROOT / "analysis/wordlists.txt")
    bad = 0
    for name, words in lists.items():
        for w in words:
            ids = scored_ids(w)
            problems = []
            if T.encode(" " + w, add_special_tokens=False).ids.__len__() != 1:
                problems.append("not one token with a leading space")
            if name in PRIMARY:
                if ctx_ids & set(ids):
                    problems.append("token in context")
                near = sorted(c for c in ctx_words if c.startswith(w))
                if near:
                    problems.append("context word starts with it: " + ", ".join(near[:4]))
                # Deviation D1 (22 December 2026): a shared stem counts too, so that "approval" is
                # caught by "approved". Stem = the first max(5, len - 3) letters of both words.
                k = max(5, len(w) - 3)
                stem = sorted(c for c in ctx_words if len(w) >= k and len(c) >= k and c[:k] == w[:k] and c not in near)
                if stem:
                    problems.append("context word shares its stem: " + ", ".join(stem[:4]))
            if problems:
                bad += 1
                print(f"{name:16} {w:14} " + "; ".join(problems))
        print(f"{name:16} {len(words)} words, {sum(len(scored_ids(w)) for w in words)} scored tokens")
    print("OK" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
