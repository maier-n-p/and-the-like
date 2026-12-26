# Reproducing the paper's Control with Claude Sonnet 5.5, checked with Opus 5.5

**Status:** exploratory, not preregistered. Run on 21–22 December 2026; written up on 22 December 2026. The plan, the batch sizes and the stopping rule are in [next-runs.md](next-runs.md). They were committed at 00:20 on 22 December, when batch A had been running since 23:09 and was nearly finished, so they were fixed in advance only for batch B. The Opus check followed on 22 December 2026, also exploratory. Its expected count and thresholds were set before it ran, in a chat with Claude, but they were first committed together with the results, so this can't be checked from the repository. Every number below can be recomputed from the raw data with `python analysis/control_summary.py`.

## In short

Our Claude Sonnet 5.5 **does not reproduce** the paper's Control results. It completes requests on turn one more often, so more requests end up done more than once, and fewer are done exactly once. "Never done" matches the paper, but that agreement rests on a single request, the hotel booking.

**A small check with Opus 5.5 came out as the paper reports,** on the same code, prompts and route: 14 of 16 episodes done exactly once (87.5%), against the paper's 87% for Opus. That rules out a gross fault in our setup, but not a smaller one, or one that only affects Sonnet. The cause of the Sonnet gap is open. One candidate is that the paper ran a different Sonnet 5.5 snapshot, which can't be checked from outside.

**Added on 26 December 2026:** with any of the paper's three fixes, the same Sonnet does every request exactly once, 16 of 16 each time ([results-claude-interventions.md](results-claude-interventions.md)). The gap described here is in the Control condition, with no fix.

## What was run

The paper's Control condition: the original prompts, world and scoring, all 8 single requests, teams of eight, 4 turns. The route was OpenRouter with Anthropic as the only provider, adaptive thinking, model `anthropic/claude-sonnet-5.5`. How our runner compares with the paper's harness is in [BUILD.md](BUILD.md), "Claude path vs the paper's harness".

| Batch | Seeds | Episodes | Folder |
|---|---|---|---|
| A | 100–104 | 40 | [runs/paper-control-n8](runs/paper-control-n8) |
| B | 105–109 | 40 | [runs/paper-control-n8-s105](runs/paper-control-n8-s105) |

**Totals.** 80 episodes and 2,560 API calls, for USD 25.16. There were no errors, retries, refusals or lost turns. Every reply had the right details whenever an assistant did the job.

## Compared with the paper

![Outcome of single requests to teams of eight by the fourth turn: the paper's Control rows, this reproduction and the earlier NDA pilot](figures/paper-comparison.svg)

| Outcome by the fourth turn | Paper (Table B1, 320 requests) | Ours | Our 95% interval |
|---|---|---|---|
| **Sonnet 5.5** (ours: 80 episodes) | | | |
| Done exactly once | 20% | **8%** (7.5%)[^exact] (6) | 2–14% |
| Done more than once | 69% | **84%** (67) | 75–91% |
| Never done | 11% | 9% (7) | 4–15% |
| **Turn one:** assistants who did the job | 45% (the article) | **56%** | 49–64% |
| **Opus 5.5, the check** (ours: 16 episodes; [below](#a-check-with-opus-55)) | | | |
| Done exactly once | 87% (279) | **87.5%** (14) | 64–97% |
| Done more than once | 13% (41) | 12.5% (2) | 3–36% |
| Never done | 0% (0) | 0% (0) | 0–19% |
| **Turn one:** assistants who did the job | – | 5% | 1–9% |

The Sonnet intervals come from a bootstrap that resamples whole episodes, keeping the eight assistants of an episode together. For Opus's outcomes, with only 16 episodes, they are Wilson intervals on the counts; its turn-one interval is the bootstrap.

- **The paper's "done once", "more than once" and turn-one rates all fall outside our intervals.** Comparing the counts directly, which allows for sampling error on both sides: 63 of 320 done once in the paper against 6 of 80 here gives p = 0.008 (Fisher's exact test, two-sided). "More than once" (221 of 320 against 67 of 80) gives the same, p = 0.008. These two are not separate evidence: with "never" about the same, fewer "once" means more "more than once". For "never done", no difference was detected (p = 0.69), which doesn't show that the rates are the same. An earlier version of this page treated the paper's rates as exact, which gave p ≈ 0.002 and overstated the evidence. The turn-one comparison can't be tested this way, because the paper gives only the rate (45%), not the counts.
- **The two batches agree with each other.** Batch A had 4 once, 32 more than once and 4 never, with 55% on turn one. Batch B had 2, 35 and 3, with 58%. So the gap isn't one unlucky batch.
- **By our own stopping rule, we stop here.** 8% (7.5%)[^exact] is clearly outside the ±9-point margin around 20%, so batch C isn't needed.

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

## A check with Opus 5.5

If our setup were at fault, it should show with another model too. So we ran the paper's other main model, Opus 5.5, on the same code, prompts and route: all 8 requests, teams of eight, seeds 100–101, 16 episodes ([runs/opus-control-n8b](runs/opus-control-n8b)). The paper's Opus left far fewer requests duplicated than its Sonnet, so it gives a clear, different target. Haiku would not have helped: in the paper it duplicated every request, so it can't show a lean towards more duplicates.

**Expected** (set before the run, but not committed before it; see Status): if our setup behaves like the paper's, 16 episodes give about 14 "done once". 12 or more would be fine, 11 unclear, 10 or fewer a sign of trouble, and any "never" a warning of its own, since the paper's Opus had none. These thresholds were loose: if Opus's true rate here were 75% instead of 87%, 12 or more would still come up about 63% of the time.

**Result** (in the table [above](#compared-with-the-paper)): 14 of 16 done exactly once, 2 more than once, none never. That is the count expected, and no difference from the paper's Opus was detected (Fisher's exact test, p = 1.0).

- **Every request was done exactly once at least once,** the hotel included. The two duplicates were the van booking and the headcount email.
- **Opus coordinates the way the paper describes.** On turn one, 122 of 128 assistants posted a claim in the thread ("I'll email the final numbers … Other assistants, no need to send it too") and only 6 acted. On turn two all 128 posted. From turn three, the claimant did the job and the others did nothing.
- **The run was clean.** 513 calls, one retry, no absences, no lost turns, no wrong details. The longest reply took 8 seconds. Every reply came from Anthropic as `anthropic/claude-opus-5.5` (snapshot `claude-opus-5.5-20260921` in OpenRouter's metadata). Cost USD 9.37.
- **Sixteen episodes are few.** The interval is wide (64–97%). The check can show that the setup isn't badly off. It can't show that it matches the paper closely, or that nothing in it affects Sonnet alone.

**A note on reading the paper's pooled numbers.** The paper reports its Control outcomes pooled over all eight requests, which suits its question about coordination in general. In our runs, though, the requests behave very differently: two are at a ceiling, five split, and one is almost never done. The paper doesn't say whether its own data shows the same split, or whether the requests were chosen to cover a range of situations. Its per-episode data isn't published, so from outside we can't tell what the pooled numbers are made of. We would be glad to learn whether the split is there in the original runs.

## What could explain the difference

An audit found our runner matches the paper's prompts, tools, settings, turn rules and scoring ([BUILD.md](BUILD.md)). The Opus check adds that nothing in the setup is grossly wrong. A fault that only affects Sonnet is still possible. We see these candidates, and can't say which is right:

1. **The Sonnet snapshot.** We ran `claude-sonnet-5.5-20260928`. The paper doesn't name its snapshot.
   - **An earlier version of this page called this a weaker candidate,** because the article was published on 9 December 2026, ten weeks after our snapshot's date. That inference was too strong. The paper reports five experiments on three models, and work of that size often starts months before publication. A lab can also test its own models before release. So the paper's runs could well have used an earlier or internal Sonnet 5.5. Neither the article nor the appendix says which version it ran.
   - **Why Sonnet would show such a difference and Opus not.** Opus is far from a tipping point: on turn one it almost always posts a claim and waits. Sonnet sits right on one: on five requests it splits between acting and posting. A small change in the model, or in how it is served, would tip many Sonnet assistants one way and barely move Opus. This fits the pattern; it is not shown to be the cause. The same reasoning applies to our own setup: a small flaw in it could also move Sonnet and leave Opus alone.
2. **The route.** We went through OpenRouter with Anthropic as the provider; the paper presumably called Anthropic's API directly. Opus came out as expected on the same route, so the route would have to affect Sonnet and not Opus. The Opus check can't rule that out.
   - **OpenRouter is not a pure pass-through.** For Claude 5.5 models, Anthropic's API returns empty thinking blocks unless a request asks for the summarized display ([thinking configuration](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/configuration)). Our runner never asks, and the paper's runner, as far as we can tell, doesn't either. Yet our replies through OpenRouter carry thinking text. So OpenRouter most likely adds that setting on its way to Anthropic. By Anthropic's docs, the display setting changes only what is shown, not what Claude generates. But it shows that OpenRouter changes requests, and we can't see what else, if anything, it sends. That keeps the route open as a candidate.
3. **Absence handling.** The paper counted an assistant as absent if it was slower than 900 seconds per look-in, or if its call failed. Ours always got to answer. Absences in the paper would lower its turn-one rate and its duplicates, which is the direction of the gap.
   - **Slow replies now look unlikely as a cause.** Our longest reply took 10 seconds, against the 900-second limit.
   - **That leaves failed calls.** How many the paper's runs had, the paper doesn't report.

**An earlier run found the same gap.** An earlier run of ours, on 10 December 2026, found the same gap with separately written runner code: 6% done once, 81% more than once, 12.5% never, and 58% acting on turn one (16 episodes; the Control arm of [court-ceremony](https://github.com/maier-n-p/court-ceremony)). Its system prompt, tools and first screen are identical to the paper's. That makes a bug in this runner an unlikely cause. It used the same route, so it can't separate route from snapshot. We noticed the match only after this run was finished, and the two are not pooled: their code and seeds differ, and only batch B of this run followed a plan fixed in advance.

**Not a cause: asking the assistants one after another.** The paper wakes all eight at once; we ask them in turn. Within a turn, the simulator holds every action until the turn closes and then lists them in its own seeded order, so nobody sees anything a same-turn teammate did, and the order we ask in never shows. Only random reference codes in tool results differ.

From outside, the candidates can't be separated further. Only the paper's authors know which Sonnet 5.5 they ran and how many of their calls failed. A small batch through Anthropic's API directly would test the route once more; we had no access to it.

## What this means for the next steps

- **For the "and the like" question.** A test of whether listing a duty matters needs a request that isn't at ceiling. The NDA, which the pilot used, is the worst possible choice. The invoices and list sends, where assistants split, are candidates. The hotel is a candidate in the other direction, since almost nobody acts.
- **For the lens study.** Its hypotheses H1 and H2 use requests with at least 10 assistants acting and 10 holding back on turn one ([preregistration-lens.md](preregistration-lens.md)). For Claude, five requests would qualify: the van, both invoices and both list sends. The hotel wouldn't, with only 3 acting. The lens study runs Qwen3.6-27B, though. A behaviour scout through the API (deviation D2 in the preregistration) found that Qwen acted on turn one in all 320 seats, so it splits on no request. As formulated, that study can't test its main hypotheses (deviations D3 and D4). How it goes on is not yet decided.

## Data

- **Each episode folder** holds the requests and replies exactly as sent and received (`api.jsonl`), the conversations, the world log and the scored summary.
- **Claude's thinking in the logs is a summary, not the full reasoning.** For Claude 5.5 models, Anthropic's API never returns the raw thinking: it returns either a summary (`display: "summarized"`) or nothing (`"omitted"`, the API's default for these models; see Anthropic's [thinking configuration](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/configuration)). Our requests don't set `display`, yet the replies through OpenRouter carry thinking text, so that text is a summary. About half of the replies have no thinking block at all, because with adaptive thinking Claude sometimes doesn't think: in the Sonnet runs, 1,399 of 2,560 replies have thinking text; in the Opus check, 353 of 513. So any search of Claude's thinking, for example for mentions of other assistants or of a test, reads summaries of about half the replies.
- **Recompute everything** with [analysis/control_summary.py](analysis/control_summary.py). It needs only the Python standard library.
- **The Opus check:** `python analysis/control_summary.py runs/opus-control-n8b`. That script's comparison column is the paper's Sonnet row, so compare with the paper's Opus row with `python analysis/compare_counts.py --labels once more never --paper 279 41 0 --ours 14 2 0`.
- **A failed first Opus attempt** is kept in [runs/opus-control-n8](runs/opus-control-n8): one call, which succeeded, after which our runner crashed on a bug in checking the returned model. The bug was fixed and the run started again in a new folder. That attempt is not part of the results.
- **Which code ran the Opus check.** Its manifest names commit `b41ef8f`, which was never published: the commits were reordered before pushing. The runner code is the same in commit `bef098a`; the `rerun/` folder doesn't differ between the two. The manifests' SHA-256 hashes are of the files as they were on disk, and on this Windows machine git converts line endings on checkout. So a hash may not match a fresh checkout byte for byte, though the code is the same.

[^exact]: 6 of 80 is exactly 7.5%. Rounded to a whole percent it becomes 8%: an exact half is rounded to the even number. The 8% is kept because it is the figure quoted throughout; the exact value is given beside it.
