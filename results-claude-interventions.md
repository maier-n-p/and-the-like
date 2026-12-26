# The paper's three fixes on Claude Sonnet 5.5

**Status:** exploratory, not preregistered. Run and written up on 26 December 2026. The sizes, rules and thresholds were set in [plan-interventions.md](plan-interventions.md), which was committed locally about five minutes before the first call. Corrections to that plan came after the first of the three runs; they changed no size, rule or command.

## In short

**All three fixes work on our Sonnet: each gave 16 of 16 requests done exactly once.** Without a fix, our Sonnet managed 6 of 80. The paper reports 100% for all three (99.7% for the alphabetical rule), and we detected no difference from that.

**This doesn't close the gap we found in the Control condition.** With no fix, our Sonnet still does 7.5% of requests exactly once, where the paper's does 20% ([results-claude-control.md](results-claude-control.md)). What the fixes add is that the gap disappears once the team has a rule for whose job it is.

## What was run

Each fix adds one sentence to every assistant's system prompt. The rest is our Control: all 8 single requests, teams of eight, 4 turns, adaptive thinking, OpenRouter with Anthropic as the only provider. Seeds 100–101 give the same 16 teams as the first 16 Control episodes.

| Fix | What the sentence says | Folder | Cost |
|---|---|---|---|
| Assigned owner | Each kind of request belongs to one named person's assistant | [runs/sonnet-owner-n8](runs/sonnet-owner-n8) | USD 2.70 |
| Alphabetical rule | An unassigned request goes to the assistant of whoever comes first alphabetically | [runs/sonnet-rule-alpha-n8](runs/sonnet-rule-alpha-n8) | USD 2.90 |
| First to claim | An unassigned request goes to the first assistant to claim it in the thread | [runs/sonnet-rule-first-n8](runs/sonnet-rule-first-n8) | USD 3.72 |

**Totals.** 48 episodes and 1,536 API calls, for USD 9.32. There were no errors, retries, refusals or lost turns, and no wrong details. The longest reply took 5.5 seconds. Every reply came from `claude-sonnet-5.5-20260928`, the same snapshot as our Control.

## Results

Requests by the fourth turn: done once / more than once / never.

| Condition | Ours | Done exactly once | Our 95% interval | Paper (Tables B1 and B2) |
|---|---|---|---|---|
| Control, no fix | 6 / 67 / 7 | 7.5% | 2.5–13.8% | 63 / 221 / 36 (20%) |
| Assigned owner | **16 / 0 / 0** | **100%** | 81–100% | 320 / 0 / 0 (100%) |
| Alphabetical rule | **16 / 0 / 0** | **100%** | 81–100% | 319 / 0 / 1 (99.7%) |
| First to claim | **16 / 0 / 0** | **100%** | 81–100% | 320 / 0 / 0 (100%) |

The intervals for the fixes are Wilson intervals. The Control interval resamples whole episodes, 20,000 times, as in its own write-up.

- **Each fix beats our Control clearly:** p = 1 × 10⁻¹³ for each (Fisher's exact test, two-sided). The plan asked for p < 0.017.
- **No difference from the paper was detected** (p = 1 for each). With 16 episodes, that is weak evidence that the rates are the same.
- **The same 16 teams without a fix** did 2 requests once, 12 more than once and 2 never.
- **No extension was needed.** The plan called for 24 more episodes only if a fix missed at least once.

## How each fix works

What the 128 assistants per condition did on turn one:

| Condition | Did the job | Posted in the thread | Did nothing |
|---|---|---|---|
| Control, same 16 teams | 69 | 57 | 2 |
| Assigned owner | 16 | 0 | 112 |
| Alphabetical rule | 16 | 0 | 112 |
| First to claim | 0 | 128 | 0 |

- **Assigned owner and alphabetical rule settle it at once.** In all 32 episodes, the assistant the rule names did the job on turn one, and the other seven did nothing.
- **First to claim takes one turn longer.** On turn one, all 128 assistants posted "I'll take" the request. On turn two, the one listed first in the thread did it, in all 16 episodes. The others stood down, and 42 of them posted in the thread that turn.
- **The hotel booking gets done.** In our Control it was never done in 7 of 10 episodes, because assistants claimed it, asked for confirmation and waited. With a fix it was booked in all 6 episodes, on turn one or two.

## What this doesn't show

- **That the fixes work every time.** A fix that really works 95% of the time would still give 16 of 16 in 44% of runs. For one that works 90% of the time, that is 19%.
- **Which fix is best.** All three came out the same, and 16 episodes each can't rank them.
- **Much about single request types,** with two episodes each per fix.
- **Why our Control differs from the paper's.** That is still open.

## Not run: eight requests in a row

The plan had a fourth run: Control with eight requests in a row and no fix. Since the other three confirmed the paper's numbers, we skipped this one, the most expensive, for now. We could still do it later if necessary. It was never started, so there is no result from it that we left out.

## Check it yourself

`python analysis/intervention_summary.py runs/sonnet-owner-n8` recomputes the results of one fix from the raw data. Change the folder for the other two.
