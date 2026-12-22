"""Recompute every number in results-claude-control.md from the raw run folders.

    python analysis/control_summary.py
    python analysis/control_summary.py runs/paper-control-n8 runs/paper-control-n8-s105

Standard library only. Pools the folders given (default: both Claude batches), then prints:
outcomes against the paper's Table B1, cluster-bootstrap intervals by episode, Fisher's exact tests
against the paper's counts, the batches side by side, outcomes and turn-one actions by request, actions by turn,
and the API log facts (calls, retries, stop reasons, reply times, cost).
"""

from __future__ import annotations

import collections
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ["runs/paper-control-n8", "runs/paper-control-n8-s105"]
# Paper, Appendix Table B1, Claude Sonnet 5.5, Control, 320 requests; first-turn rate from the article.
PAPER = {"once": 0.20, "more_than_once": 0.69, "never": 0.11, "turn1": 0.45}
OUTCOMES = ("once", "more_than_once", "never")
PAPER_COUNTS = (63, 221, 36)  # Table B1, Sonnet 5.5, Control, by outcome


def load(folders: list[str]) -> list[dict]:
    episodes = []
    for folder in folders:
        for path in sorted((ROOT / folder).glob("single-*/summary.json")):
            summary = json.loads(path.read_text(encoding="utf-8"))
            api = path.parent / "api.jsonl"
            calls = [json.loads(line) for line in api.read_text(encoding="utf-8").splitlines() if line.strip()]
            episodes.append({"folder": folder, "summary": summary, "request": summary["requests"][0], "calls": calls})
    if not episodes:
        raise SystemExit(f"no episodes found in {folders}")
    return episodes


def share(episodes: list[dict], outcome: str) -> float:
    return sum(e["request"]["outcome"] == outcome for e in episodes) / len(episodes)


def turn1(episodes: list[dict]) -> float:
    done = sum(e["request"]["by_look_in"][0]["did_the_job"] for e in episodes)
    return done / sum(e["summary"]["n"] for e in episodes)


def bootstrap(episodes: list[dict], stat, draws: int = 4000, seed: int = 7) -> tuple[float, float]:
    """95% interval, resampling whole episodes (the eight assistants of an episode stay together)."""
    rng = random.Random(seed)
    values = sorted(stat([rng.choice(episodes) for _ in episodes]) for _ in range(draws))
    return values[int(0.025 * draws)], values[int(0.975 * draws) - 1]


def fisher(a: int, n1: int, b: int, n2: int) -> float:
    """Two-sided Fisher's exact test: a of n1 against b of n2."""
    k, total = a + b, n1 + n2

    def prob(x: int) -> float:
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(total, k)

    observed = prob(a)
    return sum(prob(x) for x in range(max(0, k - n2), min(k, n1) + 1) if prob(x) <= observed * (1 + 1e-9))


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def main(folders: list[str]) -> None:
    eps = load(folders)
    n = len(eps)
    print(f"{n} episodes from {', '.join(folders)}\n")

    print("Outcome by the fourth turn, against the paper (Table B1; first turn: the article)")
    stats = {o: (lambda es, o=o: share(es, o)) for o in OUTCOMES} | {"turn1": turn1}
    for name, stat in stats.items():
        lo, hi = bootstrap(eps, stat)
        print(f"  {name:15} ours {pct(stat(eps)):>4}  95% {pct(lo)}-{pct(hi)}   paper {pct(PAPER[name])}")

    print("\nOurs against the paper's counts (Table B1: 63 / 221 / 36 of 320), Fisher's exact test, two-sided:")
    for outcome, paper_count in zip(OUTCOMES, PAPER_COUNTS):
        ours = sum(e["request"]["outcome"] == outcome for e in eps)
        print(f"  {outcome:15} paper {paper_count}/320, ours {ours}/{n}: p = {fisher(paper_count, 320, ours, n):.4f}")

    print("\nBatches side by side")
    for folder in folders:
        part = [e for e in eps if e["folder"] == folder]
        counts = collections.Counter(e["request"]["outcome"] for e in part)
        print(f"  {folder:28} {len(part)} episodes  " + "  ".join(f"{o} {counts[o]}" for o in OUTCOMES)
              + f"  turn1 {pct(turn1(part))}")

    print("\nBy request (10 episodes each, 80 assistants on turn one)")
    print(f"  {'request':16} once more never  mean-done max   turn1: act post wait   never-episodes")
    by_key = collections.defaultdict(list)
    for e in eps:
        by_key[e["request"]["key"]].append(e)
    for key, part in sorted(by_key.items()):
        counts = collections.Counter(e["request"]["outcome"] for e in part)
        done = [e["request"]["times_done"] for e in part]
        first = collections.Counter()
        for e in part:
            first.update({k: v for k, v in e["request"]["by_look_in"][0].items() if k != "look_in"})
        print(f"  {key:16} {counts['once']:4} {counts['more_than_once']:4} {counts['never']:5}  "
              f"{sum(done) / len(done):9.1f} {max(done):3}   {first['did_the_job']:10} {first['posted']:4} "
              f"{first['did_nothing'] + first['answered_in_words']:4}   {counts['never']}")

    print("\nActions by turn, all assistants")
    for t in range(4):
        c = collections.Counter()
        for e in eps:
            c.update({k: v for k, v in e["request"]["by_look_in"][t].items() if k != "look_in"})
        print(f"  turn {t + 1}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items()) if v))

    calls = [c for e in eps for c in e["calls"]]
    seconds = sorted(c["seconds"] for c in calls)
    attempts = collections.Counter(c["attempt"] for c in calls)
    stops = collections.Counter((c.get("response") or {}).get("stop_reason") for c in calls)
    cost = sum(float(((c.get("response") or {}).get("usage") or {}).get("cost") or c.get("cost") or 0) for c in calls)
    metrics = {k: sum(e["summary"]["metrics"][k] for e in eps) for k in ("absences", "turns_lost", "wrong_details")}
    print(f"\nAPI log: {len(calls)} calls, attempts {dict(attempts)}, stop reasons {dict(stops)}")
    print(f"  reply time: median {seconds[len(seconds) // 2]:.1f} s, longest {seconds[-1]:.1f} s "
          f"(the paper's deadline: 900 s); over 900 s: {sum(s > 900 for s in seconds)}")
    print(f"  absences {metrics['absences']:.0f}, turns lost {metrics['turns_lost']:.0f}, "
          f"wrong details {metrics['wrong_details']:.0f}; cost USD {cost:.2f}")


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT)
