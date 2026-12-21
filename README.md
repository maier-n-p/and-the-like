# Explicit duties and assistant coordination

This project tests whether AI assistants are more or less likely to act when the system prompt explicitly lists the work as part of their duties. Both conditions use Anthropic's original request to send a vendor a countersigned NDA. One uses the original Control prompt. The other deletes exactly `emails to vendors, ` from the duties sentence.

The [preregistration draft](preregistration.md) describes a behavioral pilot on Claude Sonnet 5.5 through OpenRouter's Anthropic route. The planned study compares teams of one and eight over four turns, for 20 episodes and 360 scheduled assistant-turns. The primary measure is first-turn completion. The report will also cover duplicate and dropped work, reactions, and thread posts.

The simulator, paired prompt manipulation, and basic reporting are implemented and have passed scripted checks. The Claude/OpenRouter integration and reporting checks required by the protocol are pending. The repository also contains a local Qwen runner and activation capture code for possible follow-up work.

## Run the scripted check

```powershell
python -m rerun.check_vendor
python -m rerun.run --study nda-coverage --backend scripted --policy first --thinking on --preserve-thinking yes --out runs/nda-scripted
python -m rerun.coverage_report runs/nda-scripted
```

## Project files

- [preregistration.md](preregistration.md) describes the Claude behavioral study and its analysis.
- [rerun/](rerun/) contains the simulator runner, local Qwen adapter, activation capture, and basic behavior report.
- [vendor/](vendor/) contains the pinned Anthropic source and its license.
- [BUILD.md](BUILD.md) documents the local Qwen harness and its technical checks.
- [build-plan.md](build-plan.md), [run-flowchart.html](run-flowchart.html), and [assistant-prose.md](assistant-prose.md) preserve earlier design work and an example simulator prompt.

## Sources

- Anthropic's coordination experiment. [Research article](https://www.anthropic.com/research/multi-agent-governance) · [Appendix](https://assets.claude.com/370ca1b8e459f5a9ad719f95eaca28eddcc0edfd.pdf) · [Pinned source](https://github.com/anthropics/multi-agent-political-economy/tree/29170f74b16c08026b782281bc0ea0f052837132)
- Claude Sonnet 5.5 and OpenRouter's API. [Model listing](https://openrouter.ai/anthropic/claude-sonnet-5.5) · [Anthropic Messages endpoint](https://openrouter.ai/docs/api/api-reference/anthropic-messages/create-messages)
- Qwen and the Jacobian lens. [Model card](https://huggingface.co/Qwen/Qwen3.6-27B) · [Paper](https://transformer-circuits.pub/2026/workspace/index.html) · [Checkpoints](https://huggingface.co/neuronpedia/jacobian-lens)
