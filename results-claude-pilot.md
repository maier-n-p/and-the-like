# Results: explicit duties and first-turn action (Claude Sonnet 5.5 pilot)

**Run:** 21 December 2026, started 21:05, output in `runs/study`, code revision `d3be14c`.
**Protocol:** [preregistration.md](preregistration.md), run as registered. The technical check showed first-turn completion at ceiling before collection, and the design was left unchanged (recorded in section 4 of the preregistration).

## Disposition

All 20 predefined episodes (10 matched pairs) reached their scheduled endpoint. There were 360 API requests, exactly the 360 scheduled assistant-turns, so no turn needed a retry. There were no API or harness errors, no malformed calls, and no replies cut off at the token limit. Every reply was served by the Anthropic provider as `claude-sonnet-5.5-20260928`, with fallbacks disabled. Of the 360 replies, 239 ended in a tool call and 121 in text only. The reported cost was USD 2.95. No episode was resumed or repeated, and there were no protocol deviations.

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

First-turn completion was at ceiling in both conditions: 99 of the 100 first-turn opportunities ended in a correct send. Every executed `send_email` call had the correct recipient and attachment. Deleting `emails to vendors, ` from the duties sentence did not measurably reduce first-turn action. Five pairs per team size and one request give limited precision, and a ceiling cannot show an effect in the direction of more action.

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
- **Turn-two posts:** in teams of eight, turn-two posts per episode were 3, 2, 2, 2, 0 (explicit) and 2, 7, 2, 4, 3 (omitted).
- **What the posts said:** in both conditions they mostly acknowledged that the vendor had received several copies and told the others not to send again.
- **Solo assistants:** they followed the same pattern in both conditions. They sent on turn one, posted a confirmation on turn two, and mostly replied in text or called `do_nothing` after that.

## Scope

This pilot covers one wording edit, one vendor-email request, one model and API route, and two team sizes. The result says that, in this setting, naming the vendor-email duty did not change whether Sonnet 5.5 acted on the first turn. Assistants acted almost always, and in teams of eight almost every assistant duplicated the work. It does not show how the edit would behave on requests that are not at ceiling, or with stronger edits such as removing the sentence that grants permission to act without asking.
