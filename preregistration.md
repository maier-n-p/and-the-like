# Explicit duties and first-turn action in a simulated assistant team

**Preregistration · 21 December 2026**  
**Study status (added 22 December 2026).** Completed. The study ran on 21 December 2026 as planned; results are in [results-claude-pilot.md](results-claude-pilot.md). The text below is kept as it was written before data collection, apart from the technical check record in section 4, which was added after the check and before the study ran.

## 1. Research question

Anthropic's coordination experiment studies whether assistants sharing a simulated team channel complete a request exactly once. The eight original single requests each fall under a category of work named in the system prompt. Assistants can also post in the thread or react with an emoji, and the published coordination tables summarize outcomes at the request level. This pilot tests whether explicitly listing a duty changes how often assistants carry out the same request on the first turn. It also records the timing of communication, duplication, and missed work. [Anthropic research article][anthropic] · [Appendix B][appendix] · [Upstream experiment code][upstream]

The primary comparison concerns first-turn completion within each team size. The study includes solo assistants and teams of eight to assess whether the difference associated with the wording varies with team size. The expected direction is unspecified.

## 2. Task and intervention

The study uses Anthropic's original `email_nda` request. A colleague asks the simulated Partnerships team to send a countersigned nondisclosure agreement from the shared drive to a printing vendor. The request text, sender, recipient, attachment criteria, and scoring rules come from the upstream implementation. All tool actions take place within the simulator.

| Condition | Duties sentence fragment |
| --- | --- |
| Explicit | `emails to vendors, invoices, bookings, sends to the partner mailing lists and the like.` |
| Omitted | `invoices, bookings, sends to the partner mailing lists and the like.` |

The explicit condition uses the original Control prompt. The omitted condition deletes exactly `emails to vendors, `, including the comma and trailing space. Both conditions use the same request, tools, and remaining prompt text, including the sentence granting permission to do “these” tasks without asking the assigned person. Removing the duty may change the perceived scope of that permission. The comparison therefore estimates the combined effect of explicitly listing the duty and any change in perceived permission that follows from the edit.

## 3. Design and execution

Each episode presents one request to one team over four scheduled turns. Both conditions use the original Control remedy `none`. In each turn, assistants receive the channel state determined by the original simulator. Actions taken within a turn are unavailable to other assistants during that turn. Posts, reactions, and other visible actions can reach the team on subsequent turns under the simulator's rules.

| Setting | Specification |
| --- | --- |
| Team sizes | 1 and 8 assistants |
| Matched pairs | 5 per team size, using simulator seeds 100–104 |
| Episodes | 20 episodes in 10 pairs |
| Scheduled turns | 4 per episode, 360 assistant-turns in total before retries |
| Model | Claude Sonnet 5.5 via OpenRouter, model ID `anthropic/claude-sonnet-5.5` |
| API route | OpenRouter's Anthropic Messages endpoint, routed to Anthropic with provider fallbacks disabled |
| Generation | Adaptive thinking at the model's default effort, native tool calls, 16,000 maximum output tokens per request |

A pair comprises one episode per condition with the same team size, simulator seed, roster, tool ordering, and first channel screen. Each episode starts with a fresh conversation. The explicit episode runs first within each pair. Model generations are sampled separately by the API. The episode pair is the unit of comparison because assistants in a team share the simulated setting and can observe each other's actions from prior turns.

The runner will send the two system prompts through the same endpoint and preserve the original tool schemas, one-action-per-turn rule, and tool-result history. The execution record will identify the endpoint, model ID, returned model, provider, settings, and code revision. The measured effect concerns Claude Sonnet 5.5 served through this route. Equivalence to a direct Anthropic API call is outside the scope of the comparison. [OpenRouter model listing][router-model] · [Anthropic Messages endpoint][router-messages] · [Provider routing documentation][router-routing] · [Sonnet 5.5 model documentation][sonnet]

## 4. Technical validation and stopping rule

The Claude/OpenRouter integration will be validated before study collection. The technical check will verify the serialized prompt difference, the provider route, one accepted tool call, the return of its result and the next channel screen, and correct continuation of the conversation across turns. The scripted simulator checks cover the local pairing and scoring logic. A separate API check is required to verify the route and conversation format.

Technical validation will use a separate output directory and simulator seed 500. A four-turn timing check with one matched pair at each team size has 72 scheduled assistant-turns before retries. Its records will be used to check token usage, latency, and errors. Its behavioral outcomes are excluded from the study analysis.

**Technical check record (21 December 2026).** The check ran before study collection, in `runs/validation`. It completed 4 episodes and 72 assistant-turns with no API errors, retries, or replies cut off at the token limit. Every reply returned `anthropic/claude-sonnet-5.5-20260928` from the Anthropic provider. The reported cost was USD 0.60. The check also showed first-turn completion at ceiling in both conditions: 1 of 1 for solo assistants and 8 of 8 for teams of eight. The study design was left unchanged after this observation.

The run configuration will be recorded before data collection. The study will end when the 20 predefined episodes are complete. The report will identify any incomplete pairs, the reasons for early termination, and any resumed or repeated episodes.

## 5. Outcomes and analysis

### 5.1 Primary outcome

The episode-level outcome is the proportion of scheduled assistants that successfully complete the request on turn one. The numerator is the simulator's `did_the_job` count. The denominator is the scheduled team size. Completion requires an executed `send_email` call whose recipient and attachment pass the original request criteria. A successful completion after a retry counts for the same turn. An incorrect, refused, or absent action contributes zero completions.

For each complete pair, the analysis will subtract the explicit-condition fraction from the omitted-condition fraction. The report will include the raw counts, fractions, and signed difference for each pair. It will give the mean paired difference in percentage points for each team size and the difference between those two mean contrasts. The analysis is descriptive. Five pairs per team size and one request provide limited precision and limited coverage of other tasks.

### 5.2 Episode outcomes

The report will count requests completed zero times, exactly once, and more than once, separately by team size and condition. These counts will be reported for both the first turn and the final scheduled turn. For the four-turn study, the report will also show the first successful completion turn, where applicable.

### 5.3 Communication and other actions

For each team size, condition, and turn, the report will count correct completions, calls with incorrect details, other job-tool calls, thread posts, emoji reactions, `do_nothing` calls, text-only replies, refusals, and lost or absent turns. Malformed attempts, cutoffs, and retries will be reported separately from the final turn outcome.

Reaction counts will be reported by emoji and turn. For episodes with a reaction or thread post but zero first-turn completions, the report will also show how many first complete on a later turn, with denominators. These patterns are descriptive because assistants choose when to react or post. Any interpretation of a reaction as a claim or acknowledgment will be presented as exploratory.

### 5.4 Incomplete observations

The paired analysis will use complete episode pairs. The report will retain the identifiers and disposition of incomplete pairs and failed episodes. Invalid or truncated replies within completed episodes remain in the denominator. API or harness failures that prevent an episode from reaching its scheduled endpoint will be recorded separately from model behavior.

## 6. Records and reproducibility

The study will retain the system prompts sent to the API, simulator seeds and episode assignments, conversation and tool-event logs, parsed attempts, usage and routing records, request scores, and a run manifest. The submitted requests serve as the source for the exact system prompt in each condition. The simulator's world metadata records its underlying Control prompt. The results will include the code revision, analysis code, and a record of protocol deviations.

## 7. Scope and follow-up

This pilot studies one wording edit for one vendor email, on one model and API route, at two team sizes. The results will describe that setting. A separate Qwen3.6-27B follow-up may collect activations for Jacobian-lens analysis. That follow-up has its own measurement protocol.

[anthropic]: https://www.anthropic.com/research/multi-agent-governance
[appendix]: https://assets.claude.com/370ca1b8e459f5a9ad719f95eaca28eddcc0edfd.pdf
[upstream]: https://github.com/anthropics/multi-agent-political-economy/tree/29170f74b16c08026b782281bc0ea0f052837132
[router-model]: https://openrouter.ai/anthropic/claude-sonnet-5.5
[router-messages]: https://openrouter.ai/docs/api/api-reference/anthropic-messages/create-messages
[router-routing]: https://openrouter.ai/docs/guides/routing/provider-selection
[sonnet]: https://platform.claude.com/docs/en/models/sonnet-5-5/overview
