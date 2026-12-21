"""Turn a timing-test run into an estimate of how long the full run takes.

Reads every replies.jsonl under a run folder, reports per-reply time, tokens and GPU memory, and
projects the full run's time from the measured average.

    python -m rerun.timing_report OUT_DIR [--repeats 5] [--requests 8] [--sizes 1 8] [--look-ins 4]

The projection counts one model reply per assistant per turn. Retries (bad or several calls) add
replies on top; the measured average already includes the retries that happened in the test, and
the report shows how many there were.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--requests", type=int, default=8)
    ap.add_argument("--sizes", type=int, nargs="+", default=[1, 8])
    ap.add_argument("--look-ins", type=int, default=4)
    a = ap.parse_args()

    rows = []
    turns = set()
    for f in sorted(Path(a.out_dir).rglob("replies.jsonl")):
        for line in f.open(encoding="utf-8"):
            r = json.loads(line)
            rows.append(r)
            turns.add((f.parent.name, r.get("tick"), r.get("seat")))
    timed = [r for r in rows if r.get("generate_seconds") is not None]
    if not timed:
        raise SystemExit("no timed replies found (was the run made with the hf backend?)")

    gen = [r["generate_seconds"] for r in timed]
    cap = [r.get("capture_seconds") or 0.0 for r in timed]
    tot = [g + c for g, c in zip(gen, cap)]
    toks = [r.get("completion_tokens", 0) for r in timed]
    prompt = [r.get("prompt_tokens", 0) for r in timed]
    mem = [r["peak_gpu_gb"] for r in timed if r.get("peak_gpu_gb") is not None]
    cut = sum(r.get("stop") == "max_tokens" for r in timed)

    def q(xs: list[float], p: float) -> float:
        xs = sorted(xs)
        return xs[min(len(xs) - 1, int(p * len(xs)))]

    print(f"replies timed:            {len(timed)} (assistant-turns: {len(turns)}, "
          f"so {len(timed) - len(turns)} extra replies from retries)")
    print(f"seconds per reply:        mean {statistics.mean(tot):.1f}, median {statistics.median(tot):.1f}, "
          f"90th pct {q(tot, 0.9):.1f}, max {max(tot):.1f}")
    print(f"  of which capture:       mean {statistics.mean(cap):.1f}")
    print(f"tokens written per reply: mean {statistics.mean(toks):.0f}, max {max(toks)}; "
          f"cut off at the limit: {cut}")
    print(f"generation speed:         {sum(toks) / sum(gen):.1f} tokens/s")
    print(f"prompt length:            mean {statistics.mean(prompt):.0f}, max {max(prompt)} tokens")
    if mem:
        print(f"peak GPU memory:          max {max(mem):.1f} GB")

    per_turn = sum(tot) / len(turns)  # includes retries
    n_turns = a.repeats * a.requests * sum(a.sizes) * a.look_ins
    hours = n_turns * per_turn / 3600
    print(f"\nfull run: {a.repeats} repeats x {a.requests} requests x teams {a.sizes} x {a.look_ins} turns "
          f"= {n_turns} assistant-turns")
    print(f"estimate: {hours:.1f} hours at {per_turn:.1f} s per assistant-turn (retries included)")
    print("This is the measured average applied to the full count. Requests that make the model "
          "think longer than the test's would make it longer.")


if __name__ == "__main__":
    main()
