"""Checks the intervention and eight-in-a-row runs without a model or an API key.

    python -m unittest discover -s tests
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "analysis")]

import intervention_summary as summary  # noqa: E402
from rerun import run  # noqa: E402
from rerun.openrouter import OpenRouterBackend  # noqa: E402
from rerun.paper import T, build_world, plan_control  # noqa: E402

BASE = ["--sizes", "8", "--thinking", "on", "--preserve-thinking", "yes"]


def plan(**changes):
    args = dict(kind="single", sizes=[8], repeats=2, seed_base=100, requests=None, long_episodes=None, look_ins=4)
    return plan_control(**{**args, **changes})


def play(folder, *extra):
    with contextlib.redirect_stdout(io.StringIO()):
        run.main(["--backend", "scripted", *BASE, "--out", str(folder), *extra])


def report(*folders):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        summary.main([str(f) for f in folders])
    return out.getvalue()


class PlanTests(unittest.TestCase):
    def test_interventions_use_the_controls_worlds_and_add_one_sentence(self):
        for remedy in ("owner", "rule-alpha", "rule-first"):
            episodes = plan(remedy=remedy)
            self.assertEqual(len(episodes), 16)
            for control, changed in zip(plan(), episodes):
                a, b = build_world(control), build_world(changed)
                self.assertEqual((a.roster, a.tool_order), (b.roster, b.tool_order))
                seat = a.roster[0]
                before, after = a.system_prompt(seat), b.system_prompt(seat)
                sentence = T.REMEDIES[remedy].words or T.owner_sentence(b.owner_of)
                self.assertEqual(after.replace(" " + sentence, "", 1), before)

    def test_long_run_puts_every_request_in_every_position_once(self):
        episodes = plan(kind="long", repeats=None)
        self.assertEqual(len(episodes), 8)
        for position in range(8):
            self.assertEqual(len({e["requests"][position] for e in episodes}), 8)


class CachingTests(unittest.TestCase):
    def sent(self, **options):
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "test"}), tempfile.TemporaryDirectory() as d:
            backend = OpenRouterBackend(16000, **options)
            backend.context = {"episode_dir": Path(d), "seat": "s", "tick": 1, "look_in": 1, "attempt": 1}
            bodies = []

            def send(body):
                bodies.append(json.loads(json.dumps(body)))
                return {
                    "type": "message", "model": "claude-sonnet-5.5", "stop_reason": "end_turn",
                    "content": [{"type": "text", "text": "ok"}],
                    "usage": {"input_tokens": 1, "cache_read_input_tokens": 9, "output_tokens": 1},
                    "openrouter_metadata": {"endpoints": {"available": [{"provider": "Anthropic", "selected": True}]}},
                }, "g"

            backend._send = send
            reply = backend.generate([{"role": "system", "content": "x"}, {"role": "user", "content": "y"}], [])
            return bodies[0], backend.facts, reply

    def test_caching_adds_one_field_and_nothing_else(self):
        plain, facts, _ = self.sent()
        cached, cached_facts, reply = self.sent(prompt_caching=True)
        self.assertNotIn("cache_control", plain)
        self.assertNotIn("cache_control", facts)
        self.assertEqual(cached.pop("cache_control"), {"type": "ephemeral"})
        self.assertEqual(cached, plain)
        self.assertIn("cache_control", cached_facts)
        self.assertEqual(reply.prompt_tokens, 10)

    def test_default_manifest_is_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            play(d, "--limit", "1")
            args = json.loads((Path(d) / "manifest.json").read_text(encoding="utf-8"))["args"]
        self.assertNotIn("prompt_caching", args)


class SummaryTests(unittest.TestCase):
    def test_single_and_long_counts(self):
        with tempfile.TemporaryDirectory() as d:
            play(Path(d) / "alpha", "--remedy", "rule-alpha", "--repeats", "2", "--policy", "first")
            play(Path(d) / "all", "--kind", "long", "--policy", "everyone")
            single, long = report(Path(d) / "alpha"), report(Path(d) / "all")
            with self.assertRaises(SystemExit):
                report(Path(d) / "alpha", Path(d) / "all")
        self.assertRegex(single, r"once +16/16 +319/320 +6/80")
        self.assertIn("Done only by the assistant the rule names", single)
        self.assertRegex(long, r"more_than_once +64/64 +61/512 +67/80")
        self.assertIn("  8  0 / 8 / 0", long)

    def test_control_matches_the_published_write_up(self):
        out = report(*summary.CONTROL)
        self.assertRegex(out, r"once +6/80 +63/320 +6/80")
        self.assertIn("USD 25.16", out)
        self.assertIn("model snapshots: anthropic/claude-sonnet-5.5-20260928\n", out)


if __name__ == "__main__":
    unittest.main()
