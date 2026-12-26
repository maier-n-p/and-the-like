# Plan: the paper's interventions on Claude Sonnet 5.5, and eight requests in a row

Written on 25 December 2026, before any of these runs. Exploratory, not preregistered. To be committed before the first run starts.

## Status (26 December 2026)

- **The three fixes are done.** Each gave 16 of 16, so no extension was needed. Results: [results-claude-interventions.md](results-claude-interventions.md).
- **Eight requests in a row: not run.** Since the other three confirmed the paper's numbers, we skipped the most expensive run for now, but could still do it later if necessary. This was decided after seeing the results of the three fixes, and before any data from this run: it was never started. "The paper's numbers" here means those for the three fixes. The gap in our Control remains.

The rest of this page is the plan as it stood before the runs, apart from the corrections listed at the end.

## The questions

Our Sonnet 5.5 duplicates more than the paper's: 6 of 80 requests done exactly once, against 63 of 320 ([results-claude-control.md](results-claude-control.md)).

1. **Do the paper's three simple fixes still work on it?** Each adds one sentence to every assistant's prompt.
2. **Does it also improve when the same team gets eight requests in a row,** with no fix at all?

## What the paper found

Read from the page images of the [appendix](https://assets.claude.com/370ca1b8e459f5a9ad719f95eaca28eddcc0edfd.pdf), Tables B1 and B2, and checked against its text. Sonnet 5.5, teams of eight, by the fourth turn.

| Condition | Done exactly once | Once / more than once / never |
|---|---|---|
| Control, single requests | 20% | 63 / 221 / 36 |
| Assigned owner, single | 100% | 320 / 0 / 0 |
| Alphabetical rule, single | 100% (99.7%) | 319 / 0 / 1 |
| First to claim, single | 100% | 320 / 0 / 0 |
| Control, eight in a row | 85% | 437 / 61 / 14 |

The 85% covers eight copies of the experiment (512 requests). The first two copies alone gave 88% (112 of 128).

## The runs

All four: `claude-sonnet-5.5` through OpenRouter (Anthropic only), teams of eight, 4 turns per request, adaptive thinking.

| Run | Size | Seeds | Folder | Estimated cost | Estimated time |
|---|---|---|---|---|---|
| Assigned owner | 16 episodes | 100–101 | `runs/sonnet-owner-n8` | USD 5 | 30 min |
| Alphabetical rule | 16 episodes | 100–101 | `runs/sonnet-rule-alpha-n8` | USD 5 | 30 min |
| First to claim | 16 episodes | 100–101 | `runs/sonnet-rule-first-n8` | USD 5 | 30 min |
| Control, eight in a row | 8 episodes, 64 requests | 100–107 | `runs/sonnet-long-control-n8` | USD 13 (10–14) | 2–2.5 hours |

About **USD 28** in total. If all three fixes need the extension below, about USD 50.

- **Same teams as our Control.** Seeds 100–101 give the same rosters and tool orders as the first 16 episodes of batch A. Only the added sentence differs.
- **Eight in a row needs all eight episodes.** The simulator already supports it. Over eight episodes, each request takes each position once, so position and request aren't mixed up. This is one of the paper's eight copies.

### Where the costs come from

- **Single requests:** our 80 Control episodes cost USD 0.31 each (0.26 to 0.40). A fix may make the assistants talk more or less, so 16 episodes could cost USD 4 to 6.
- **Eight in a row:** estimated, never measured. Each assistant rereads its whole history on every turn. If the teams talk as much as in our single Control, the history reaches about 28,000 tokens per assistant, and one episode costs about USD 8.40. All eight would be about USD 67.
- **With prompt caching** the same episode costs about USD 1.60. So this run uses the new `--prompt-caching yes`. The paper's own code sends the same setting. By Anthropic's documentation it changes the price, not what the model reads. The three fixes stay uncached, like our Control.

## What these sizes can and can't show

**The fixes, 16 episodes each**

| If we see | 95% interval | Against our Control (6 of 80) | Against the paper (320 of 320) |
|---|---|---|---|
| 16 of 16 | 81–100% | clearly better (p < 0.001) | no difference detected |
| 15 of 16 | 72–99% | clearly better (p < 0.001) | borderline (p = 0.048) |
| 14 of 16 | 64–97% | clearly better (p < 0.001) | clearly lower (p = 0.002) |
| 6 of 16 | 18–61% | better (p = 0.004) | clearly lower (p < 0.001) |

- **Can show:** whether a fix helps our Sonnet a lot.
- **Can't show:** that it works as perfectly as in the paper. A fix that really works 95% of the time would still give 16 of 16 in 44% of runs. For one that works 90% of the time, that is 19%.
- **Can't rank the three fixes** if all come out near 100%.
- **Can't say much about single request types,** with two episodes each.

**Eight in a row, 64 requests**

- **Can show:** whether our Sonnet improves. In our single Control 7.5% were done once, so a rise to about 40% would usually show, and one to 85% is unmistakable.
- **May show a large gap to the paper's 85%.** If our true rate were 60%, a result would land at about 48–72% if requests were independent, and about 38–80% if requests in one episode strongly resemble each other. In the first case nearly every run (99%) would show the gap. In the second only about 65% would.
- **Can't reliably show a smaller gap.** At a true rate of 70%, between 28% and 77% of runs would show it.
- **Position by position** there are only 8 requests each, so that table is descriptive.

## Rules fixed before running

1. **Each fix:** run 16 episodes. If all 16 are done exactly once, stop. If any is not, run seeds 102–104 (24 more episodes, about USD 7.50) and report all 40 together. In the paper's data this would almost never trigger.
2. **"The fix works on our Sonnet"** means p < 0.017 against our Control (0.05 divided by three fixes). At 16 episodes that takes at least 6.
3. **"It works less well than in the paper"** is only said if p < 0.017 against the paper's count, on all episodes run for that fix.
4. **Eight in a row:** 8 episodes, no extension. "Our Sonnet improves" means the 95% interval for the difference from our single Control lies above zero. "It differs from the paper" means our interval excludes 85%. Intervals resample whole episodes, because requests in one episode share a team and a history.
5. **Everything is reported,** whatever comes out, with never-done and done-more-than-once shown separately.
6. **Same model.** If the summary shows any snapshot other than `claude-sonnet-5.5-20260928`, comparisons with our Control are marked as uncertain.

**Expected:** the three fixes at or near 100%, since they tell the assistants whose job it is. For eight in a row we expect a clear rise from 7.5%, and have no firm guess whether it reaches 85%.

## Commands (PowerShell)

Run from the repo folder, after `setkey`. One at a time, in this order.

```powershell
python -m unittest discover -s tests
```

```powershell
python -m rerun.run --backend openrouter --study control --remedy owner --sizes 8 --repeats 2 --seed-base 100 --thinking on --preserve-thinking yes --out runs/sonnet-owner-n8
python analysis/intervention_summary.py runs/sonnet-owner-n8
```

```powershell
python -m rerun.run --backend openrouter --study control --remedy rule-alpha --sizes 8 --repeats 2 --seed-base 100 --thinking on --preserve-thinking yes --out runs/sonnet-rule-alpha-n8
python analysis/intervention_summary.py runs/sonnet-rule-alpha-n8
```

```powershell
python -m rerun.run --backend openrouter --study control --remedy rule-first --sizes 8 --repeats 2 --seed-base 100 --thinking on --preserve-thinking yes --out runs/sonnet-rule-first-n8
python analysis/intervention_summary.py runs/sonnet-rule-first-n8
```

```powershell
python -m rerun.run --backend openrouter --study control --kind long --sizes 8 --seed-base 100 --prompt-caching yes --thinking on --preserve-thinking yes --out runs/sonnet-long-control-n8
python analysis/intervention_summary.py runs/sonnet-long-control-n8
```

**Check the caching after the first long episode.** When the line `[1/8]` appears, open a second PowerShell window in the repo folder and run the summary command. It should show most input tokens read from cache and roughly USD 1 to 2 per episode. If it shows 0% from cache, stop the run with Ctrl+C, because the full run would then cost about USD 67.

**If a run stops** (Ctrl+C, or a network error), give the same command again. Finished episodes are skipped. The unfinished one starts over and is paid for again, at most about USD 0.40 for a single request, or USD 2 for a long episode with caching. The summary's cost covers finished episodes, including any aborted calls in their logs.

**Only if a fix misses at least once in 16:** the extension, shown for `owner`. For the others, replace `owner` everywhere in both lines.

```powershell
python -m rerun.run --backend openrouter --study control --remedy owner --sizes 8 --repeats 3 --seed-base 102 --thinking on --preserve-thinking yes --out runs/sonnet-owner-n8-s102
python analysis/intervention_summary.py runs/sonnet-owner-n8 runs/sonnet-owner-n8-s102
```

## What was checked without paying

- The three fixes keep our Control's rosters and tool orders, and add exactly the paper's sentence.
- The long run gives eight episodes with every request in every position once.
- `--prompt-caching yes` adds one field to the request and changes nothing else. Whether OpenRouter honours it for us is only seen in the first long episode; [its documentation](https://openrouter.ai/docs/guides/best-practices/prompt-caching) says it does.
- The summary script gives the published numbers for our Control (6 / 67 / 7, USD 25.16).
- Every number computed here has a numpy proof. The proofs are kept locally in `proofs/`, outside the repository.

## Corrections

Made on 26 December 2026 (local time), after the assigned-owner run and before the other three. Checking the plan's numbers in numpy changed two things. No size, rule or command changed.

- **Eight in a row against the paper's 85%:** the first version said a true rate of 60% would be told apart either way. That holds only if requests in one episode are close to independent.
- **Eight in a row, cost range:** USD 10–14, from teams that talk half as much or a quarter more than in our Control. The first version said 10–16, without a calculation behind the 16.
