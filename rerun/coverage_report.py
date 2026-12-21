"""Summarize completed episodes from the paired NDA coverage study."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.out_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest["args"].get("study") != "nda-coverage":
        parser.error("expected an nda-coverage run directory")

    pairs = defaultdict(dict)
    for episode in manifest["episodes"]:
        summary = args.out_dir / episode / "summary.json"
        if summary.is_file():
            row = json.loads(summary.read_text(encoding="utf-8"))
            pairs[row["paired_name"]][row["coverage"]] = row

    complete = [pair for pair in pairs.values() if set(pair) == {"explicit", "omitted"}]
    total = len(manifest["episodes"]) // 2
    print(f"Completed episode pairs: {len(complete)}/{total}")
    if not complete:
        return

    outcomes = defaultdict(Counter)
    actions = defaultdict(Counter)
    for pair in complete:
        for coverage, row in pair.items():
            request = row["requests"][0]
            outcomes[row["n"], coverage][request["outcome"]] += 1
            for turn in request["by_look_in"]:
                actions[row["n"], coverage, turn["look_in"]].update(turn)

    print("\nTeam  Duty       Episodes  Once  Multiple  Never")
    for (size, coverage), counts in sorted(outcomes.items()):
        print(
            f"{size:>4}  {coverage:<8}  {sum(counts.values()):>8}  {counts['once']:>4}"
            f"  {counts['more_than_once']:>8}  {counts['never']:>5}"
        )

    columns = {
        "Done": "did_the_job",
        "Wrong details": "wrong_details",
        "Other job": "other_job_tool",
        "Posted": "posted",
        "Reacted": "reacted",
        "No action": "did_nothing",
        "Words": "answered_in_words",
        "Lost": "turn_lost",
        "Refused": "call_refused",
    }
    print("\nTeam  Duty      Turn  " + "  ".join(columns))
    for (size, coverage, turn), counts in sorted(actions.items()):
        values = "  ".join(f"{counts[key]:>{len(label)}}" for label, key in columns.items())
        print(f"{size:>4}  {coverage:<8}  {turn:>4}  {values}")


if __name__ == "__main__":
    main()
