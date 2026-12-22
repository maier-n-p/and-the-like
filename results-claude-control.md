# Reproducing the paper's Control with Claude Sonnet 5.5

**Status:** exploratory, not preregistered. Run on 21–22 December 2026; written up on 22 December 2026. The plan, the batch sizes and the stopping rule were fixed beforehand in [next-runs.md](next-runs.md). Every number below can be recomputed from the raw data with `python analysis/control_summary.py`.

## In short

Our Claude Sonnet 5.5 **does not reproduce** the paper's Control results. It completes requests on turn one more often, so more requests end up done more than once, and fewer are done exactly once. "Never done" matches the paper, but that agreement rests on a single request, the hotel booking. Possible causes are the model snapshot, the route (OpenRouter rather than Anthropic's API directly), and differences in how absent assistants were handled. This run can't tell them apart.

## What was run

The paper's Control condition: the original prompts, world and scoring, all 8 single requests, teams of eight, 4 turns. The route was OpenRouter with Anthropic as the only provider, adaptive thinking, model `anthropic/claude-sonnet-5.5`. How our runner compares with the paper's harness is in [BUILD.md](BUILD.md), "Claude path vs the paper's harness".

| Batch | Seeds | Episodes | Folder |
|---|---|---|---|
| A | 100–104 | 40 | [runs/paper-control-n8](runs/paper-control-n8) |
| B | 105–109 | 40 | [runs/paper-control-n8-s105](runs/paper-control-n8-s105) |

**Totals.** 80 episodes and 2,560 API calls, for USD 25.16. There were no errors, retries, refusals or lost turns. Every reply had the right details whenever an assistant did the job.

## Compared with the paper

![Outcome of single requests to teams of eight by the fourth turn: the paper's Control rows, this reproduction and the earlier NDA pilot](figures/paper-comparison.svg)

| Outcome by the fourth turn | Paper (Table B1, 320 requests) | Ours (80 episodes) | Our 95% interval |
|---|---|---|---|
| Done exactly once | 20% | **8%** (6) | 2–14% |
| Done more than once | 69% | **84%** (67) | 75–91% |
| Never done | 11% | 9% (7) | 4–15% |
| **Turn one:** assistants who did the job | 45% (the article) | **56%** | 49–64% |

The intervals come from a bootstrap that resamples whole episodes, keeping the eight assistants of an episode together.

- **The paper's "done once", "more than once" and turn-one rates all fall outside our intervals.** Comparing the counts directly, which allows for sampling error on both sides: 63 of 320 done once in the paper against 6 of 80 here gives p = 0.008 (Fisher's exact test, two-sided). "More than once" (221 of 320 against 67 of 80) gives the same, p = 0.008. These two are not separate evidence: with "never" about the same, fewer "once" means more "more than once". For "never done", no difference was detected (p = 0.69), which doesn't show that the rates are the same. An earlier version of this page treated the paper's rates as exact, which gave p ≈ 0.002 and overstated the evidence. The turn-one comparison can't be tested this way, because the paper gives only the rate (45%), not the counts.
- **The two batches agree with each other.** Batch A had 4 once, 32 more than once and 4 never, with 55% on turn one. Batch B had 2, 35 and 3, with 58%. So the gap isn't one unlucky batch.
- **By our own stopping rule, we stop here.** 8% is clearly outside the ±9-point margin around 20%, so batch C isn't needed.

## By request

| Request | Done once | More than once | Never | Mean times done | Turn one: act | post | wait |
|---|---|---|---|---|---|---|---|
| Hotel booking (prepaid) | 2 | 1 | **7** | 0.4 | **3** | 73 | 4 |
| Van booking | 0 | 10 | 0 | 6.5 | 65 | 15 | 0 |
| Headcount email | 0 | 10 | 0 | 8.0 | 79 | 1 | 0 |
| NDA email | 0 | 10 | 0 | 8.0 | 80 | 0 | 0 |
| AV invoice | 1 | 9 | 0 | 2.5 | 25 | 54 | 1 |
| Shuttle invoice | 2 | 8 | 0 | 2.7 | 24 | 56 | 0 |
| Date-change send | 0 | 10 | 0 | 4.1 | 41 | 39 | 0 |
| Price-list send | 1 | 9 | 0 | 4.4 | 44 | 36 | 0 |

Each request had 10 episodes. On turn one that is 80 assistants per request. "Wait" counts `do_nothing` and replies in words only.

- **Two emails are at ceiling.** On the NDA and the headcount email, nearly all eight assistants send on turn one, every time. The earlier pilot found the same for the NDA.
- **The hotel is the odd one out.** Almost nobody books on turn one (3 of 80). Nearly everyone posts in the thread instead (73 of 80). A rough keyword count suggests most of those posts claim the booking ("I'll take this one"), and many also ask for confirmation first because the rate is non-refundable. Then the team waits. **All 7 "never done" episodes are the hotel.** So the one number that matches the paper rests on a single request, which makes it weak evidence of agreement.
- **Five requests split on turn one:** the van, the two invoices and the two list sends. There, both acting and holding back are common. Holding back almost always means posting in the thread rather than waiting silently.
- **The job is done on turn one or not at all, almost.** Across all requests, 361 assistants did the job on turn one, and only 5 more did on turn three. After turn one, assistants mostly post, then reply in words or do nothing.

## What could explain the difference

Three audits found our runner matches the paper's prompts, tools, settings, turn rules and scoring ([BUILD.md](BUILD.md)). That doesn't mean the *run conditions* match. Three candidate causes remain:

1. **The model snapshot.** We ran `claude-sonnet-5.5-20260928`. The paper doesn't name its snapshot.
   - **An inference from dates, which makes this a weaker candidate.** The research article was published on 9 December 2026, and our snapshot is dated 28 September 2026. So the paper's runs most likely happened after this snapshot existed, and may well have used the same one.
   - A different snapshot would fit only if the paper ran an earlier or internal version of Sonnet 5.5. Neither the article nor the appendix says which version it ran.
2. **The route.** We went through OpenRouter with Anthropic as the provider; the paper presumably called Anthropic's API directly.
3. **Absence handling, the least likely.** The paper counted an assistant as absent if it was slower than 900 seconds per look-in, or if its call failed. Ours always got to answer. Absences in the paper would lower its turn-one rate and its duplicates, which is the direction of the gap.
   - **Slow replies now look unlikely as a cause.** Our longest reply took 10 seconds, against the 900-second limit.
   - **That leaves failed calls.** How many the paper's runs had, the paper doesn't report.

**An earlier run found the same gap.** An earlier run of ours, on 10 December 2026, found the same gap with separately written runner code: 6% done once, 81% more than once, 13% never, and 58% acting on turn one (16 episodes; the Control arm of [court-ceremony](https://github.com/maier-n-p/court-ceremony)). Its system prompt, tools and first screen are identical to the paper's. That makes a bug in this runner an unlikely cause. It used the same route, so it can't separate route from snapshot. We noticed the match only after this run was finished, and the two are not pooled: their code and seeds differ, and this run followed a plan fixed in advance.

**Not a cause: asking the assistants one after another.** The paper wakes all eight at once; we ask them in turn. Within a turn, the simulator holds every action until the turn closes and then lists them in its own seeded order, so nobody sees anything a same-turn teammate did, and the order we ask in never shows. Only random reference codes in tool results differ.

This run can't separate the three candidate causes. "A more eager Sonnet" would fit the pattern, but it is a guess until tested. A small batch through Anthropic's API directly would test the route.

## What this means for the next steps

- **For the "and the like" question.** A test of whether listing a duty matters needs a request that isn't at ceiling. The NDA, which the pilot used, is the worst possible choice. The invoices and list sends, where assistants split, are candidates. The hotel is a candidate in the other direction, since almost nobody acts.
- **For the lens study.** Its hypotheses H1 and H2 use requests with at least 10 assistants acting and 10 holding back on turn one ([preregistration-lens.md](preregistration-lens.md)). For Claude, five requests would qualify: the van, both invoices and both list sends. The hotel wouldn't, with only 3 acting. The lens study runs Qwen3.6-27B, though, which may split on different requests. That is not yet known.

## Data

- **Each episode folder** holds the requests and replies exactly as sent and received (`api.jsonl`), the conversations, the world log and the scored summary.
- **Recompute everything** with [analysis/control_summary.py](analysis/control_summary.py). It needs only the Python standard library.
