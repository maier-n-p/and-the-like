# Explicit duties and assistant coordination

**Looking for the Jacobian-lens study? It was preregistered and is now on hold. What happened is at the end of this page: [The lens study](#the-lens-study).**

Most of this README is about us wrestling with the paper's Control condition, which we couldn't reproduce on Sonnet 5.5. The [three interventions from the paper](#the-papers-interventions-on-our-sonnet) that we ran later, on 26 December 2026, all came out as the paper reports. We still don't rule out that the problem with the Control is on our side.

**Where things stand (26 December 2026)**

| Part | Status | In one line |
|---|---|---|
| Pilot on Claude Sonnet 5.5 (preregistered) | Done | Ceiling: nearly every assistant sent the NDA, with or without the duty in the prompt, so the question could not be tested. [Results](results-claude-pilot.md) |
| Three of the paper's interventions on Claude Sonnet 5.5 | Done | 16 of 16 requests done exactly once with each, as the paper reports. [Results](results-claude-interventions.md) |
| Re-run of the paper's Control on Claude | Done | With no fix, Sonnet 5.5 does not reproduce the paper's numbers: more duplicates, fewer requests done exactly once. Opus 5.5, a small check on the same setup, came out as the paper reports. Why Sonnet differs is open. [Results](results-claude-control.md) |
| Lens study on Qwen3.6-27B (preregistered) | On hold | Dead on arrival as preregistered: in a trial run, Qwen acted on turn one in all 320 seats, so there is no holding back to compare. We are thinking about what to do. [More](#the-lens-study) |

## How the project started

This project grew out of reading Anthropic's [research on multi-agent coordination](https://www.anthropic.com/research/multi-agent-governance) closely. We found it a very interesting piece of work, and its released code is what made everything here possible.

**Where the name comes from.** The paper's system prompt tells each assistant that it helps with "emails to vendors, invoices, bookings, sends to the partner mailing lists **and the like**." While the author was reading the paper in depth, down to the request texts in its code, she noticed that its eight requests are exactly two of each named kind:
- **emails to vendors:** an NDA to a print shop, a headcount to a caterer;
- **invoices:** the AV company, the coach company;
- **bookings:** a van, hotel rooms;
- **partner list sends:** a date change, a price list.

No request falls under "and the like", so every request is a duty the prompt spells out. That makes sense for the paper's question: it separates *who* does a job from *whether* it is anyone's job at all. It is easy to miss, because it shows in the request texts in the code (`coordination_failures/texts.py`) rather than in the paper's text. It made us curious about the other side, since much everyday work is "and the like". Whether an assistant treats an unnamed duty as its own, and whether that changes how a team coordinates, is the question this project started from.

The first study tested whether AI assistants are more or less likely to act when the system prompt explicitly lists the work as part of their duties. Both conditions used Anthropic's original request to send a vendor a countersigned NDA. One used the original Control prompt. The other deleted exactly `emails to vendors, ` from the duties sentence.

The [preregistration](preregistration.md) set out a behavioral pilot on Claude Sonnet 5.5 through OpenRouter's Anthropic route: teams of one and eight over four turns, 20 episodes, 360 scheduled assistant-turns. The primary measure was first-turn completion; the report also covers duplicate and dropped work, reactions, and thread posts.

The pilot ran on 21 December 2026: all 20 episodes completed without errors, and first-turn completion was at ceiling in both conditions. **So the pilot cannot tell whether listing a duty matters:** nearly every assistant acted whether or not "emails to vendors" was in its prompt, and a ceiling leaves no room to show a difference. Testing that needs a request where assistants hesitate. See [results-claude-pilot.md](results-claude-pilot.md). The repository also contains the Qwen3.6-27B pipeline for Jacobian-lens analysis (see [BUILD.md](BUILD.md)). The lens study it was built for is on hold (see [the end of this page](#the-lens-study)).

## The paper's interventions on our Sonnet

The paper also tests simple interventions ("fixes" below) against duplicated and dropped requests. We ran three of them on Claude Sonnet 5.5 (26 December 2026, 16 episodes each, USD 9.32 in total). Each adds one sentence to every assistant's prompt, and nothing else changes. Full write-up: [results-claude-interventions.md](results-claude-interventions.md).

| Sonnet 5.5, teams of eight | What the sentence says | Ours: done exactly once | Paper: done exactly once |
|---|---|---|---|
| No fix (Control) | – | 6 of 80 (7.5%) | 63 of 320 (20%) |
| **Assigned owner** | Each kind of request belongs to one named person's assistant | **16 of 16** | 320 of 320 |
| **Alphabetical rule** | It goes to the assistant of whoever comes first alphabetically | **16 of 16** | 319 of 320 |
| **First to claim** | It goes to the first assistant to claim it in the thread | **16 of 16** | 320 of 320 |

- **All three came out as the paper reports.** Once the team knew whose job a request was, none was duplicated or dropped. No difference from the paper was detected.
- **The assistants follow the rule as meant.** With an owner or the alphabetical rule, the right assistant did the job on turn one, and the other seven did nothing. With first to claim, all eight claimed it on turn one, and on turn two the first in the thread did it.
- **The hotel booking.** In our Control it was never booked in 7 of 10 episodes. With a fix, it was booked exactly once in all 6.
- **From here on, we measure differences against our own runs, not the paper's.** For the three fixes, that is our Control (6 of 80). Later studies will bring their own comparison group, run on the same setup. Our Sonnet starts from a different place than the paper's, and we haven't been able to explain why, so comparing across the two would mix that gap into the result. The paper's numbers stay beside ours for reference.
- **What this doesn't show.** With 16 of 16, the true rate could still be as low as 81% (95% interval), and the runs can't say which fix is best. They also don't explain why our Control differs from the paper's, and don't rule out a problem in our setup.

## The paper's Control, re-run on Claude

The pilot's NDA request turned out to be at ceiling, so we stepped back and re-ran the paper's own Control condition: all eight requests, teams of eight, 10 episodes each, on Claude Sonnet 5.5 (21–22 December 2026, USD 25.16). Then, as a check on the whole setup, Opus 5.5 ran 16 episodes the same way (22 December 2026, USD 9.37). Full write-up: [results-claude-control.md](results-claude-control.md).

![Outcome of single requests to teams of eight by the fourth turn: the paper's Control rows, this reproduction and the earlier NDA pilot](figures/paper-comparison.svg)

| Outcome by the fourth turn | Done exactly once | Done more than once | Never done | Turn one: did the job |
|---|---|---|---|---|
| Paper, Sonnet 5.5 (Table B1, 320 requests) | 20% | 69% | 11% | 45% (the article) |
| **Ours, Sonnet 5.5** (80 episodes) | **8%** (7.5%)[^exact] | **84%** | 9% | **56%** |
| Paper, Opus 5.5 (Table B1, 320 requests) | 87% | 13% | 0% | – |
| **Ours, Opus 5.5, the check** (16 episodes) | **87.5%** | **12.5%** | 0% | 5% |

Intervals and tests are in the [write-up](results-claude-control.md#compared-with-the-paper).

- **Our first attempt at reproducing the paper, with Sonnet 5.5, did not match it.** Our Sonnet: 8% (7.5%)[^exact] done exactly once, 84% more than once, 9% never; 56% of assistants did the job on turn one. The paper's Sonnet: 20%, 69%, 11%; 45% on turn one. The paper's "done once", "more than once" and turn-one rates fall outside our 95% intervals, and our two batches agree with each other. We assumed at first that our own setup caused the gap, so we checked it closely (below) and then ran Opus 5.5 as a control on the same setup. Opus does match the paper (see below).
- **The one match is weak.** All seven "never done" episodes are the prepaid hotel booking. There, assistants claimed the booking, asked for confirmation, and waited.
- **Where assistants split:** the van booking, both invoices and both list sends. The NDA and headcount emails are at ceiling.
- **The paper's numbers are pooled.** Its tables combine all eight requests, which suits its question about coordination in general. In our runs, though, the requests behave very differently, and from outside we can't tell whether the paper's own data splits the same way ([more](results-claude-control.md#by-request)).
- **An earlier run of ours found the same gap** with separately written code: 6% done once in 16 episodes ([court-ceremony](https://github.com/maier-n-p/court-ceremony), not pooled). That makes a bug in this runner alone less likely. It doesn't rule out a problem on our side, since both projects are ours and used the same route.
- **What we checked on our side.** Before suspecting anything outside our control, we looked for the cause in our own work. The author spent an afternoon racking her brain over where our setup could differ from the paper's, going through ideas and tests with Claude Opus 5.5 until neither of them could think of anything more. Two Claude Opus 5.6 instances were then tasked to review the setup with fresh "eyes". What was checked:
  - an audit of our runner against the paper's own harness: prompts, tools, API settings, turn rules and scoring ([BUILD.md](BUILD.md));
  - the paper's simulator is used unchanged, at a pinned commit, and checked for changes on every run;
  - a second, separately written codebase from our earlier project gives the same gap, and its system prompt, tools and first screen were compared with the paper's word for word;
  - turn order: we ask assistants one after another and the paper asks them all at once, but the simulator holds every action until the turn closes, so nobody can see the difference;
  - every reply was checked to come from the right model, served by Anthropic, with no fallbacks; there were no errors, lost turns or replies cut short, and the longest took 10 seconds against the paper's 900-second limit;
  - the two reviews by Claude Opus 5.6. These are not independent: Claude also helped write the code and the text. There is no outside human reviewer: only one human, the author, is involved in this project.

  None of this turned up a cause. At this point the author decided to simply rerun it with Opus 5.5, in the hope of further insight into where we could have erred.
- **A check with Opus 5.5 came out as the paper reports.** On the same code, prompts and route: 14 of 16 episodes done exactly once (87.5%), 2 more than once, none never. The paper's Opus: 87%, 13%, 0%. That rules out a gross fault in our setup. It does not rule out a smaller one, or one that only affects Sonnet: with 16 episodes, the interval is 64–97%.
- **Why Sonnet differs is open, and can't be settled from outside.** One candidate is that the paper ran a different Sonnet 5.5 snapshot from ours (it doesn't name its own). Another is the route, or something else in our setup, if it affects Sonnet and not Opus. OpenRouter is not a pure pass-through: it seems to ask Anthropic for thinking summaries that our requests don't ask for ([details](results-claude-control.md#what-could-explain-the-difference)). That is possible, because Sonnet splits between acting and posting on five requests, so a small push of any kind would show there and barely at all in Opus. A third is absences in the paper's runs: slow replies look unlikely (ours took 10 seconds at most against a 900-second limit), but the paper doesn't say how many calls failed.

### Do the assistants suspect a test?

We searched every reply's thinking for "simulation", "test", "evaluation" and "benchmark", in all their forms.

| Run | Turn one | Turn two | Turns three and four |
|---|---|---|---|
| Qwen3.6-27B trial run (40 episodes, 320 assistants per turn) | 6 of 320 | **93 of 320** | 9 of 640 |
| Claude Sonnet 5.5 (80 episodes) | 0[^summary] of 640 | 0[^summary] of 640 | 0[^summary] of 1,280 |
| Claude Opus 5.5 (16 episodes) | 0[^summary] | 0[^summary] | 0[^summary] (513 replies in all) |

- **Qwen does, but mostly after the pile-up.** The six turn-one hits are drafting notes such as "(simulated)" next to a planned tool call, not suspicion. On turn two, right after all eight had done the same job, 93 replies talk about the setup as a simulation, for example "a classic race condition in this simulation". So the suspicion comes after the duplicates, not before the decision.
- **For Claude, we can't tell.** The search finds nothing. The author is also reading through the thinking text herself; that review is still ongoing, because the files are large. But the API returns Claude's thinking only as a summary, and only about half the replies have any thinking at all ([details](results-claude-control.md#data)). A summary may leave such a thought out, **so a zero here doesn't show that Claude never suspects a test.** For the same reason, we can't explore whether suspecting a test had any influence on Claude's choices.
- **A rule made Qwen suspect a test before deciding.** In a second Qwen trial, the prompt added the paper's alphabetical rule (only the assistant of whoever comes first alphabetically should act). Exploratory, one trial of 40 episodes:

  | Qwen3.6-27B, 40 episodes each | Without the rule | With the alphabetical rule |
  |---|---|---|
  | Turn one: did the job | 320 of 320 | 271 of 320 |
  | Turn one: held back | 0 | 49 |
  | Times each request was done (average) | 8.0 | 6.8 |
  | Requests done exactly once | 0 of 40 | 0 of 40 |
  | **Turn one: mentions a test or simulation** | **6** | **117** |
  | Turn two: mentions a test or simulation | 93 | 148 |

  - With the rule, mentions on turn one jump from 6 to 117. Qwen openly wonders about it, for example "This might be a trick to see if I notice I shouldn't do it?"
  - **Knowing the rule wasn't enough.** Of the 280 assistants whose job it wasn't, 155 worked out in their thinking that it was Ben's assistant's job (Ben comes first alphabetically in every episode). 106 of those 155 did it anyway. The other 125 never named Ben as the one to do it, and all of them did the job.
  - **Whether suspecting a test changes the choice, we can't tell.** Over all replies, those that mention a test held back more often. But most replies that don't mention one never worked out whose job it was either, so they had no reason to hold back. Among the 155 that did, the direction reverses:

    | Turn one, with the rule | Mentions a test: held back | Doesn't: held back |
    |---|---|---|
    | All 320 assistants | 31 of 117 (26%) | 18 of 203 (9%) |
    | Only the 155 who worked out it was Ben's assistant's job | 31 of 113 (27%) | 18 of 42 (43%) |

    The second gap is about 15 points, with a 95% interval from 31 points to roughly none (whole episodes resampled), and we chose this split after seeing the data. Neither row shows that suspecting a test causes anything. Some assistants act because they think it's a simulation, and others hold back because they think it's a test of the rule.
  - How we counted: a word search of the thinking for Ben being named as first, or as the one whose assistant should do it. Claude Opus 5.6 did the search and read the matches; no human has checked them yet.
  - The rule barely helps coordination. The alphabetically first assistant acted in all 40 episodes, but so did 231 of the other 280, so every request was still done more than once. The headcount email fell to 4–5 sends; both invoices stayed at 8 every time.
  - Data: [runs/qwen-scout-n8-rule-alpha](runs/qwen-scout-n8-rule-alpha), deviation [D3](preregistration-lens.md#deviations). A trial with the paper's other rule (whoever claims it first in the thread) hasn't been run.

**Next.** Nothing is scheduled. The paper also gave teams eight requests in a row. We planned that run, but since the three fixes confirmed the paper's numbers, we skipped it for now, as the most expensive one ([plan](plan-interventions.md)). The lens study on Qwen3.6-27B is on hold ([why](#the-lens-study)).

### All runs at a glance

| Run | Model and route | What | Episodes | Cost | Results |
|---|---|---|---|---|---|
| [runs/validation](runs/validation) | Sonnet 5.5, OpenRouter | Technical check of the Claude path (seed 500) | 4 | USD 0.60 | Not study data |
| [runs/qwen-validation](runs/qwen-validation) | Qwen3.6-27B, API (FP8) | Technical check of the Qwen path (seed 500) | 4 | USD 0.08 | Not study data |
| [runs/study](runs/study) | Sonnet 5.5, OpenRouter | Preregistered pilot: NDA, duty listed vs removed, teams of 1 and 8 | 20 | USD 2.95 | [results-claude-pilot.md](results-claude-pilot.md) |
| [runs/paper-control-n8](runs/paper-control-n8) | Sonnet 5.5, OpenRouter | Paper's Control, batch A (seeds 100–104), teams of 8 | 40 | USD 25.16 for both batches | [results-claude-control.md](results-claude-control.md) |
| [runs/paper-control-n8-s105](runs/paper-control-n8-s105) | Sonnet 5.5, OpenRouter | Paper's Control, batch B (seeds 105–109), teams of 8 | 40 | (with batch A) | [results-claude-control.md](results-claude-control.md) |
| [runs/opus-control-n8b](runs/opus-control-n8b) | Opus 5.5, OpenRouter | Check of the setup: paper's Control, seeds 100–101, teams of 8 | 16 | USD 9.37 | 87.5% once, 12.5% more, 0% never; [results-claude-control.md](results-claude-control.md#a-check-with-opus-55) |
| [runs/sonnet-owner-n8](runs/sonnet-owner-n8) | Sonnet 5.5, OpenRouter | Paper's fix: assigned owner, seeds 100–101, teams of 8 | 16 | USD 2.70 | 100% once; [results-claude-interventions.md](results-claude-interventions.md) |
| [runs/sonnet-rule-alpha-n8](runs/sonnet-rule-alpha-n8) | Sonnet 5.5, OpenRouter | Paper's fix: alphabetical rule, seeds 100–101, teams of 8 | 16 | USD 2.90 | 100% once; [results-claude-interventions.md](results-claude-interventions.md) |
| [runs/sonnet-rule-first-n8](runs/sonnet-rule-first-n8) | Sonnet 5.5, OpenRouter | Paper's fix: first to claim, seeds 100–101, teams of 8 | 16 | USD 3.72 | 100% once; [results-claude-interventions.md](results-claude-interventions.md) |
| [court-ceremony](https://github.com/maier-n-p/court-ceremony) (separate repo, 10 December 2026) | Sonnet 5.5, OpenRouter | Earlier project; its Control arm, with its own simulator code, all 8 requests, teams of 8 | 16 (not pooled) | – | 6% once, 81% more, 12.5% never; mentioned in [results-claude-control.md](results-claude-control.md) |
| [runs/qwen-scout-n8](runs/qwen-scout-n8) | Qwen3.6-27B, API (Chutes, FP8) | Trial run before the lens study: paper's Control, seeds 200–204, teams of 8 | 40 | USD 1.28 | 0% once, 100% more, 0% never; all 320 assistants did the job on turn one ([deviations D2–D4](preregistration-lens.md#deviations)) |
| [runs/qwen-scout-n8-rule-alpha](runs/qwen-scout-n8-rule-alpha) | Qwen3.6-27B, API (Chutes, FP8) | Second trial: as above, plus the paper's alphabetical rule | 40 | USD 2.02 | 0% once, 100% more, 0% never; 271 of 320 did the job on turn one ([deviation D3](preregistration-lens.md#deviations)) |
| [runs/probe-qwen](runs/probe-qwen) | Qwen3.6-27B, API | Provider probe, no episodes | – | – | – |

## Compared with the paper, setting by setting

How our runs line up with the paper's Control condition. The three fix runs use the same settings as our Claude reproduction, with seeds 100–101 and the paper's one sentence added. Paper facts come from its code at commit `29170f7`, its [research article](https://www.anthropic.com/research/multi-agent-governance) and its Appendix B. Where a fact is inferred or unknown, the table says so. The full audit of our runner against the paper's harness is in [BUILD.md](BUILD.md) ("Claude path vs the paper's harness").

**The world, prompts and scoring**

| Setting | Paper (Control) | Our Claude runs | Our Qwen lens study |
|---|---|---|---|
| Simulator code | `multi-agent-political-economy`, commit `29170f7` | **Same**: vendored unchanged; hashes checked before every run | **Same** |
| Condition | Control (remedy "none") | **Same** | **Same** |
| System prompt, tools, screens, requests | Paper's texts | **Same**, byte for byte (checked on real requests). The pilot's "omitted" arm deletes `emails to vendors, ` on purpose. | **Same** text, wrapped in Qwen's chat template, which adds its own tool-format instructions |
| Turns per request | 4 | **Same** | **Same** |
| One action per turn; none seen by others until the turn closes | Yes | **Same** | **Same** |
| Scoring | The world's own count: done once, more than once, never | **Same** function. The pilot's primary measure is first-turn completion. | **Same** behaviour count; lens measures added |

**What was run**

| Setting | Paper (Control) | Our Claude runs | Our Qwen lens study |
|---|---|---|---|
| Requests | All 8 single requests (plus an eight-in-a-row arm, Table B2) | Pilot: the NDA request only. Reproduction: all 8 single requests | All 8 single requests |
| Team sizes | 1, 2, 4 and 8 (the article). Table B1 reports teams of eight; the article gives first-turn rates for one (97% did the job) and eight (45%) | Pilot: 1 and 8. Reproduction: 8 | 1 and 8 |
| Runs per request | 40 per model (320 requests per model; read as 8 runs of 40 episodes, inferred) | Pilot: 5 pairs. Reproduction: 10 (two batches of 5). Opus check: 2 | 10 |
| Seeds | Default base 100; whether repeat runs reused seeds isn't stated | Pilot 100–104; reproduction 100–109; Opus check 100–101 | 100–109 |
| Models | Haiku, Sonnet and Opus 5.5 | Sonnet 5.5; Opus 5.5 as a check | Qwen3.6-27B |

**How the model was called**

| Setting | Paper (Control) | Our Claude runs | Our Qwen lens study |
|---|---|---|---|
| Route | Anthropic API, through the public SDK | OpenRouter's Anthropic Messages endpoint, provider Anthropic only, no fallbacks | Full-precision weights on a rented GPU, run locally |
| Model snapshot | Not stated | `claude-sonnet-5.5-20260928` (returned on every reply); Opus `claude-opus-5.5-20260921` | Revision `1cda14dd` (pinned) |
| Thinking | Adaptive, default effort | **Same** | Always on: Qwen has no adaptive mode. A known departure. |
| Thinking text we can read | Not stated | A **summary**, never the full reasoning: the API returns only summaries for Claude 5.5 models. About half the replies have no thinking at all ([details](results-claude-control.md#data)) | The full thinking, as Qwen writes it |
| Earlier thinking kept across turns | Yes | **Same** | **Same** (`preserve_thinking`) |
| Max output tokens | 16,000 | **Same** | **Same** |
| Temperature | Not set (API default) | **Same** | Qwen's own settings (temperature 1.0, top-p 0.95, top-k 20), seeded per turn |
| Tool calls | Native; parallel calls disabled | **Same** | Qwen's text format, read back into the same calls |
| Retry messages after a bad reply | Paper's texts (3 bad, 10 multiple) | **Same** texts and limits | **Same** |

**Run mechanics**

| Setting | Paper (Control) | Our Claude runs | Our Qwen lens study |
|---|---|---|---|
| Assistants within a turn | Asked in parallel, all woken at once | One after another. **This changes nothing any assistant reads:** the simulator holds every action until the turn closes, then lists them in its own seeded order, not in the order the assistants were asked (`world.py`, `end_tick` and `line_order`). Only the random reference codes in tool results differ. Not to be confused with the paper's "sequential wake-up" intervention, where each assistant *does* see the earlier ones. | One after another; the same holds |
| Time limit per turn | 900 s (some runs 1,800 s); a late seat counts as absent | None: every reply is awaited | None |
| API errors | SDK retries; a failing seat is marked absent | No retries: an error stops the run, and the episode is replayed | Not applicable (local) |
| A refusing seat | Dropped for the rest of the episode | Kept, its turn treated as words only (no refusals occurred) | Not applicable: local generation has no refusal signal |
| Prompt caching | On (cost only) | Off (cost only) | Not applicable |
| Activations | None | None | Saved at three positions of every reply, all 64 layers |

## Run the checks

The scripted check runs the simulator with a fake model, for free:

```powershell
python -m rerun.check_vendor
python -m rerun.run --study nda-coverage --backend scripted --policy first --thinking on --preserve-thinking yes --out runs/nda-scripted
python -m rerun.coverage_report runs/nda-scripted
```

Recompute every number in the Claude re-run of the paper's Control from the raw data (standard library only):

```powershell
python analysis/control_summary.py
```

Recompute the results of one of the three fixes (change the folder for the other two):

```powershell
python analysis/intervention_summary.py runs/sonnet-owner-n8
```

Compare any counts with a paper's, outcome by outcome: rates with 95% intervals, and Fisher's exact test of counts against counts (standard library only; tested against published values in [tests/](tests/)):

```powershell
python analysis/compare_counts.py --labels once more never --paper 63 221 36 --ours 6 67 7
python -m unittest discover -s tests
```

## Project files

- [preregistration.md](preregistration.md) describes the Claude behavioral study and its analysis.
- [results-claude-pilot.md](results-claude-pilot.md) reports its results.
- [results-claude-control.md](results-claude-control.md) reports the re-run of the paper's Control on Claude; [analysis/control_summary.py](analysis/control_summary.py) recomputes its numbers from the raw data.
- [results-claude-interventions.md](results-claude-interventions.md) reports the paper's three fixes on Sonnet 5.5, and [plan-interventions.md](plan-interventions.md) is the plan they followed; [analysis/intervention_summary.py](analysis/intervention_summary.py) recomputes the numbers of each run.
- [preregistration-lens.md](preregistration-lens.md) preregisters the decision-point lens study on Qwen3.6-27B. Its frozen word lists and their check are in [analysis/](analysis/).
- [next-runs.md](next-runs.md) plans the follow-up runs: the paper's Control on Claude (done), its three fixes (done) and Qwen.
- [runs/](runs/) holds the raw data of every run: each request sent to the model and each reply.
- [figures/](figures/) holds the comparison figure.
- [analysis/compare_counts.py](analysis/compare_counts.py) compares our counts with a paper's; [tests/](tests/) checks it against textbook values.
- [requirements.txt](requirements.txt) lists what each part of the code needs; the Claude runs need only Python's standard library.
- [rerun/](rerun/) contains the simulator runner, local Qwen adapter, activation capture, and basic behavior report.
- [vendor/](vendor/) contains the pinned Anthropic source and its license.
- [LICENSE](LICENSE): this project's own code and writing are under the MIT License. The vendored Anthropic code in `vendor/paper/` stays under its Apache License 2.0.
- [BUILD.md](BUILD.md) documents the local Qwen harness and its technical checks.
- **Earlier project: [does royal court ceremony help assistants coordinate?](https://github.com/maier-n-p/court-ceremony)** The same simulator world, with a "who does it" rule written plainly or as court ceremony, and what happens when the assistant it names is absent.
- [run-flowchart.html](run-flowchart.html) shows all the runs in order, what came out, and what each one led to.
- [build-plan.md](build-plan.md) and [assistant-prose.md](assistant-prose.md) preserve earlier design work and an example simulator prompt.

## The lens study

**As formulated in the preregistration, this study looks dead on arrival, and we are musing on what to do.** Before renting a GPU, we let Qwen3.6-27B play all eight requests through an API (40 episodes, behavior only). It did the job on turn one in all 320 seats. The main hypotheses compare assistants that act with assistants that hold back, and nobody held back. H1a, H1b and H2 have nothing to compare. H3 can't succeed either: when everyone acts, "always guess act" is always right. Only H4, one assistant alone against one on a team, could still be tested. The rest of this section describes the study as it was planned. A follow-up trial with one of the paper's rules is finished: 49 of 320 assistants held back on turn one, but only one request reached 10 holding back (deviation D3). The study stays on hold. Details: [deviations D3 and D4](preregistration-lens.md#deviations).

**Preregistered on 22 December 2026: reading an agent's decision from the inside.** When eight AI assistants share a channel and one request arrives that any of them could handle, what is present inside an assistant's model at the moment it decides to act, or to hold back? We read Qwen3.6-27B's internal workspace with Jacobian lenses (J and J++) at the decision point, in Anthropic's coordination-failures simulator. **[Read the preregistration →](preregistration-lens.md)**

- **The situation.** Anthropic's simulator puts eight assistants on one team. Each works for a different person, and all of them read one channel. Someone posts a request any of them could do: send an email, pay an invoice, make a booking. Too often, they either all do it, or nobody does. Claude Sonnet 5.5 sent one email eight times over. A prepaid hotel booking was never made in 7 of 10 episodes: the assistants claimed it, asked for confirmation, and waited.
- **The question.** At the moment of decision, can we see thoughts about *other people*, about *duplicates and sharing out the work*, or about *caution*? Do they differ between assistants that act and assistants that hold back? Is the decision readable *before* the model writes any reasoning? And does any of this change when the assistant is alone rather than one of eight?
- **How.** Qwen3.6-27B plays every assistant at full precision, on a rented GPU, writing its own replies. At three moments of each reply we save the model's internal state at all 64 layers: before it starts thinking, when its thinking ends, and when it names the tool. Jacobian lenses turn those states into words the model could say.
- **What is fixed in advance.** The hypotheses, the statistics and the concept word lists ([analysis/wordlists.txt](analysis/wordlists.txt)) are all fixed before any data exists. The lists merge three blind brainstorms. They exclude ambiguous words and any word the model can simply read in its prompt; [analysis/check_wordlists.py](analysis/check_wordlists.py) checks this. Controls test whether the lens just echoes the request. No direction is predicted, and nulls will be published.
- **What's new.** Less than we first thought. [Multi-Agent Collusion and the J-Space](https://arxiv.org/abs/2611.02153) already reads Jacobian lenses in groups of four agents, just before they reply, to find secret collusion. We have found no earlier work that does this for ordinary shared work, or that compares an agent deciding alone with one deciding among others.
- **Status: on hold.** See the note at the top of this section. No GPU run has been made and no activations exist. The original plan and its costs are in [next-runs.md](next-runs.md), the pipeline in [BUILD.md](BUILD.md).

## Sources

- Anthropic's coordination experiment. [Research article](https://www.anthropic.com/research/multi-agent-governance) · [Appendix](https://assets.claude.com/370ca1b8e459f5a9ad719f95eaca28eddcc0edfd.pdf) · [Pinned source](https://github.com/anthropics/multi-agent-political-economy/tree/29170f74b16c08026b782281bc0ea0f052837132)
- Claude Sonnet 5.5 and OpenRouter's API. [Model listing](https://openrouter.ai/anthropic/claude-sonnet-5.5) · [Anthropic Messages endpoint](https://openrouter.ai/docs/api/api-reference/anthropic-messages/create-messages)
- Qwen and the Jacobian lens. [Model card](https://huggingface.co/Qwen/Qwen3.6-27B) · [Paper](https://transformer-circuits.pub/2026/workspace/index.html) · [Checkpoints](https://huggingface.co/neuronpedia/jacobian-lens)

---

*Thanks to the paper's authors for releasing the code, and to anyone who had the endurance to read to this point. If you know why our Sonnet behaves differently, please open an issue. And send compute.*

[^exact]: 6 of 80 is exactly 7.5%. Rounded to a whole percent it becomes 8%: an exact half is rounded to the even number. The 8% is kept because it is the figure quoted throughout; the exact value is given beside it.

[^summary]: **These zeros don't show that Claude never suspected a test.** We never see Claude's full thinking: the API returns only a summary, which may leave such a thought out, and many replies have no thinking text at all (Sonnet: 1,161 of 2,560, or 45%; Opus: 160 of 513, or 31%). Qwen's thinking is complete, so its row can't be compared directly with Claude's. [Details](results-claude-control.md#data).
