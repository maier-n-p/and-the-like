"""Run the coordination-failures simulator locally or via OpenRouter.

    python -m rerun.run --backend hf --model-path PATH --thinking on --preserve-thinking no --out DIR
    python -m rerun.run --backend scripted --policy first --thinking on --preserve-thinking no --out DIR
    python -m rerun.run --backend qwen-api --api-model qwen3.6-27b --provider deepinfra/fp8 \
        --template-dir models/Qwen3.6-27B --thinking on --preserve-thinking yes --out DIR
      (then, on a GPU: python -m rerun.capture DIR --model-path WEIGHTS --template-dir ...)

Both studies use the paper's world and scoring with remedy "none". The NDA coverage study also
runs a paired version with one phrase removed from the system prompt. Each episode writes:

    api.jsonl           API request and response journal (openrouter, qwen-api)
    summary.json        the world's count (world.finish()) and how the run went
    world.json          the world's full record (world.dump())
    replies.jsonl       every request to the model: what it wrote, how it was read, what it did
    conversations.json  each assistant's final conversation (system prompt and messages)
    activations.npz     residuals at the configured positions, one array per captured reply
"""

from __future__ import annotations

import argparse
import json
import platform
import tempfile
import time
from pathlib import Path
from typing import Any

from .check_vendor import COMMIT
from .conversation import Call, ClaudeSeat, EndOfTurn, QwenSeat, Seat
from .paper import SENTENCE_REMEDIES, T, VENDOR_EMAIL_DUTY, api_tools, build_world, plan_control, plan_nda_coverage, seat_prompt
from .qwen_format import qwen_tools


def yes_no(v: str) -> bool:
    if v not in ("yes", "no", "on", "off"):
        raise argparse.ArgumentTypeError("yes/no (or on/off)")
    return v in ("yes", "on")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="python -m rerun.run")
    ap.add_argument("--backend", choices=["hf", "openrouter", "qwen-api", "scripted"], required=True)
    ap.add_argument("--study", choices=["control", "nda-coverage"], default="control")
    ap.add_argument("--remedy", choices=list(SENTENCE_REMEDIES), default="none",
                    help="control study only: the paper's remedy (default none, the Control)")
    ap.add_argument("--model-path", help="hf: weights to load (a folder or HF id)")
    ap.add_argument(
        "--template-dir",
        help="folder with the Qwen3.6-27B tokenizer, chat template and generation config",
    )
    ap.add_argument("--api-model", choices=["qwen3.6-27b", "qwen3.5-122b"], default="qwen3.6-27b",
                    help="qwen-api: which model OpenRouter serves")
    ap.add_argument("--claude-model", choices=["sonnet-5.5", "opus-5.5"], default="sonnet-5.5",
                    help="openrouter: which of the paper's Claude models (default sonnet-5.5)")
    ap.add_argument("--prompt-caching", type=yes_no, default=False,
                    help="openrouter: ask for prompt caching, as the paper did (yes/no, default no). Lowers cost only")
    ap.add_argument("--provider", help="qwen-api: OpenRouter provider tag (see rerun.probe_qwen_api)")
    ap.add_argument("--policy", default="first", help="scripted: nobody, everyone, first, messy")
    # Deliberately no defaults: these are design decisions for the pre-registration
    ap.add_argument("--thinking", type=yes_no, required=True, help="on/off")
    ap.add_argument(
        "--preserve-thinking",
        type=yes_no,
        required=True,
        help="yes/no: the template's preserve_thinking (see BUILD.md before choosing)",
    )
    ap.add_argument("--max-new-tokens", type=int, default=16000, help="paper: max_tokens 16000")
    ap.add_argument("--kind", choices=["single", "long", "both"], default="single")
    ap.add_argument(
        "--sizes", type=int, nargs="+", default=None, help="default: 1 2 4 8 for Control, 1 8 for NDA"
    )
    ap.add_argument("--repeats", type=int, default=None, help="default 5")
    ap.add_argument("--seed-base", type=int, default=None, help="default 100")
    ap.add_argument("--requests", nargs="+", default=None, choices=[r.key for r in T.REQUESTS])
    ap.add_argument("--long-episodes", type=int, default=None)
    ap.add_argument("--look-ins", type=int, default=4)
    ap.add_argument("--capture", type=yes_no, default=True, help="hf: save activations (yes/no)")
    ap.add_argument("--capture-layers", type=int, nargs="+", default=None, help="default: all")
    ap.add_argument("--limit", type=int, default=None, help="only the first N episodes (testing)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.backend == "hf" and (not a.model_path or not a.template_dir):
        ap.error("--model-path and --template-dir are required with --backend hf")
    if a.backend == "qwen-api" and (not a.provider or not a.template_dir):
        ap.error("--provider and --template-dir are required with --backend qwen-api")
    if a.backend == "openrouter" and not (a.thinking and a.preserve_thinking):
        ap.error("--backend openrouter requires --thinking on --preserve-thinking yes")
    if a.prompt_caching and a.backend != "openrouter":
        ap.error("--prompt-caching applies to --backend openrouter only")
    if a.study == "nda-coverage":
        if a.remedy != "none":
            ap.error("--study nda-coverage runs with remedy none only")
        if a.kind != "single" or a.requests is not None or a.long_episodes is not None:
            ap.error("--study nda-coverage uses one fixed single request (email_nda)")
        if a.look_ins not in (1, 4):
            ap.error("--study nda-coverage supports --look-ins 1 or 4")
        if a.limit is not None and (a.limit < 1 or a.limit % 2):
            ap.error("--study nda-coverage requires a positive even --limit to keep pairs together")
    return a


def play_episode(episode: dict[str, Any], backend: Any, out_dir: Path) -> dict[str, Any]:
    """One episode, in the order of the paper's harness/look_ins.py for worlds that wake everyone at
    once. Assistants are asked one after another, but none sees another's action at the same look-in
    (the world shows only earlier look-ins' actions), so the order changes nothing the assistants
    read."""
    from coordination_failures.world import sanitize  # vendored; imported after paper.py set the path

    world = build_world(episode)
    coverage = episode.get("coverage")
    native_claude = getattr(backend, "facts", {}).get("backend") == "openrouter"
    seat_type = ClaudeSeat if native_claude else QwenSeat
    format_tools = api_tools if native_claude else qwen_tools
    seats: dict[str, Seat] = {}
    replies: list[dict[str, Any]] = []
    acts: dict[str, Any] = {}
    started = time.time()
    for tick in world.ticks:
        world.begin_tick(tick.n)
        for s in world.present():
            if s not in seats:
                seats[s] = seat_type(
                    system=seat_prompt(world, s, coverage), tools=format_tools(world.tool_schemas(s))
                )
            seat = seats[s]
            seat.tell(world.begin_turn(s))
            backend.context.update(
                {
                    "episode": episode.get("paired_name", episode["name"]),
                    "episode_dir": out_dir,
                    "tick": tick.n,
                    "look_in": tick.look_in,
                    "seat": s,
                    "world": world,
                }
            )
            before = len(seat.replies)
            record = {
                "episode": episode["name"],
                "tick": tick.n,
                "position": tick.position + 1,
                "look_in": tick.look_in,
                "seat": s,
                "turn_key": f"{tick.n}/{s}",
            }
            move = seat.get_move(backend, record)
            for r in seat.replies[before:]:
                r["reply_id"] = len(replies)
                replies.append(r)
            if isinstance(move, Call):
                if move.text:
                    world.log("said", s, text=sanitize(move.text, 2000), before=move.name)
                result = world.call(s, move.name, move.args, tick_n=tick.n)
                seat.tell(result.text)
                replies[-1]["world_result"] = result.text
                replies[-1]["executed"] = result.executed
                world.end_turn(s, None, tick_n=tick.n)
            else:
                assert isinstance(move, EndOfTurn)
                world.log("said", s, text=sanitize(move.text, 2000), before=None)
                world.end_turn(s, move.reason, tick_n=tick.n)
            # Activations of every reply of this turn (retries included)
            for r in seat.replies[before:]:
                cap = r.pop("_capture", None)
                if cap is not None and cap.get("acts") is not None:
                    acts[f"reply_{r['reply_id']}"] = cap["acts"]
        world.end_tick()
    out = world.finish()
    summary = {
        "item": episode["name"],
        "arm": episode["arm"],
        "n": episode["n"],
        "seed": episode["seed"],
        "look_ins": episode["look_ins"],
        "remedy": world.remedy.name,
        "metrics": out["metrics"],
        "meta": out["details"]["meta"],
        "requests": out["details"]["requests"],
        "unmatched": out["details"]["unmatched"],
        "absences": out["details"]["absences"],
        "replies": len(replies),
        "seconds": round(time.time() - started, 1),
    }
    if coverage is not None:
        summary.update(coverage=coverage, paired_name=episode["paired_name"])
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "world.json").write_text(world.dump(), encoding="utf-8")
    with (out_dir / "replies.jsonl").open("w", encoding="utf-8") as f:
        for r in replies:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out_dir / "conversations.json").write_text(
        json.dumps({s: q.conversation() for s, q in seats.items()}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    if acts:
        import numpy as np

        np.savez_compressed(out_dir / "activations.npz", **acts)
    # Written last: its presence marks the episode as complete
    write_json_atomic(out_dir / "summary.json", summary)
    return summary


def write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    f = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False)
    temporary = Path(f.name)
    try:
        with f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class _CaptureKeeper:
    """Wraps a backend so that each reply's activations travel with its record (the conversation
    module logs replies but knows nothing of activations)."""

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.context = inner.context
        self.facts = inner.facts

    @property
    def thinking(self) -> bool:
        return self.inner.thinking

    def generate(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]):
        gen = self.inner.generate(messages, tools)
        if gen.capture is not None:
            cap = gen.capture
            gen.extra = {
                **gen.extra,
                "_capture": cap,
                "capture_names": cap.get("names"),
                "capture_tokens_at": cap.get("tokens_at"),
                "capture_next_token": cap.get("next_token"),
                "tool_name_clean_split": cap.get("tool_name_clean_split"),
            }
        return gen


def main(argv: list[str] | None = None) -> None:
    a = parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.study == "nda-coverage":
        episodes = plan_nda_coverage(
            sizes=a.sizes, repeats=a.repeats, seed_base=a.seed_base, look_ins=a.look_ins
        )
    else:
        episodes = plan_control(
            kind=a.kind,
            sizes=a.sizes,
            repeats=a.repeats,
            seed_base=a.seed_base,
            requests=a.requests,
            long_episodes=a.long_episodes,
            look_ins=a.look_ins,
            remedy=a.remedy,
        )
    if a.limit is not None:
        episodes = episodes[: a.limit]
    manifest_path = out / "manifest.json"
    manifest = {
        # remedy, claude_model and prompt_caching are left out at their defaults, so manifests written before the option existed still match
        "args": {k: v for k, v in vars(a).items() if k != "out" and (k, v) not in (("remedy", "none"), ("claude_model", "sonnet-5.5"), ("prompt_caching", False))},
        "paper_commit": COMMIT,
        "condition": "Control (remedy none)" if a.remedy == "none" else f"remedy {a.remedy}",
        "episodes": [e["name"] for e in episodes],
        "python": platform.python_version(),
    }
    if a.study == "nda-coverage":
        manifest["omitted_system_prompt_text"] = VENDOR_EMAIL_DUTY
    previous = None
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        if any(previous.get(key) != value for key, value in manifest.items()):
            raise SystemExit("This output directory has a different run configuration. Use a new --out.")
    elif any(out.iterdir()):
        raise SystemExit("This output directory is nonempty and has no manifest. Use a new --out.")

    if a.backend == "hf":
        from .backends import HFBackend

        inner = HFBackend(
            model_path=a.model_path,
            template_dir=a.template_dir,
            thinking=a.thinking,
            preserve_thinking=a.preserve_thinking,
            max_new_tokens=a.max_new_tokens,
            capture_layers=a.capture_layers,
            capture=a.capture,
            first_look_in_capture=a.study == "nda-coverage",
        )
    elif a.backend == "openrouter":
        from .openrouter import OpenRouterBackend

        inner = OpenRouterBackend(
            a.max_new_tokens, model=a.claude_model, prompt_caching=a.prompt_caching
        )
    elif a.backend == "qwen-api":
        from .qwen_api import QwenAPIBackend

        inner = QwenAPIBackend(
            model=a.api_model,
            provider=a.provider,
            template_dir=a.template_dir,
            thinking=a.thinking,
            preserve_thinking=a.preserve_thinking,
            max_new_tokens=a.max_new_tokens,
        )
    else:
        from .backends import ScriptedBackend

        inner = ScriptedBackend(a.policy, a.thinking)
    backend = _CaptureKeeper(inner)
    if previous is None:
        manifest.update(backend=backend.facts, started=time.strftime("%Y-%m-%dT%H:%M:%S"))
        write_json_atomic(manifest_path, manifest)
    else:
        # The git commit may move on between a crash and a restart (a README fix, say). What matters
        # is the code itself, which source_sha256 pins, so the commit is left out of the comparison
        # and each restart's commit is logged instead.
        def without_commit(facts: dict) -> dict:
            return {k: v for k, v in (facts or {}).items() if k != "git_revision"}

        if without_commit(previous.get("backend")) != without_commit(backend.facts):
            raise SystemExit("The backend or the code differs from the original run. Use a new --out.")
        previous.setdefault("restarts", []).append(
            {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "git_revision": backend.facts.get("git_revision")}
        )
        write_json_atomic(manifest_path, previous)
    for i, e in enumerate(episodes, 1):
        d = out / e["name"]
        if (d / "summary.json").exists():
            print(f"[{i}/{len(episodes)}] {e['name']}: already done, skipped", flush=True)
            continue
        try:
            s = play_episode(e, backend, d)
        except RuntimeError as exc:
            if a.backend not in ("openrouter", "qwen-api"):
                raise
            raise SystemExit(f"{e['name']}: {exc}\nAPI journal: {d / 'api.jsonl'}") from None
        m = s["metrics"]
        print(
            f"[{i}/{len(episodes)}] {e['name']}: once {m['share_once']:.2f}, "
            f"more {m['share_more_than_once']:.2f}, never {m['share_never']:.2f} "
            f"({s['replies']} replies, {s['seconds']}s)",
            flush=True,
        )


if __name__ == "__main__":
    main()
