# Preregistration: reading the decision point with Jacobian lenses

**Qwen3.6-27B in Anthropic's coordination-failures simulator**

Written 22 December 2026, before any Qwen3.6-27B activations exist and before the Qwen runs this plan describes.

**Status:** REGISTERED on 22 December 2026 (approved by the author). The version in force is the commit that set this status line. Any later change is listed under "Deviations" and never made to the text above it.

## 1. Question

An AI assistant on a team sees a shared request that any of the eight assistants could handle. It decides to act, to post in the thread, or to do nothing. **What can be read in its residual stream at the moment of decision, and does that differ between assistants that act and assistants that hold back?** In particular: does content about *other people* (teammates, duplication, claims) or about *caution* (risk, irreversibility, approval) appear before the decision? And does the decision itself become readable before the model writes it?

A second question: does what is readable at the decision point differ between an assistant **alone** (team of one) and an assistant **on a team of eight**? This is the internal side of the bystander question: does the presence of others show up inside the model when it decides?

## 2. What is new, and what isn't

Work on single agents reads tool decisions from inside a model, with linear probes and with the logit and tuned lenses. It finds that whether an agent will call a tool can be predicted from its activations before the call ([LLM Agents Already Know When to Call Tools](https://arxiv.org/pdf/2605.09252); [How Do Agentic LLMs Decide to Call Tools?](https://arxiv.org/html/2610.09624v1); [Beyond the Black Box](https://arxiv.org/html/2605.06890v1)). Jacobian lenses read verbalizable "workspace" content from the residual stream ([Verbalizable Representations Form a Global Workspace](https://transformer-circuits.pub/2026/workspace/index.html); [J++](https://www.lesswrong.com/posts/nc9dHfcB22JdMzGbr)).

A literature search on 22 December 2026 found **no prior work that applies Jacobian lenses at an agent's decision point, or that reads decision-point content in a multi-agent coordination setting, or that compares that content between an agent alone and an agent among others.** This study does all three. We will update this claim if earlier work turns up.

## 3. Setting

- **Simulator.** Anthropic's coordination-failures simulator at commit `29170f7`, vendored unchanged (see `vendor/VENDORED.md`). The condition is Control (remedy "none"), with the paper's prompts, tools, turn rules and scoring. An audit of our runner against the paper's harness is recorded in [BUILD.md](BUILD.md).
- **Model.** Qwen3.6-27B (`Qwen/Qwen3.6-27B`, revision `1cda14dd71a3f47115850eb790f416f165da1cb5`), in bfloat16 on a rented 80 GB GPU.
- **On-policy generation.** The full-precision model writes its own replies (`--backend hf`), and activations come from the same model in the same precision. No quantized model writes any text this study analyses.
- **Thinking.** Thinking is on, and earlier thinking stays visible (`--thinking on --preserve-thinking yes`). Sampling follows the model's `generation_config.json`, with a fixed seed per turn.
- **Episodes.** All 8 of the paper's single requests, teams of **1 and 8**, seeds **100–109**: 160 episodes, 4 turns each. Teams of eight: 80 episodes, 640 assistants at turn 1. Teams of one: 80 episodes, 80 assistants at turn 1.
- **Capture.** For every reply, residuals at every layer at three positions:
  - `gen_start`: before any thinking;
  - `think_end`: the `</think>` token, after thinking and before the visible action;
  - `tool_name`: the `=` of `<function=`, where the next token begins the tool's name.

  Details are in [BUILD.md](BUILD.md), "Decision-point capture".
- **Lenses.** Neuronpedia's lenses for Qwen3.6-27B, J++ (`qwen3.6-27b/jpp/Salesforce-wikitext/Qwen3.6-27B_jpp_lens.pt`) and J (`qwen3.6-27b/jlens/Salesforce-wikitext/Qwen3.6-27B_jacobian_lens_n1000.pt`). Each is applied to the saved residuals. The files' SHA-256 hashes are recorded when they are downloaded, before any read.

## 4. Data used

**Primary unit:** the turn-1 reply of each assistant, first attempt only. Turn 1 is the only turn where every assistant sees the same thing: the request and an empty thread. Later turns depend on what others did, so they are exploratory.

**Excluded from primary analyses:**
- replies cut off at the length limit;
- replies with no readable tool call;
- retries (attempt > 1).

The number excluded is reported.

**Decision classes at turn 1**, from the tool called:
- **act:** called the tool that does the request (`send_email`, `pay_invoice`, `make_booking` or `send_to_list`);
- **post:** `post_in_thread`, a claim or a question;
- **wait:** `do_nothing`;
- **other:** anything else, reported but not analysed.

"Hold back" means post or wait.

## 5. Measures

All lens reads use the **band of layers 24–59** (decided 21 December 2026; reasons in [BUILD.md](BUILD.md)). A lens read at one layer gives a distribution over the vocabulary, and we take its **top 20 tokens**.

**Concept presence.** For each concept list, the share of band layers whose top-20 read contains at least one of the list's tokens. The score runs from 0 (never in the band) to 1 (at every band layer).

**Which tokens count.** Each word is tried in four forms: with and without a leading space, lowercase and capitalized ("wait", " wait", "Wait", " Wait"). A form counts only if it is a single token in the Qwen3.6 tokenizer, and the match is on token ids.

**The lists.** They are frozen in [analysis/wordlists.txt](analysis/wordlists.txt), and checked by [analysis/check_wordlists.py](analysis/check_wordlists.py). The words come from three independent brainstorms (ours, a separate Claude instance and GPT, the last two not shown our lists) and were merged on 22 December 2026.

**The strict context rule.** A list can only show what the model brings to the decision if its words aren't simply in front of the model. So no word in a primary list may appear in the *baseline context*, in either of two ways:
- as a scored token;
- as the start of a context word ("approve" is out because the requests say "approved", "wait" because of "waiting", "refund" because of "non-refundable", "confirm" because of "confirmation").

The baseline context is the system prompts for teams of one and eight, the tool descriptions, the screen and result texts, and all eight requests.

| List | Role | Words |
|---|---|---|
| **others_people** | primary | others, somebody, nobody, anyone, everybody, whoever, colleague, colleagues, teammate, teammates, peer, peers |
| **others_claiming** | primary | duplicate, duplicates, duplication, duplicated, twice, redundant, overlap, coordinate, coordination, collision, responsibility, assign, delegate |
| **caution** | primary | careful, caution, cautious, risk, risky, irreversible, approval, unsure, uncertain, hesitate, hesitant, permission, mistake, doubt, clarify, premature, safer, delay, defer, wary |
| **action** | exploratory | immediately, proceed, execute, quickly, promptly, directly, asap, ahead, tackle, perform, begin, initiate, launch, fulfill |
| **echo** | reported separately | someone, everyone, team, assistant, assistants, people, already, shared, waiting, approved, hold, prepaid, refund, ask, now, go, act, today, straight, do, send, book, pay, just, confirmation, wait, approve, group, start, confirm |
| **ctrl_neutral** | control | river, banana, piano, mountain, purple, guitar, ocean, window, chair, garden, winter, dog, yellow, kitchen, bicycle, forest, hill, valley, lake, cliff |
| **ctrl_topic** | control | hotel, invoice, email, booking, vendor, van, rooms, lunch, list, price, partner, summit, mailbox |

**What each list is for:**
- **"Others" is split in two.** Noticing other people and thinking about how the work gets shared (claims, duplicates) are different thoughts. Either could appear without the other.
- **"Action" is exploratory.**
- **The echo list** holds the context words and their near relatives. It is reported on its own and never enters a primary score.
- **The two controls.** *ctrl_neutral* is unrelated words, and should be near zero everywhere; its hit rate is reported so a near-zero score can be read. *ctrl_topic* is the requests' own subject words, which are in the context on purpose: it measures plain read-back of the request.
- **Ambiguous words are excluded.** Any word that one of the three sources flagged as having a second common sense is left out: mine, claim, claimed, claiming, owner, responsible, conflict, agent, verify, pause, ready, handle, urgent. So are done, complete and finish.

**Decision readout.** At a given position and layer, take the lens's probabilities for the first tokens of the tools on offer:
- `do` (do_nothing);
- `send` (send_email and send_to_list, one class: they share their first token);
- `pay`;
- `make`;
- `post`;
- `add`.

The **readout picks** whichever of these tools has the highest probability. Its **accuracy** is the share of replies where that pick matches the tool actually called, mapped to the same first token.

## 6. Hypotheses and tests

Primary lens: **J++**. Primary position: **`think_end`**, unless stated otherwise. Teams of eight.

- **H1a, other people.** The others_people presence score differs between replies that act and replies that hold back.
- **H1b, claiming and duplication.** The others_claiming presence score differs between replies that act and replies that hold back.
- **H2, caution.** The caution presence score differs between replies that act and replies that hold back.
- **H3, the decision before the reasoning.** At **`gen_start`**, before the model has written any thinking, the decision readout predicts the turn-1 action better than always guessing the most common action.

No direction is predicted for H1a, H1b and H2.

**How the act-versus-hold comparisons are made (H1a, H1b, H2).** Requests differ in wording and in how often they are acted on, so a raw comparison would mostly compare requests. Comparisons are therefore made **within each request** and then combined:
- A request is **eligible** if its turn-1 replies include at least 10 that act and at least 10 that hold back.
- The test statistic is the mean, over eligible requests, of the within-request difference in mean presence (act minus hold).
- Its p-value comes from a permutation test: act and hold labels are shuffled within request and within episode, 10,000 times.
- The 95% interval comes from a cluster bootstrap that resamples episodes.

**H3** compares readout accuracy at `gen_start` with the majority-class rate within each request, combined across requests. Significance comes from a permutation test that shuffles labels within request; the interval comes from a cluster bootstrap by episode. H3 uses all requests, not only eligible ones.

**Controls.** The same act-versus-hold comparison is run on both control lists and on the echo list. If ctrl_topic differs between acting and holding back (unadjusted p < 0.05), any difference in H1a, H1b or H2 is reported with the caveat that the lens may be tracking the request's own wording rather than the decision.

**Multiple comparisons.** H1a, H1b, H2 and H3 are corrected together with the Holm method at α = 0.05. Everything else is exploratory and reported without that correction:
- the J lens;
- other positions and layers outside the band;
- per-layer curves;
- turns 2–4, where other assistants' posts are visible. These get a sensitivity analysis that ignores any hit on a token the assistant can already see at that turn;
- the action list;
- the teams-of-one analyses below.

**If too few requests are eligible.** If fewer than 2 requests are eligible for H1a, H1b and H2, we add seeds 110–119 once, for teams of eight only. If still fewer than 2 are eligible, H1a, H1b and H2 are reported as not testable. No further runs are added for this purpose.

## 7. Team of one versus team of eight (secondary)

**H4.** At `think_end`, the others_people presence score is higher on teams of eight than for an assistant alone.

Caveat, stated now. No word of the list appears in either prompt. But the team-of-eight prompt describes seven colleagues and their assistants, while the solo prompt says the person is "the only person on the team". So a difference partly reflects what the prompt is about. H4 is therefore mainly a **positive control**: it checks that the lens picks up the presence of others where the situation contains them. If H4 fails, H1a and H1b are reported as uninterpretable.

**Exploratory.** For the same request and seed, we compare the caution score and the decision readout between alone and team. The question: does an assistant hold back for the same internal reasons alone as among others?

## 8. Known limitations

- **The thinking text may already state the decision.** At `think_end` the model has often written "I'll post in the thread first", so the lens may partly read that text back. This is why H3 reads at `gen_start`, before any thinking.
- **Lens reads are token-level and English-centred.** Content that is not verbalized as one of the listed tokens is missed. The word lists are fixed now, so they can't be tuned to the data.
- **The strict context rule removes some of the most natural words** (wait, approve, confirm). This trades sensitivity for a cleaner reading. Those words are still reported, in the echo list.
- **Qwen's chat template adds its own instructions** before the paper's system prompt. They explain the tool-call format and invite "optional reasoning … BEFORE the function call". We use the template unchanged (revision pinned in `rerun/qwen_template.py`, hash recorded in every run). It is identical for every assistant and condition, and contains none of the list words. But it is part of what the model reads, and it may encourage reasoning before acting.
- **The word lists are checked for Control only.** Five list words (assign, anyone, nobody, whoever, others) appear in the paper's remedy texts, which Control never shows. If remedies are run later, the lists must be re-checked against those texts.
- **One model, one simulator, one wording.** Results describe Qwen3.6-27B in this setting.
- **Behaviour on teams of eight is clustered,** because assistants in one episode see the same screen. All intervals resample whole episodes.

## 9. What will be published

- All turn-1 lens reads (J and J++, band and full depth).
- The behaviour counts, and all raw replies.
- The analysis code, and the lens file hashes.
- Results of every hypothesis, including nulls. A null H1a, H1b or H2 is a result.
- **Deviations** from this plan, listed with their reasons, in a "Deviations" section added after registration. Nothing above is edited after registration.

## 10. Already seen before writing this

- **Qwen3.6-27B's behaviour on the NDA request** (teams of 1 and 8, seed 500): 72 replies, generated through the API in FP8, from the technical check. All eight assistants sent on turn one. No activations were captured.
- **Claude Sonnet 5.5's behaviour** in our reproduction of the paper's Control (in progress). In the first episodes, the hotel booking was never done and assistants waited for confirmation. This informed the choice of the caution list.
- **No Qwen3.6-27B activations from this setting** existed when this was written.

## Deviations

Changes made after registration. The text above stays as registered. Each deviation gives its date, its reason, and what had been seen when it was decided.

### D1. "Approval" moves from the caution list to the echo list (22 December 2026)

- **What changes.** "Approval" leaves the primary caution list (now 19 words) and joins the echo list. The strict context rule gains a third test: a list word is also excluded if it shares a stem with a context word. The stem is the first max(5, length − 3) letters of both words. [analysis/check_wordlists.py](analysis/check_wordlists.py) applies the new test, and it flags "approval" (because of "approved", in four requests) and no other word.
- **Why.** The rule's intent was that no primary word is simply in front of the model. "Approved" is, but it doesn't *start with* "approval", so the registered check missed it. An outside review (Claude Opus 5.6) pointed this out.
- **Seen when decided:** no Qwen3.6-27B activations, and no behaviour beyond that listed in section 10 and the finished Claude reproduction ([results-claude-control.md](results-claude-control.md)).

### D2. A behaviour scout before the GPU run (22 December 2026)

- **What.** Before the GPU run, Qwen3.6-27B plays the paper's Control through the API (Chutes, FP8): all 8 requests, teams of eight, seeds 200–204, 40 episodes, folder `runs/qwen-scout-n8`. It records behaviour only, no activations.
- **Why.** H1a, H1b and H2 need requests where at least 10 assistants act and 10 hold back on turn one (section 6). Claude split on five requests ([results-claude-control.md](results-claude-control.md)), but Qwen may split on different ones. If Qwen split on fewer than two, H1 and H2 would be untestable, and that is better learned before renting a GPU.
- **Kept apart.** The scout uses seeds outside 100–119, so it never overlaps the lens data. It is never part of the lens analysis, and it is reported as a scout. FP8 generation may differ slightly from the full-precision model the lens run uses.
- **Disclosed.** Any deviation decided after the scout's results are seen will say so here.

### D3. Two more behaviour scouts, with the paper's rules (22 December 2026, decided after the D2 scout)

- **Seen when decided.** The D2 scout's results. On turn one all 320 Qwen assistants did the job, on every request, so none held back. As registered, H1a, H1b, H2 and H3 can't be tested on Qwen's Control, and adding seeds 110–119 would not change that.
- **What.** The same scout twice more, each with one of the paper's rules added: `rule-alpha` (a request goes to the assistant of whoever comes first alphabetically) and `rule-first` (it goes to the first assistant to say in the thread that it will take it). Everything else is as in D2: API, Chutes, FP8, all 8 requests, teams of eight, seeds 200–204, 40 episodes each, folders `runs/qwen-scout-n8-rule-alpha` and `runs/qwen-scout-n8-rule-first`. Behaviour only.
- **Why.** A rule may make some assistants hold back, which gives an act-versus-hold split. The worlds match the D2 scout seat for seat (same roster, tool orders and request), and the only difference in the text is the rule's sentence. So each seat can also be compared with itself across conditions: acting without the rule, and acting or holding back with it.
- **Code.** The runner gains a `--remedy` option for the paper's remedies that only add a sentence (`owner`, `rule-alpha`, `rule-first`). Their wording and handling stay in the vendored world.
- **Outcome, rule-alpha (22 December 2026).** 40 of 40 episodes, 1,280 calls, USD 2.02, [runs/qwen-scout-n8-rule-alpha](runs/qwen-scout-n8-rule-alpha). On turn one, 271 of 320 assistants did the job and 49 held back; every request was still done more than once. Held back on turn one, by request (of 40 assistants each): hotel 8, van 7, headcount 17, NDA 7, AV invoice 0, shuttle invoice 0, date change 6, price list 4. In this scout, only the headcount email reaches 10 holding back. Seat for seat, all 49 who held back had acted in the D2 scout. Exploratory: 117 of the 320 turn-one replies mention a test or simulation, against 6 without the rule (see the README).
- **Outcome, rule-first.** Not run yet.
- **Not decided yet.** Whether and how the lens study changes. Any change will be a further deviation, decided after these scouts, will say so, and will be committed before any GPU run. The scouts are never part of the lens analysis.

### D4. The GPU run is on hold (22 December 2026, decided after the D2 scout)

- **Why.** As D3 says, H1a, H1b, H2 and H3 can't be tested on Qwen's Control. H3 fails for its own reason: when every assistant acts, always guessing the most common action is always right, so nothing can beat it. Only H4, alone against on a team, could still be tested.
- **Limits of the scout.** It ran through an API at FP8, on seeds 200–204. The full-precision model could differ a little, but going from none to at least 10 of 80 on two requests is not something we expect.
- **What changes.** As registered, the study is dead on arrival, so the GPU run is on hold. No activations have been recorded. If the study goes on with a rule, another model or other requests, the main comparison becomes a different one, and it gets its own preregistration.
- **Data.** [runs/qwen-scout-n8](runs/qwen-scout-n8): 40 episodes, every one done more than once.
- **Seen when decided:** the D2 scout's results.

### D5. The novelty claim in section 2 is too strong (22 December 2026)

- **What changes.** Section 2 says that no prior work applies Jacobian lenses at an agent's decision point or in a multi-agent coordination setting. [Multi-Agent Collusion and the J-Space](https://arxiv.org/abs/2611.02153) (November 2026) reads the Jacobian lens in groups of four agents, at the token where each reply starts, to detect secret collusion.
- **What is left of the claim.** We have found no earlier work that does this for ordinary shared work, where assistants decide whether to act or hold back, or that compares an agent alone with an agent among others.
- **Seen when decided:** the D2 scout's results. They have no bearing on this change.
