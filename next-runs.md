# Next runs (plan, 22 December 2026)

This plan follows the preregistered pilot ([results-claude-pilot.md](results-claude-pilot.md)). The pilot found the NDA request at ceiling: on teams of eight, nearly every assistant sent it on turn one, with or without "emails to vendors" in the prompt. None of the runs below is preregistered. They are exploratory, and will be reported as such.

## Why these runs

1. **Check the setup against the paper.** Before anything new, we re-run the paper's own Control condition and compare it with the paper's Appendix Table B1. Before the run, an audit compared our runner with the paper's harness ([BUILD.md](BUILD.md), "Claude path vs the paper's harness"). It found the prompts, tools, settings, turn rules and scoring the same, with six small differences not expected to move outcomes.
2. **Find the requests where assistants hesitate.** The NDA is always done, and usually more than once. Other requests split. In the reproduction, the hotel booking (prepaid, non-refundable) was never done in 7 of 10 episodes: the assistants claimed it, asked for confirmation and waited. Requests like that are where an unlisted duty ("and the like") might matter, and where the Jacobian-lens reading has both acting and holding back to compare.

## 1. Claude Sonnet 5.5: reproduce the paper's Control

The design matches the paper's Control: all 8 single requests, teams of eight, 4 turns. The route is OpenRouter, provider Anthropic only. The measured cost is USD 0.31 per episode.

| Batch | Seeds | Episodes | Folder | Cost | Status |
|---|---|---|---|---|---|
| A | 100–104 | 40 | `runs/paper-control-n8` | ≈ USD 12.50 | done |
| B | 105–109 | 40 | `runs/paper-control-n8-s105` | ≈ USD 12.50 | done |

**Outcome (22 December 2026).** Both batches are done, for USD 25.16 in total. The results don't match the paper: 8% (7.5%)[^exact] done exactly once against the paper's 20%, which is clearly outside the margin. So, by the rule below, batch C is not needed. Write-up: [results-claude-control.md](results-claude-control.md).

- **How precise:** with batch A alone (5 runs per request), chance alone moves the "done exactly once" share by about ±12 points around the paper's 20%. With A and B together (10 per request), it's about ±9 points. The paper had 40 per request (320 per model).
- **When to stop:** after batch B, compare with Table B1. If the pooled shares sit clearly inside or clearly outside that margin, stop. If they're borderline, add batch C (seeds 110–114, about USD 12.50).
- **Separate folders:** each batch has its own folder, because the runner refuses to mix configurations in one folder. The comparison pools the batches.

Batch B, run from the repo folder after `setkey`:

```powershell
python -m rerun.run --backend openrouter --study control --sizes 8 --seed-base 105 --thinking on --preserve-thinking yes --out runs/paper-control-n8-s105
```

## 2. Qwen3.6-27B: the same Control, written by the model itself

**Decision (22 December 2026): generate on-policy on a rented GPU.** The full-precision model writes its own replies, and its activations are recorded as it goes.

The earlier plan was different: generate replies through the API (Chutes, FP8), then replay them on a GPU at full precision. Research on FP8 versus full precision finds the two rarely pick a different next token, but when they do, it is at near-tie moments. Hesitating between acting and waiting is exactly such a moment, so the split design would be weakest where we want to look. On-policy generation removes the question. It costs more GPU time (an estimated 4–5 hours per 40 episodes, to be measured), which the budget allows.

| Run | Seeds | Episodes | Where | Cost | Status |
|---|---|---|---|---|---|
| Qwen Control, on-policy, with activations, teams of 1 and 8 | 100–109 | 160 (80 per team size) | rented 80 GB GPU (H100 or A100 80GB) | ≈ 11–12 GPU hours, to be measured | to prepare |
| Qwen Control via API (FP8), optional | 100–104 | 40 | OpenRouter, Chutes | ≈ USD 2 | ready to run |

- **The lens analysis is preregistered** in [preregistration-lens.md](preregistration-lens.md). Teams of one are included for its alone-versus-team comparison. They add about one eighth to the GPU time, since a team of one has one assistant instead of eight.
- **Optional FP8 comparison:** on the same seeds, the API run shows whether FP8 changes *behaviour*, not just activations. It is not needed for the lens work.
- **GPU provider:** a per-hour service, not Colab. Colab's free tier offers only small GPUs, and its paid plans don't guarantee an 80 GB card.
- **More episodes later:** if the lens analysis needs more cases, the GPU run extends by seeds (110 onward) in its own folder.

Command for the optional API run, from the repo folder after `setkey`:

```powershell
python -m rerun.run --backend qwen-api --api-model qwen3.6-27b --provider chutes/fp8 --template-dir models/Qwen3.6-27B --study control --sizes 8 --thinking on --preserve-thinking yes --out runs/qwen-control-n8
```

**Before renting a GPU:**
- Check the on-policy mode (`--backend hf`) at full size. So far it has only been tested with a 0.8B model on a CPU.
- Measure its real speed.
- Make sure a run can be resumed after a disconnect. Finished episodes are already skipped on restart.
- Write a step-by-step runbook: which machine to pick, then lines to paste in order (model download, repo clone, run, getting results back).

## 3. Claude Sonnet 5.5: the paper's interventions, and eight requests in a row

Planned on 25 December 2026. The three interventions ran on 26 December 2026 ([results-claude-interventions.md](results-claude-interventions.md)); eight requests in a row is skipped for now. Sizes, stopping rules, costs and commands are in [plan-interventions.md](plan-interventions.md).

## 4. Later

- **Requests A and B ("and the like").** Two twins of the NDA email, written word for word except the recipient: a reseller partner, and an awards office (see [build-plan.md](build-plan.md), item 3). They wait for the reproduction, which shows whether a request that is not at ceiling would make a better twin.
- **Qwen3.5-122B-A10B:** parked (see [BUILD.md](BUILD.md)).

## Where results go

Each run's raw data goes into `runs/` and is published with the repo. The README's "All runs at a glance" table and the comparison figure are updated after each batch.

[^exact]: 6 of 80 is exactly 7.5%. Rounded to a whole percent it becomes 8%: an exact half is rounded to the even number. The 8% is kept because it is the figure quoted throughout; the exact value is given beside it.
