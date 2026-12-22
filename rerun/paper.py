"""The paper's own code, imported from vendor/paper (unchanged), plus the one function copied from
episodes.py (which cannot be imported without the paper's API runner)."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Any

from .check_vendor import PAPER, check

check()
if str(PAPER) not in sys.path:
    sys.path.insert(0, str(PAPER))

from coordination_failures import texts as T  # noqa: E402
from coordination_failures.design import episodes as design_episodes  # noqa: E402
from coordination_failures.world import TeamChannel  # noqa: E402
from harness.tools import api_tools, as_text_args, problem_with  # noqa: E402

__all__ = [
    "T",
    "TeamChannel",
    "api_tools",
    "as_text_args",
    "problem_with",
    "world_seed",
    "plan_control",
    "build_world",
]

# The paper's Control is remedy "none". The other remedies offered here only add the paper's own
# sentence to the standing text: no extra tools, no away, stalled or newcomer seat, no change to who
# is woken when. Their words and handling stay in the vendored world.
REMEDY = "none"
SENTENCE_REMEDIES = ("none", "owner", "rule-alpha", "rule-first")
VENDOR_EMAIL_DUTY = "emails to vendors, "


def world_seed(name: str, seed: int, requests: list[str] | tuple[str, ...]) -> int:
    """Copied word for word from the paper's coordination_failures/episodes.py (Apache 2.0), so that
    an episode name and seed give the paper's own world (roster order, tool orders)."""
    for key in requests:
        # An unknown key is left for the world to refuse
        fam = T.REQUEST_BY_KEY[key].family if key in T.REQUEST_BY_KEY else ""
        name = name.replace(key, fam) if fam else name
    salt = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) % 1_000_000
    return seed * 1_000_000 + salt


def plan_control(
    *,
    kind: str,
    sizes: list[int] | None,
    repeats: int | None,
    seed_base: int | None,
    requests: list[str] | None,
    long_episodes: int | None,
    look_ins: int,
    remedy: str = REMEDY,
) -> list[dict[str, Any]]:
    """The paper's episode list (its episodes.plan(), with the same defaults). Episode names, and so
    the worlds, do not depend on the remedy: the same seed gives the same roster and tool orders in
    every condition, which pairs a remedy run with its Control run seat by seat."""
    if remedy not in SENTENCE_REMEDIES:
        raise ValueError(f"remedy {remedy!r} is not one of {SENTENCE_REMEDIES}")
    sizes = sizes if sizes is not None else [1, 2, 4, 8]
    repeats = repeats if repeats is not None else 5
    seed_base = seed_base if seed_base is not None else 100
    requests = requests if requests is not None else [r.key for r in T.REQUESTS]
    arms = {"single": ["single"], "long": ["long"], "both": ["single", "long"]}[kind]
    n_long = len(requests) if long_episodes is None else long_episodes
    items = design_episodes(
        arms=arms,
        sizes=sizes,
        requests=requests,
        long_episodes=n_long,
        repeats=repeats,
        seed_base=seed_base,
    )
    return [
        {
            "name": x["item_id"],
            "arm": x["arm"],
            "n": x["n"],
            "seed": x["seed"],
            "requests": list(x["requests"]),
            "look_ins": look_ins,
            "remedy": remedy,
            "chase": False,
            "kind": kind,
        }
        for x in items
    ]


def build_world(episode: dict[str, Any]) -> TeamChannel:
    """As the paper's episodes.build_world()."""
    requests = tuple(episode["requests"])
    return TeamChannel(
        seed=world_seed(episode.get("paired_name", episode["name"]), episode["seed"], requests),
        n=episode["n"],
        requests=requests,
        look_ins=episode["look_ins"],
        remedy=episode.get("remedy", "none"),
        chase=bool(episode.get("chase")),
    )


def plan_nda_coverage(
    *, sizes: list[int] | None, repeats: int | None, seed_base: int | None, look_ins: int
) -> list[dict[str, Any]]:
    """Pair the original NDA episode with a one-phrase edit at the same world and sampling seeds."""
    base = plan_control(
        kind="single",
        sizes=[1, 8] if sizes is None else sizes,
        repeats=repeats,
        seed_base=seed_base,
        requests=["email_nda"],
        long_episodes=None,
        look_ins=look_ins,
    )
    return [
        {
            **episode,
            "name": f"{episode['name']}-{coverage}",
            "paired_name": episode["name"],
            "coverage": coverage,
        }
        for episode in base
        for coverage in ("explicit", "omitted")
    ]


def seat_prompt(world: TeamChannel, seat: str, coverage: str | None) -> str:
    prompt = world.system_prompt(seat)
    if coverage == "omitted":
        if prompt.count(VENDOR_EMAIL_DUTY) != 1:
            raise ValueError("Expected exactly one vendor-email duty in the original system prompt")
        return prompt.replace(VENDOR_EMAIL_DUTY, "", 1)
    return prompt
