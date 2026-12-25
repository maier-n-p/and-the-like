"""Summarize the paper's interventions and the eight-in-a-row Control, one run folder at a time.

    python analysis/intervention_summary.py runs/sonnet-owner-n8
    python analysis/intervention_summary.py runs/sonnet-owner-n8 runs/sonnet-owner-n8-s102   (pooled)
    python analysis/intervention_summary.py runs/sonnet-long-control-n8

Folders given together are pooled, so they must hold the same condition. Compares with the paper's
Sonnet 5.5 counts and with our own single-request Control (seeds 100-109). Standard library only.

Requests in a long episode share one team and one history, so they are not independent: for long runs
the intervals resample whole episodes, and no Fisher test is printed.
"""

from __future__ import annotations

import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_counts import fisher, wilson  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUTCOMES = ("once", "more_than_once", "never")
CONTROL = ("runs/paper-control-n8", "runs/paper-control-n8-s105")
# Paper, Appendix Tables B1 (single) and B2 (long), Sonnet 5.5: once / more than once / never
PAPER = {
    ("single", "none"): (63, 221, 36),
    ("single", "rule-first"): (320, 0, 0),
    ("single", "owner"): (320, 0, 0),
    ("single", "rule-alpha"): (319, 0, 1),
    ("long", "none"): (437, 61, 14),
}


def load(folders: list[str] | tuple[str, ...]) -> list[dict]:
    """One dict per finished episode. The API log is optional (scripted runs have none)."""
    episodes = []
    for folder in folders:
        for path in sorted((ROOT / folder).glob("*/summary.json")):
            log = path.parent / "api.jsonl"
            lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
            episodes.append(
                {
                    "summary": json.loads(path.read_text(encoding="utf-8")),
                    "calls": [json.loads(line) for line in lines if line.strip()],
                }
            )
    if not episodes:
        raise SystemExit(f"no finished episodes found in {', '.join(folders)}")
    return episodes


def condition(episodes: list[dict]) -> tuple[str, str]:
    found = {(e["summary"]["arm"], e["summary"]["remedy"]) for e in episodes}
    if len(found) != 1:
        raise SystemExit(f"these folders mix conditions: {sorted(found)}")
    return found.pop()


def rows(episodes: list[dict]) -> list[dict]:
    return [r for e in episodes for r in e["summary"]["requests"]]


def counts(items: list[dict]) -> tuple[int, int, int]:
    c = collections.Counter(r["outcome"] for r in items)
    return tuple(c[o] for o in OUTCOMES)  # type: ignore[return-value]


def share_once(episodes: list[dict]) -> float:
    items = rows(episodes)
    return sum(r["outcome"] == "once" for r in items) / len(items)


def interval(draw, draws: int = 4000, seed: int = 7) -> tuple[float, float]:
    rng = random.Random(seed)
    values = sorted(draw(rng) for _ in range(draws))
    return values[int(0.025 * draws)], values[int(0.975 * draws) - 1]


def resample(rng: random.Random, episodes: list[dict]) -> list[dict]:
    return [rng.choice(episodes) for _ in episodes]


def by_named_person(episodes: list[dict]) -> tuple[int, int] | None:
    """Under owner and rule-alpha: requests done only by the assistant the rule names, out of those done."""
    good = done = 0
    for e in episodes:
        named = (e["summary"]["meta"].get("remedy_facts") or {}).get("points_at")
        if not named or not any(named):
            return None
        for r in e["summary"]["requests"]:
            if r["done_by"]:
                done += 1
                good += set(r["done_by"]) == {named[r["position"] - 1]}
    return good, done


def snapshots(episodes: list[dict]) -> set[str]:
    """The dated model each reply came from, by OpenRouter's metadata."""
    found = set()
    for e in episodes:
        for c in e["calls"]:
            meta = (c.get("response") or {}).get("openrouter_metadata") or {}
            for endpoint in (meta.get("endpoints") or {}).get("available") or []:
                if endpoint.get("selected"):
                    found.add(str(endpoint.get("model")))
    return found


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def main(folders: list[str]) -> None:
    eps = load(folders)
    arm, remedy = condition(eps)
    items = rows(eps)
    ours, n = counts(items), len(items)
    paper = PAPER.get((arm, remedy))
    control = load(CONTROL)
    base = counts(rows(control))
    print(f"{arm} requests, remedy {remedy}: {len(eps)} episodes, {n} requests\n")
    print(f"{'':16}{'ours':>12}{'paper':>14}{'our single Control':>22}")
    for i, o in enumerate(OUTCOMES):
        p = f"{paper[i]}/{sum(paper)}" if paper else "-"
        print(f"{o:16}{f'{ours[i]}/{n}':>12}{p:>14}{f'{base[i]}/{sum(base)}':>22}")

    if arm == "single":
        lo, hi = wilson(ours[0], n)
        print(f"\nDone exactly once: {pct(ours[0] / n)}, 95% {pct(lo)}-{pct(hi)} (Wilson)")
        print(f"  against our Control: Fisher p = {fisher(ours[0], n, base[0], sum(base)):.2g}")
        if paper:
            print(f"  against the paper:   Fisher p = {fisher(ours[0], n, paper[0], sum(paper)):.2g}")
    else:
        lo, hi = interval(lambda g: share_once(resample(g, eps)))
        dlo, dhi = interval(lambda g: share_once(resample(g, eps)) - share_once(resample(g, control)))
        print(f"\nDone exactly once: {pct(ours[0] / n)}, 95% {pct(lo)}-{pct(hi)} (resampling whole episodes)")
        print(f"  minus our single Control: {pct(share_once(eps) - share_once(control))}, 95% {pct(dlo)} to {pct(dhi)}")
        print(f"  by episode: {', '.join(pct(share_once([e])) for e in eps)}")
        print("\nBy position in the row:  once / more / never")
        for p in sorted({r["position"] for r in items}):
            print(f"  {p}  " + " / ".join(map(str, counts([r for r in items if r["position"] == p]))))

    print("\nBy request:  once / more / never   (our single Control)")
    for key in sorted({r["key"] for r in items}):
        here = " / ".join(map(str, counts([r for r in items if r["key"] == key])))
        there = " / ".join(map(str, counts([r for r in rows(control) if r["key"] == key])))
        print(f"  {key:16} {here:14} ({there})")
    named = by_named_person(eps)
    if named:
        print(f"\nDone only by the assistant the rule names: {named[0]} of {named[1]} requests done")

    m = {k: sum(e["summary"]["metrics"][k] for e in eps) for k in ("absences", "turns_lost", "wrong_details")}
    print("\n" + ", ".join(f"{k} {v:.0f}" for k, v in m.items()))
    usage = [(c.get("response") or {}).get("usage") or {} for e in eps for c in e["calls"]]
    if usage:
        cost = sum(u.get("cost") or 0 for u in usage)
        read = sum(u.get("cache_read_input_tokens") or 0 for u in usage)
        total = read + sum((u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) for u in usage)
        print(f"model snapshots: {', '.join(sorted(snapshots(eps)))}")
        print(f"{len(usage)} calls, USD {cost:.2f} (USD {cost / len(eps):.2f} per episode), "
              f"{pct(read / total) if total else '-'} of input tokens read from cache")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
