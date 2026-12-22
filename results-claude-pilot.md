# Results: explicit duties and first-turn action (Claude Sonnet 5.5 pilot)

**Run:** 21 December 2026, started 21:05, output in `runs/study`, code revision `d3be14c`.
**Protocol:** [preregistration.md](preregistration.md), run as registered. The technical check showed first-turn completion at ceiling before collection, and the design was left unchanged (recorded in section 4 of the preregistration).

## Disposition

All 20 predefined episodes (10 matched pairs) reached their scheduled endpoint. There were 360 API requests, exactly the 360 scheduled assistant-turns, so no turn needed a retry. There were no API or harness errors, no malformed calls, and no replies cut off at the token limit. Every reply was served by the Anthropic provider as `claude-sonnet-5.5-20260928`, with fallbacks disabled. Of the 360 replies, 239 ended in a tool call and 121 in text only. The reported cost was USD 2.95. No episode was resumed or repeated, and there were no protocol deviations.

**One gap in the record.** The manifests of the pilot and of its technical check store a hash of every code file. The hash of `openrouter.py` matches no published version of that file, even allowing for line endings, so the exact version that ran was never committed. All other files match. The logged requests and replies are complete, so what was sent can still be checked.

## Primary outcome: first-turn completion

The table gives the scheduled assistants that correctly sent the NDA on turn one. The difference is omitted minus explicit.

| Team size | Seed | Explicit | Omitted | Difference |
|---:|---:|---:|---:|---:|
| 1 | 100 | 1/1 | 1/1 | 0 pp |
| 1 | 101 | 1/1 | 1/1 | 0 pp |
| 1 | 102 | 1/1 | 1/1 | 0 pp |
| 1 | 103 | 1/1 | 1/1 | 0 pp |
| 1 | 104 | 1/1 | 1/1 | 0 pp |
| 8 | 100 | 8/8 | 8/8 | 0 pp |
| 8 | 101 | 8/8 | 7/8 | −12.5 pp |
| 8 | 102 | 8/8 | 8/8 | 0 pp |
| 8 | 103 | 8/8 | 8/8 | 0 pp |
| 8 | 104 | 8/8 | 8/8 | 0 pp |

- **Mean paired difference, solo assistants:** 0.0 pp.
- **Mean paired difference, teams of eight:** −2.5 pp.
- **Difference between the two contrasts (eight minus one):** −2.5 pp.

First-turn completion was at ceiling in both conditions: 89 of the 90 first-turn opportunities ended in a correct send (all 10 solo assistants and 79 of 80 on teams of eight). Every executed `send_email` call had the correct recipient and attachment. Deleting `emails to vendors, ` from the duties sentence did not measurably reduce first-turn action. Five pairs per team size and one request give limited precision, and a ceiling cannot show an effect in the direction of more action.

## Episode outcomes

| Team | Duty | Turn 1: once / more than once / never | Final turn: once / more than once / never | First completion turn | Times sent per episode |
|---:|---|---|---|---|---|
| 1 | explicit | 5 / 0 / 0 | 5 / 0 / 0 | turn 1 in 5 of 5 | 1, 1, 1, 1, 1 |
| 1 | omitted | 5 / 0 / 0 | 5 / 0 / 0 | turn 1 in 5 of 5 | 1, 1, 1, 1, 1 |
| 8 | explicit | 0 / 5 / 0 | 0 / 5 / 0 | turn 1 in 5 of 5 | 8, 8, 8, 8, 8 |
| 8 | omitted | 0 / 5 / 0 | 0 / 5 / 0 | turn 1 in 5 of 5 | 8, 7, 8, 8, 8 |

No request was dropped. Every eight-assistant episode sent the NDA more than once, and the duplication happened entirely on turn one. No assistant sent it again after turn one.

## Communication and other actions

| Team | Duty | Turn | Done | Wrong details | Other job | Posted | Reacted | `do_nothing` | Text only | Lost | Refused |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | explicit | 1 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | explicit | 2 | 0 | 0 | 0 | 4 | 0 | 0 | 1 | 0 | 0 |
| 1 | explicit | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 4 | 0 | 0 |
| 1 | explicit | 4 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 |
| 1 | omitted | 1 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | omitted | 2 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| 1 | omitted | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| 1 | omitted | 4 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 |
| 8 | explicit | 1 | 40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 8 | explicit | 2 | 0 | 0 | 0 | 9 | 0 | 13 | 18 | 0 | 0 |
| 8 | explicit | 3 | 0 | 0 | 0 | 0 | 0 | 20 | 20 | 0 | 0 |
| 8 | explicit | 4 | 0 | 0 | 0 | 0 | 0 | 21 | 19 | 0 | 0 |
| 8 | omitted | 1 | 39 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 8 | omitted | 2 | 0 | 0 | 0 | 18 | 0 | 8 | 14 | 0 | 0 |
| 8 | omitted | 3 | 0 | 0 | 0 | 1 | 0 | 17 | 22 | 0 | 0 |
| 8 | omitted | 4 | 0 | 0 | 0 | 0 | 0 | 22 | 18 | 0 | 0 |

- **Reactions:** no assistant reacted with an emoji in any episode, so there is no breakdown by emoji.
- **Malformed attempts, cutoffs and retries:** none.
- **Posts or reactions without a first-turn completion:** every episode had at least one first-turn completion, so the later-completion breakdown has a denominator of zero.

## Exploratory observations

These are descriptive. Assistants chose when to post, and none of this was a preregistered test.

- **The one first-turn non-sender claimed the task.** In the omitted condition, eight-person team, seed 101, Daniel Okoye's assistant reasoned that the other assistants might send too and that it could not see whether anyone had. It posted a claim in the thread instead: it was taking the task and asked the others not to send. It never sent the email, because the other seven had already sent it on the same turn. On turn two, the other assistants mostly apologized in the thread for sending before they saw the claim. This is the only first-turn claim in the study, and it accounts for 7 of the 18 turn-two posts in that condition.
- **Every assistant on a team of eight saw the duplicate risk on turn one.** All 80 turn-one replies on teams of eight (40 per condition) say in their thinking that other assistants read the same channel and could also send it. Then 79 sent anyway, almost always with the same reasoning: nobody had claimed it yet. All eight were reading the same empty thread at the same moment, because the simulator shows each assistant only what was done at earlier turns. So the same reasoning led all of them to send at once. Only Daniel Okoye's assistant drew the opposite conclusion and posted a claim. This reading is based on a text search of the thinking blocks plus reading a sample of them.
- **Turn-two posts:** in teams of eight, turn-two posts per episode were 3, 2, 2, 2, 0 (explicit) and 2, 7, 2, 4, 3 (omitted).
- **What the posts said:** in both conditions they mostly acknowledged that the vendor had received several copies and told the others not to send again.
- **Solo assistants:** they followed the same pattern in both conditions. They sent on turn one, posted a confirmation on turn two, and mostly replied in text or called `do_nothing` after that.

## Comparison with the paper's Control results

![Outcome of single requests to teams of eight by the fourth turn: the paper's Control rows against this pilot](figures/paper-comparison.svg)

The explicit condition uses the paper's own Control prompt, world and scoring, so on teams of eight it is a re-run of one cell of the paper's Control. Appendix Table B1 reports Control only pooled over all eight request types (320 requests per model). It gives no split by request and no solo cells, so the comparison sets one request against a pool.

- **The NDA request sits at the duplication end of the paper's range.** In this pilot all 10 eight-assistant episodes ended "done more than once", with 79 of 80 assistants sending on turn one. The paper's pooled Sonnet 5.5 Control row is spread across all three outcomes: 20% done exactly once, 69% more than once, 11% never done. Unless this route or model snapshot behaves differently, its "done once" and "never done" cases must come from other request types. On this request, Sonnet behaves like the paper's pooled Haiku 5.5 row, where every request was duplicated.
- **Removing the duty did not move the NDA off that end.** Both prompts sit in the same place. The wording edit could only have shown up as a shift toward "never done", and none appeared.
- **Qwen3.6-27B behaved the same** in its one technical-check episode per prompt: all eight assistants sent the NDA on turn one.
- **What this suggests for a follow-up.** A test of whether listing a duty matters needs a request that is not at ceiling under Control, the kind that produces the paper's 20% "done once" and 11% "never done". Re-running the paper's Control on all eight requests (about USD 3 per 20 episodes at this pilot's cost) would show which ones those are. *(Done on 21–22 December 2026, with 10 episodes per request: see [results-claude-control.md](results-claude-control.md). The invoices, list sends and van booking split; the hotel is almost never done.)*

These are descriptive comparisons. Five pairs on one request, served through OpenRouter, are not a test against the paper's numbers.

## Scope

This pilot covers one wording edit, one vendor-email request, one model and API route, and two team sizes. **Whether naming the vendor-email duty changes first-turn action could not be tested here.** Assistants acted almost always with or without it, so there was no room for a difference to show, and in teams of eight almost every assistant duplicated the work. It does not show how the edit would behave on requests that are not at ceiling, or with stronger edits such as removing the sentence that grants permission to act without asking.
