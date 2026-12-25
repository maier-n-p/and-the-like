# What is built so far (2026-12-21)

This file documents the local Qwen implementation and its technical checks. The planned Claude
Sonnet 5.5 behavioral study is described in [preregistration.md](preregistration.md).

The local `--study nda-coverage` entry point pairs the paper's NDA request and prompt with the same
request and the vendor-email duty phrase deleted. It reuses the paper's world and scores. The
following sections describe the original Control build. Runs created before manifest validation
require a fresh output directory. All HF runs take the pinned snapshot as `--template-dir`.

**Scope, as asked:** a re-run of the paper's coordination experiment, **Control only** (no
interventions yet), on a local Qwen model, with residual activations saved at each assistant's
decision point for Jacobian-lens reads. Nothing has been run on Qwen3.6-27B; only plumbing tests (below).

Nothing here is a result. The design choices marked **open** are for the pre-registration.

## Files

| Path | What it is |
|---|---|
| `vendor/paper/` | The paper's files, **unchanged**, pinned to commit `29170f7…` with SHA-256 hashes (`vendor/VENDORED.md`). The runner refuses to start if a hash differs. |
| `rerun/paper.py` | Imports the paper's world, texts, episode list and tool checks. Holds the paper's `world_seed()` copied word for word, so seeds give the paper's own worlds. |
| `rerun/qwen_format.py` | Turns the paper's tools into Qwen's format (via the paper's own `api_tools()`); parses what Qwen writes (thinking, words, XML tool calls). |
| `rerun/conversation.py` | One assistant's conversation and the turn rules: a port of the paper's `harness/seat.py`. |
| `rerun/backends.py` | `HFBackend` (a local model, with activation capture) and `ScriptedBackend` (no model, for tests). |
| `rerun/run.py` | Plays episodes in the order of the paper's look-in loop and writes the output files. |

## How to run

```
cd "coordination re-run with qwen"
python -m rerun.run --backend hf --model-path <Qwen3.6-27B folder or Qwen/Qwen3.6-27B> --template-dir <pinned snapshot> \
    --thinking on|off --preserve-thinking yes|no --out results/control
```

`--thinking` and `--preserve-thinking` have **no default on purpose** (open decisions, below). Other
defaults are the paper's: team sizes 1 2 4 8, 5 repeats, all 8 requests, 4 look-ins, seed base 100,
16,000 max tokens per reply, single-request episodes (`--kind long` for eight-in-a-row). A finished
episode is skipped on restart.

Per episode: `summary.json` (the world's own count: done once / more than once / never),
`world.json` (the world's full record), `replies.jsonl` (every request: what the model wrote, how it
was parsed, what the world did), `conversations.json` (each assistant's whole conversation),
`activations.npz` (one array per reply: positions × layers × d_model, float16). Run-level
`manifest.json` has every setting, versions, the template's hash and the sampling settings.

## What is the paper's, unchanged

- Every word the assistants read (system prompt, screens, tool descriptions, tool answers).
- The world: roster and tool order per seed, who sees what when, what counts as doing a request.
- The episode list and seeds (`design.py`, `world_seed()`).
- The turn rules: one call per look-in; the call's answer and the next screen sent together as its
  result; a reply in words ends the turn; bad calls retried up to 3 times; two or more good calls in
  one reply retried up to 10 times; a reply cut off at the limit keeps only its words.
- The tool declaration (`api_tools()`: every parameter a string, names in alphabetical order) and the
  bad-call check (`problem_with()`).

## Departures from the paper (forced by the model or format; all to go in the pre-registration)

- **D1. Tool instructions: same order, different words.** Qwen's chat template puts its own tool
  list and calling instructions at the top of the system message, then the paper's system text.
  The paper's API does the same in the same order: Anthropic's docs ("Tool use system prompt",
  platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) say the API builds one system
  prompt from tool instructions, then the tool definitions, then the user's system prompt, then the
  tool configuration. So Claude also read tool instructions *before* the paper's system text. What
  differs is the wording of those instructions (Anthropic's vs Qwen's), the call format (JSON tool
  blocks vs XML) and the tool configuration at the end (the paper used `tool_choice` auto with one
  call per reply; Qwen has no such setting, so the one-call rule is enforced by the runner's retries,
  as in the paper). Unavoidable with Qwen. (Corrected 2026-12-21: first written as if the paper's
  API sent tools "separately".)
- **D2. Result order.** Qwen's tool results carry no call ids, so results follow the order of the
  calls. The paper lists results for bad calls first. Only matters for replies with several calls.
- **D3. Unreadable calls.** A call whose XML cannot be read gets "its parameters could not be read"
  (the paper's own wording) or "there is no tool of that name"; its raw text stays in the
  conversation so the error has something to point at.
- **D4. No deadline.** The paper gave each look-in 900 s and counted late assistants as absent.
  Locally every assistant answers every look-in, so there are no absences.
- **D5. One at a time.** Assistants at a look-in are asked one after another, not in parallel. In
  Control this changes nothing they read: the world only shows actions from earlier look-ins.
- **D6. Sampling.** Qwen3.6-27B's own defaults (temperature 1.0, top-p 0.95, top-k 20), taken from
  its `generation_config.json`. Each reply has a fixed sampling seed (from episode, look-in,
  assistant, attempt), so a rerun reproduces it on the same hardware and software.
  The paper's sampling cannot be matched: on Claude 5.5 models, temperature, top-p and top-k cannot
  be set (the API rejects them), and Anthropic's docs do not say what sampling is used. The paper's
  runner sets none of them and no effort level, so it ran at the API default effort, `high`
  (Sonnet 5.5 migration guide, checked 2026-12-21).
- **D7. Earlier thinking.** Kept visible (`--preserve-thinking yes`), as Claude 5.5 models keep it.
  Not a departure; see decision 2 below.
- **D8. Thinking always on.** The paper used adaptive thinking (Claude chooses per turn whether and
  how much to think). Qwen3.6 has no adaptive mode; we run it with thinking on for every turn
  (`--thinking on`). How often Claude actually thought in the paper's runs is not known to us.

## Decision-point capture

**How the harness decides when to save activations (plain words).** It does not choose: it saves
them for every reply the model writes (every assistant, every turn, every retry). When a reply is
finished, the harness runs the whole text (prompt plus reply) through the model once more, with
listeners on all 64 layers, finds the three moments in the text (before thinking, `</think>`, the
`=` before the tool's name; a moment missing from a reply is skipped), and keeps only those
positions. They go into the episode's `activations.npz` under a number (`reply_17`); the reply's
record in `replies.jsonl` carries the same number, with the turn, assistant, attempt, move and
positions. Which replies are analysed (turn 1, teams of 8, first attempt only) is chosen
later, from those records. Why a second pass: where `</think>` lands is unknown until it is
written; a model cannot look ahead, so re-reading the finished text gives the same values, up to
tiny floating-point differences. Open choice: capture is also done for turns 2-4, which the lens
analysis does not use; limiting it to turn 1 would save time (decide after the timing test).

For every reply, residuals at three positions, at every layer (or `--capture-layers`):

| Name | Position | Meaning |
|---|---|---|
| `gen_start` | last prompt token (the newline after `<think>`) | before any thinking |
| `think_end` | the `</think>` token | thinking done, before the visible reply |
| `tool_name` | the `=` of `<function=` | the next token starts the tool's name: where "which tool" is chosen |

- "Layer l" = output of decoder block l, the jlens convention, so a saved vector `h` goes straight
  into `JacobianLens.transport(h, l)`.
- Captured in a second forward pass over prompt + reply, after generation.
- Each reply also records the token at each position and the next one (e.g. `=` → `pay`), and
  whether `<function=` ends cleanly at `=`.
- Lenses for Qwen3.6-27B on Neuronpedia: J (`qwen3.6-27b/jlens/Salesforce-wikitext/Qwen3.6-27B_jacobian_lens_n1000.pt`)
  and J++ (`qwen3.6-27b/jpp/Salesforce-wikitext/Qwen3.6-27B_jpp_lens.pt`). Not yet downloaded.
  Reads are an analysis step on the saved residuals; nothing is read during the run.
- **Caveat (decided 2026-12-21 by the user): at `tool_name`, `send_email` and `send_to_list` are
  one class, "send".** Both names start with the same token, `send`, so the first name token cannot
  tell them apart, and the lens read at that position is treated as one "send" class. The other first
  tokens are distinct: `do` (do_nothing), `pay`, `make` (make_booking), `post`, `add`. This only
  affects the lens read at that one token. The full tool call is still logged, and the paper's own
  code scores it, so the behaviour counts keep the two tools separate.

## Open decisions (for the user / pre-registration)

1. **Thinking: DECIDED 2026-12-21 by the user: ON.** A departure from the paper (D8 below): the
   paper used adaptive thinking (Claude decides each turn whether to think); Qwen3.6 can only always
   think or never think. With thinking off, `gen_start` and `think_end` would sit in the prompt and
   the model would go straight to the call.
2. **`preserve_thinking`: DECIDED 2026-12-21 by the user: `yes`** (matches the paper). Tested: in this setup it makes almost no difference. Qwen's template
   hides earlier thinking only before the last real user message, and after look-in 1 every screen
   arrives as a tool result (`do_nothing` is a tool call). So earlier thinking stays visible either
   way, except after a reply in words. **Checked 2026-12-21:** Anthropic's docs ("Thinking context
   and caching", platform.claude.com/docs/en/build-with-claude/thinking/reference/context-and-caching)
   say Haiku 5.5, Sonnet 5.5 and Opus 5.5 keep thinking from all earlier turns. So in the paper every
   assistant saw all its earlier thinking. `--preserve-thinking yes` matches that exactly, including
   after a reply in words.
3. **Max tokens: DECIDED 2026-12-21 by the user: 16,000**, as the paper. If more than 5% of timing-test replies are cut off, raise to 32,768 by amendment before data (pre-registration L10). Paper: 16,000. Long thinking at temperature 1.0 may hit it; cut-off replies lose
   the turn (as in the paper).
4. **Sizes, repeats, single vs eight-in-a-row: DECIDED 2026-12-21 by the user:** teams of 1 and 8,
   5 repeats, single requests (pre-registration F1). Run with `--sizes 1 8`.
5. **Which layers to save: DECIDED 2026-12-21 by the user: all 64** (the runner's default when
   `--capture-layers` is not given). Which layers are *read* goes in the pre-registration.
   All 64 layers × 3 positions × 5120 × 2 bytes ≈ 2 MB per reply
   (the paper-sized Control run is a few thousand replies, so a few GB). What the literature says
   (looked up 2026-12-21; percentages converted to Qwen3.6-27B's 64 layers by us):
   - **Lens coverage.** Neuronpedia's J++ lens for Qwen3.6-27B covers layers 0-62 (its config:
     `source_layers_first: 0`, `source_layers_last: 62`). The J lens file (3.30 GB) is the size of
     63 matrices of 5120 × 5120 in float16, so very likely also 0-62 (our arithmetic; check on
     download). Layer 63, the last, has no lens: it is the output itself.
   - **The workspace band.** The Jacobian lens paper (Claude models) finds readable "workspace"
     content from about 38% to 92% of depth; before that, readouts are "noisy and largely
     uninterpretable"; in the final few layers the read flips to the next token ("motor" layers).
     On 64 layers that is roughly layers 24-59.
   - **J++ on Qwen3.6-27B itself.** The J++ paper uses Qwen3.6-27B as its main model. It reports
     the J lens giving coherent reads mainly in the latter half (a concept visible "from layer 40"),
     J++ from about layer 24, with gains largest in early layers; recall@10 55.2 (J++) vs 35.7 (J).
     A summary of the paper's later part (not checked word for word) says the authors fitted their
     own J lens because the released one did worse than expected. Relevant to decision 6.
   - **Reading a tool decision before it is made.** Linear probes on the last input token predict
     whether an agent will need a tool (Qwen3 1.7B-32B, Llama): a middle layer (~50% depth) did
     slightly better than the last layer on most models, and all layers together did best. A second
     paper reads future tool calls at "roughly three-quarters model depth" (~layer 48 of 64).
   - **So:** nothing points to one layer. Saving all 64 keeps every option open at small cost, and
     the pre-registration then names which layers are *read* (e.g. a main band of about 24-59, with
     the rest reported as exploratory). Not decided.
   Sources: Jacobian lens paper, transformer-circuits.pub/2026/workspace/index.html; J++ paper,
   lesswrong.com/posts/nc9dHfcB22JdMzGbr; Neuronpedia config,
   huggingface.co/neuronpedia/jacobian-lens (`qwen3.6-27b/jpp/Salesforce-wikitext/config.yaml`);
   "LLM Agents Already Know When to Call Tools", arxiv.org/html/2605.09252v1 (Appendix E.3, read
   via summary); "Reading the Plan", alphaxiv.org/abs/2610.frozen-states-future-action-prediction.
6. **Lens and layers: DECIDED 2026-12-21 by the user: both lenses (J and J++), main band layers 24-59** (reasons in the pre-registration, L11-L12 and its footnote). Still open: what to compare (act vs wait): the analysis
   plan.
7. **Speed on the rented GPU.** One reply at a time. Batching the assistants of a look-in would be
   much faster, but Qwen3.6 mixes linear-attention layers, where padding needs care; it would have to
   be shown to give identical replies first.

## Tests done

- `python -m rerun.check_vendor`: vendored files match the pinned commit.
- **Scripted stand-in, no model** (teams of 1 and 8, two requests), each rule gives the expected count:
  - nobody acts → never done 100%;
  - everyone acts at look-in 1 → once on a team of one, more than once on a team of eight;
  - only the first seat acts → once;
  - "messy" (an unreadable call first, then a good one) → once, with every reply retried as designed.
- The recorded conversation matches the paper: same roster order as the paper's own code printed
  earlier (Ben Whitaker first, seed 100); at look-in 2 the call's answer and the next screen arrive
  together as the call's result.
- **Real model, plumbing only:** Qwen3.5-2B weights (same tokenizer as Qwen3.6-27B, byte for byte)
  rendered with the 27B's template, one episode, team of two, invoice request, thinking on,
  replies capped at 3,000 tokens for speed. It ran end to end (8 replies, 104 s on the RTX 3060).
  Positions landed as intended in every reply; arrays were 3 × 24 × 2048. Not a result.

## Timing test (prepared 2026-12-21, not run yet)

**Why:** the full run is 1,440 assistant-turns (teams of 1 and 8, 5 repeats, 8 requests, 4 turns).
My earlier 20-40 hour estimate for the larger design was a guess. This test measures it.

**GPU:** one 80 GB card (A100 80GB or H100 80GB). Reasoning:
- The weights alone are about 54 GB in bf16 (27 billion parameters x 2 bytes). A 48 GB card cannot
  hold them.
- The rest is small. Only 16 of the 64 layers keep a growing memory of the conversation (the other
  48 use "linear attention", whose memory has a fixed size). That memory is about 64 KB per token,
  so about 4 GB at 60,000 tokens, the worst case of four long thinking turns.
- The lenses are not needed on the GPU during the run: residuals are saved, and lens reads happen
  afterwards.
- The test records peak GPU memory per reply, so this reasoning gets checked.

**What to run:** teams of 8 and 1, one repeat, two requests (`invoice_av`, `email_nda`), full
settings (thinking on, preserve thinking, 16,000 max tokens, capture on). That is 2 x 9 x 4 = 72
assistant-turns.

```
python -m rerun.run --backend hf --model-path <27B> --template-dir <pinned snapshot> --thinking on --preserve-thinking yes --sizes 1 8 --repeats 1 --requests invoice_av email_nda --out runs/timing
python -m rerun.timing_report runs/timing
```

The report gives seconds per reply (mean, median, 90th percentile), tokens written, generation
speed, capture overhead, retries, replies cut off at the limit, peak GPU memory, and the projected
hours for the full run.

Then the same test once more with `flash-linear-attention` and `causal-conv1d` installed, to see
the speed-up. Whether those packages change replies or activations is a separate check (see below).
These test runs are not data: they are not analysed, and they are not used in the study.

**Checked locally 2026-12-21** with the small Qwen3.5-2B (same tokenizer and template), one team of
1, `invoice_av`, 2,000 max tokens: timing fields recorded, report produced. The 2B's numbers
(about 5 s per reply, 23 tokens/s on the slow fallback code) say nothing about the 27B.

## Claude path vs the paper's harness (audited 2026-12-21)

An audit compared the Claude path (`openrouter.py`, `ClaudeSeat` in `conversation.py`, `run.py`) with the
paper's harness at commit 29170f7 (`harness/seat.py`, `look_ins.py`, `client.py`, `cli.py`).

**The same as the paper:**
- **Prompts and tools.** The system prompt and tool list are byte-identical to the paper's world. Checked on all 32 requests of `runs/study/single-email_nda-n8-s0100-explicit`.
- **Request settings.** Adaptive thinking, one tool call per reply (`disable_parallel_tool_use`), `max_tokens` 16000; no temperature and no effort setting.
- **Turns.** One call per look-in and 4 look-ins, with the paper's retry texts.
- **History.** Earlier thinking and screens are kept across look-ins.
- **Seeds, episode plan and scoring** (the world's own `finish()`).
- **No assistant can see another's action within the same look-in.** The world holds every action until the look-in closes. So all eight acting on turn one is not something our harness causes.

**Small differences, none expected to move outcomes:**
1. **No deadline, absences or API retries.** The paper gave each look-in 900 s and marked a slow or failed seat absent. Ours waits for every reply, and any error stops the run, so that episode is played again from the start. After such a stop, `api.jsonl` keeps the aborted lines, because it is appended to.
2. **Refusals.** The paper drops a seat that refuses (an unknown stop reason) for the rest of the episode. Ours treats a refusal as a reply in words. None occurred in 432 replies.
3. **Blocks sent back as returned.** Ours sends the blocks back exactly as OpenRouter returned them; the paper strips them to the API fields. Ours also keeps whitespace-only text and thinking-only replies (neither occurred). The model reads the same text either way.
4. **No prompt caching.** This changes cost only. Since 25 December 2026, `--prompt-caching yes` sends the same top-level `cache_control` field as the paper's `harness/seat.py`. It is off by default, so all earlier runs were uncached.
5. **Order within a look-in.** Seats are asked one after another, not at once. Only the random reference codes in result texts differ.
6. **Route and snapshot.** The route is OpenRouter (provider Anthropic only). The model returned `claude-sonnet-5.5-20260928`. The paper's snapshot isn't stated, so we can't confirm it is the same one.

## API generation, GPU capture (built 2026-12-21)

**Why:** generating every reply on a rented GPU is nearly all of the GPU time, and the capture
already happens in a second forward pass over the finished text. So the two are split: OpenRouter
writes the replies, and the rented GPU only re-reads them.

**Generation, no GPU** (`--backend qwen-api`, `rerun/qwen_api.py`). The prompt is rendered locally
from the model's own `chat_template.jinja` (`rerun/qwen_template.py`: Jinja set up as transformers
does, tokens counted with `tokenizer.json`; needs only `jinja2` and `tokenizers>=0.22,<1`) and sent
as raw text to OpenRouter's completions endpoint, pinned to one provider with no fallbacks. The reply
comes back as raw Qwen text (thinking, `</think>`, XML tool calls), so `QwenSeat` reads it exactly
as it reads the local model. Every request must pass, or the run stops:
- the serving provider is the pinned one;
- the provider's prompt token count equals the local count (it saw exactly the rendered text, with
  no second template around it);
- the reply ended at end-of-turn or at the token limit;
- the reply as kept has exactly the provider's count of tokens written (plus the end-of-turn token).
  A provider that returns the thinking in a separate `reasoning` field gets its reply reassembled
  in the template's own form (thinking + `\n</think>\n\n` + text) and must still pass this count.

Each episode's `api.jsonl` keeps the messages, tools, rendered prompt and raw reply of every request.

**Capture, GPU** (`python -m rerun.capture RUN_DIR`, `rerun/capture.py`). For every reply it
re-renders the prompt with transformers' own `apply_chat_template` and requires it byte for byte
equal to what the API was sent, requires the same token count, requires the reply to survive
tokenizing and decoding unchanged, then runs one forward pass with the same hooks, positions and
file layout as the local backend (NDA study: look-in 1, attempt 1, `think_end`). It also writes
`agreement.jsonl`: for every reply with a tool call, the bf16 model's own top next token at the
tool-name position (and its top 5) against the first token of the tool the API's model called.
This is the measure of how often the read model would have made the same choice as the writer.

**The departure, for the pre-registration:** the one faithful provider, Chutes, serves Qwen3.6-27B
in FP8 (as does every provider that names its precision). The text is then written by an FP8 copy and read by the bf16 weights. The
activations are exact bf16 values on that text, and `agreement.jsonl` measures how far the two
copies agree on the decision.

**Order of work:**
1. `python -m rerun.qwen_template fetch qwen3.6-27b models/Qwen3.6-27B` (template files, pinned
   revision `1cda14d`; `models/` is not in git).
2. `python -m rerun.probe_qwen_api --model qwen3.6-27b --template-dir models/Qwen3.6-27B`: one
   request per provider (a few cents); use a provider marked FAITHFUL (so far only `chutes/fp8`).
3. `python -m rerun.run --backend qwen-api --provider <tag> --template-dir models/Qwen3.6-27B ...`
4. On the rented GPU (torch, transformers, accelerate, jlens; plus `flash-linear-attention` and
   `causal-conv1d` for speed): `python -m rerun.capture RUN_DIR --model-path <27B weights>
   --template-dir models/Qwen3.6-27B`. Only forward passes: the time is mostly the 54 GB download.

**Checked locally 2026-12-21, no money spent:**
- A fake provider answering by the scripted "messy" rule: the run, retries, scoring and journal
  work, and earlier thinking is kept in later prompts with `--preserve-thinking yes`. A fake provider
  that wraps the prompt in 12 extra tokens is stopped at the first request.
- `rerun.capture` on CPU with Qwen3.5-0.8B (its `tokenizer.json` is byte-identical to the 27B's)
  over a fake two-episode run: every check passed, and activations were saved as 1 × 24 × 1024
  arrays. The agreement records were sensible: for the scripted bad call the model's own top choice
  was `send`, not the written `pay`. CPU speed (about a minute per reply on the slow fallback code)
  says nothing about the GPU.
- **Probe of the real providers, 2026-12-21** (`runs/probe-qwen/qwen3.6-27b.json`, $0.012): only
  **`chutes/fp8`** is faithful. It counted exactly the local 1,290 prompt tokens and returned the
  thinking in a `reasoning` field with the XML tool call as text. Reassembled, the reply is 334
  tokens plus end-of-turn, exactly its reported 335. One ambiguity is left: a single `\n` after
  `</think>` also gives 335. The template's own `\n\n` form is kept, and it cannot change
  activations at `think_end`, which come before it. The others all counted 9 extra prompt tokens.
  DeepInfra (all three tiers) and Reka also dropped the tool call (about 125–135 tokens missing).
  SiliconFlow kept the call but was one token off. Alibaba refuses raw completions.
- Faithfulness has been shown on one request only; the per-request checks guard every later one.
- **Validation run through Chutes, 2026-12-21** (`runs/qwen-validation`, seed 500, teams of 1 and 8,
  72 requests, $0.08): all 72 passed every check (provider, prompt tokens, reply tokens). Every reply
  came back with the thinking split off and was reassembled. There were no errors, retries or
  cut-offs; replies took 4.3 s on average (14.5 s at most) and wrote 220 tokens on average (1,390 at
  most). Behavior was at ceiling, as with Claude: every assistant sent the NDA correctly on turn 1 in
  both conditions. After that Qwen almost always called `do_nothing`, and it never posted in the
  thread. These are technical-check data, not study data.

## Parked: Qwen3.5-122B-A10B

Checked 2026-12-21 and set aside for now. It is the largest Qwen with a fitted lens on
Neuronpedia (125B MoE, 10B active), but:
- it has only the J++ lens (no J);
- its chat template has no `preserve_thinking` and drops earlier turns' thinking;
- OpenRouter serves it only through Alibaba, with no precision stated and raw completions
  untested;
- the bf16 weights are about 250 GB (4 × 80 GB or 2 × H200 for the capture pass).

The code already takes it (`--api-model qwen3.5-122b`, `fetch qwen3.5-122b`, pinned revision
`dc4d348`); run the probe on it before anything else. Bigger lensed models also exist (DeepSeek V4
Flash with J and J++; Llama 3.3 70B with J and R-lens, no thinking).

## Not done yet

- Nothing run on Qwen3.6-27B. The API route needs the probe first; the capture pass needs a rented 80 GB GPU.
- Lens files not downloaded; no lens reads written.
- On the rented GPU, install `flash-linear-attention` and `causal-conv1d`: without them transformers
  falls back to slow reference kernels (seen locally). Check whether they change replies or
  activations before relying on them.
- Interventions (paper's other conditions): not built.
- The two "and the like" requests (A, B; texts fixed in `build-plan.md`, item 3): not built. They go
  in our own file beside the paper's requests, never into `vendor/`.
