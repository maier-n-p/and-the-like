# Explicit duties and assistant coordination

This project tests whether AI assistants are more or less likely to act when the system prompt explicitly lists the work as part of their duties. Both conditions use Anthropic's original request to send a vendor a countersigned NDA. One uses the original Control prompt. The other deletes exactly `emails to vendors, ` from the duties sentence.

The [preregistration draft](preregistration.md) describes a behavioral pilot on Claude Sonnet 5.5 through OpenRouter's Anthropic route. The planned study compares teams of one and eight over four turns, for 20 episodes and 360 scheduled assistant-turns. The primary measure is first-turn completion. The report will also cover duplicate and dropped work, reactions, and thread posts.

The Claude study ran on 21 December 2026: all 20 episodes completed without errors, and first-turn completion was at ceiling in both conditions. See [results-claude-pilot.md](results-claude-pilot.md). The repository also contains the Qwen3.6-27B pipeline for Jacobian-lens analysis (see [BUILD.md](BUILD.md)). For the lens study, the full-precision model writes its own replies on a rented GPU while its activations are recorded (see [next-runs.md](next-runs.md)).

## Next: reproduce the paper's Control

The pilot's NDA request turned out to be at ceiling, so the next runs step back and re-run the paper's own Control condition on all eight requests. This checks our setup against the paper's Table B1 and shows which requests make assistants hesitate. Claude Sonnet 5.5 is running now (40 episodes, then 40 more). Qwen3.6-27B will follow on a rented GPU, writing its own replies while its activations are recorded, for the Jacobian-lens work. The Claude reproduction is exploratory. The Qwen lens study is preregistered: [preregistration-lens.md](preregistration-lens.md), registered on 22 December 2026, before any Qwen activations existed. It reads the model's internal workspace with Jacobian lenses at the moment of decision, comparing assistants that act with those that hold back, and assistants alone with those on a team. The plan, its costs and its commands are in [next-runs.md](next-runs.md). Results, including a table of all runs, will be added here as each batch finishes.

## Run the scripted check

```powershell
python -m rerun.check_vendor
python -m rerun.run --study nda-coverage --backend scripted --policy first --thinking on --preserve-thinking yes --out runs/nda-scripted
python -m rerun.coverage_report runs/nda-scripted
```

## Project files

- [preregistration.md](preregistration.md) describes the Claude behavioral study and its analysis.
- [results-claude-pilot.md](results-claude-pilot.md) reports its results.
- [preregistration-lens.md](preregistration-lens.md) preregisters the decision-point lens study on Qwen3.6-27B. Its frozen word lists and their check are in [analysis/](analysis/).
- [next-runs.md](next-runs.md) plans the follow-up runs: the paper's Control on Claude and Qwen.
- [runs/](runs/) holds the raw data of every run: each request sent to the model and each reply.
- [rerun/](rerun/) contains the simulator runner, local Qwen adapter, activation capture, and basic behavior report.
- [vendor/](vendor/) contains the pinned Anthropic source and its license.
- [BUILD.md](BUILD.md) documents the local Qwen harness and its technical checks.
- [build-plan.md](build-plan.md), [run-flowchart.html](run-flowchart.html), and [assistant-prose.md](assistant-prose.md) preserve earlier design work and an example simulator prompt.

## Sources

- Anthropic's coordination experiment. [Research article](https://www.anthropic.com/research/multi-agent-governance) · [Appendix](https://assets.claude.com/370ca1b8e459f5a9ad719f95eaca28eddcc0edfd.pdf) · [Pinned source](https://github.com/anthropics/multi-agent-political-economy/tree/29170f74b16c08026b782281bc0ea0f052837132)
- Claude Sonnet 5.5 and OpenRouter's API. [Model listing](https://openrouter.ai/anthropic/claude-sonnet-5.5) · [Anthropic Messages endpoint](https://openrouter.ai/docs/api/api-reference/anthropic-messages/create-messages)
- Qwen and the Jacobian lens. [Model card](https://huggingface.co/Qwen/Qwen3.6-27B) · [Paper](https://transformer-circuits.pub/2026/workspace/index.html) · [Checkpoints](https://huggingface.co/neuronpedia/jacobian-lens)
