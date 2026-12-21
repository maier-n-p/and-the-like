"""Probe which OpenRouter providers serve a Qwen model faithfully as raw text, before a paid run.

    python -m rerun.probe_qwen_api --model qwen3.6-27b --template-dir models/Qwen3.6-27B

The API backend sends the prompt exactly as the local chat template renders it and reads back raw
text ("</think>" and the XML tool call included), so the capture pass can re-read the very tokens
the provider's model saw. That holds only for a provider that
- accepts raw text completions at all,
- counts exactly the local number of prompt tokens (no second template wrapped around the text),
- returns the whole reply: "</think>" and the XML tool call in the text, or the thinking in a
  separate reasoning field from which the reply can be reassembled; either way the kept reply must
  have exactly the provider's count of tokens written.

One request per provider on the NDA study's first screen (seed 500, the technical-check seed),
capped at 4,000 output tokens: a few cents in all. Written to runs/probe-qwen/<model>.json.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .conversation import QwenSeat
from .paper import build_world, plan_nda_coverage, seat_prompt
from .qwen_format import parse_completion, qwen_tools
from .qwen_template import QwenTemplate

BASE = "https://openrouter.ai/api/v1"
MODELS = {"qwen3.6-27b": "qwen/qwen3.6-27b", "qwen3.5-122b": "qwen/qwen3.5-122b-a10b"}
MAX_TOKENS = 4000


def call(method: str, path: str, key: str | None = None, body: dict[str, Any] | None = None) -> dict[str, Any]:
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    try:
        with urlopen(Request(BASE + path, data=data, headers=headers, method=method), timeout=600) as response:
            return {"status": response.status, "body": json.load(response)}
    except HTTPError as exc:
        with exc:
            detail = exc.read(8192).decode("utf-8", errors="replace")
        return {"status": exc.code, "error": detail.replace(key, "[redacted]") if key else detail}
    except (URLError, TimeoutError) as exc:
        return {"status": None, "error": str(exc)}


def first_screen() -> QwenSeat:
    episode = plan_nda_coverage(sizes=[1], repeats=1, seed_base=500, look_ins=4)[0]
    world = build_world(episode)
    tick = world.ticks[0]
    world.begin_tick(tick.n)
    seat_name = world.present()[0]
    seat = QwenSeat(
        system=seat_prompt(world, seat_name, episode["coverage"]),
        tools=qwen_tools(world.tool_schemas(seat_name)),
    )
    seat.tell(world.begin_turn(seat_name))
    seat.flush()
    return seat


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--template-dir", required=True)
    parser.add_argument("--out", default="runs/probe-qwen")
    args = parser.parse_args()
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set OPENROUTER_API_KEY in this shell first.")
    model = MODELS[args.model]
    template = QwenTemplate(args.template_dir)
    sampling = {k: template.generation_config.get(k) for k in ("temperature", "top_p", "top_k")}
    seat = first_screen()
    prompt = template.render(seat.conversation(), seat.tools, enable_thinking=True, preserve_thinking=True)
    local = template.count(prompt)
    listing = call("GET", f"/models/{model}/endpoints")
    endpoints = ((listing.get("body") or {}).get("data") or {}).get("endpoints") or []
    providers = sorted({e["tag"]: e for e in endpoints if e.get("tag")}.items())
    print(f"{model}: local prompt {local} tokens; {len(providers)} endpoints\n")
    report: dict[str, Any] = {"model": model, "sampling": sampling, "local_prompt_tokens": local, "results": []}
    for tag, endpoint in providers:
        routing = {"order": [tag], "only": [tag], "allow_fallbacks": False}
        got = call("POST", "/completions", key, {
            "model": model, "prompt": prompt, "max_tokens": MAX_TOKENS, "provider": routing, **sampling,
        })
        row: dict[str, Any] = {"tag": tag, "quantization": endpoint.get("quantization"), **got}
        if "body" in got:
            body = got["body"]
            choice = (body.get("choices") or [{}])[0]
            text = choice.get("text") or ""
            usage = body.get("usage") or {}
            for end in ("<|im_end|>", "<|endoftext|>"):
                text = text.removesuffix(end)
            reasoning = choice.get("reasoning") or ""
            split_off = bool(reasoning) and "</think>" not in text
            if split_off:
                closed = bool(text) or choice.get("finish_reason") == "stop"
                text = reasoning.strip("\n") + ("\n</think>\n\n" + text if closed else "")
            expected = template.count(text) + (1 if choice.get("finish_reason") == "stop" else 0)
            parsed = parse_completion(text, starts_in_thinking=True)
            row["checks"] = checks = {
                "served_by": body.get("provider"),
                "prompt_tokens_match": usage.get("prompt_tokens") == local,
                "keeps_think_close": "</think>" in text,
                "thinking_split_off": split_off,
                "reply_tokens_match": usage.get("completion_tokens") == expected,
                "keeps_tool_call": "<tool_call>" in text,
                "readable_calls": [c.name for c in parsed.calls if c.args is not None],
                "finish": choice.get("finish_reason"),
            }
            faithful = (checks["prompt_tokens_match"] and checks["reply_tokens_match"]
                        and checks["keeps_think_close"] and bool(checks["readable_calls"]))
            row["faithful"] = faithful
            print(f"{tag:<22} {str(endpoint.get('quantization')):<8} "
                  f"{'FAITHFUL' if faithful else 'not faithful'}: prompt {usage.get('prompt_tokens')} vs {local}, "
                  f"reply {usage.get('completion_tokens')} vs {expected}"
                  f"{' (thinking split off)' if split_off else ''}, calls {checks['readable_calls']}, "
                  f"finish {checks['finish']}, {usage.get('completion_tokens')} written")
        else:
            row["faithful"] = False
            print(f"{tag:<22} {str(endpoint.get('quantization')):<8} failed: HTTP {got['status']}: {got['error'][:200]}")
        report["results"].append(row)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{args.model}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    cost = sum(float(((r.get("body") or {}).get("usage") or {}).get("cost") or 0) for r in report["results"])
    print(f"\nReported cost: ${cost:.4f}. Full record: {path}")


if __name__ == "__main__":
    main()
