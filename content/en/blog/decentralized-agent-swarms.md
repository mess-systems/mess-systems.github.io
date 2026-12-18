---
title: "Decentralized agent swarms: SmolSwarm-9B and Agensh 1.5"
date: 2026-12-19T01:15:00+03:00
weight: 27
description: "Technical note: the architecture of decentralized agent swarms without a central orchestrator, using SmolSwarm-9B (Hugging Face) and Agensh 1.5 (Microsoft Research) as examples, with verified measurements, a comparison, conditions for carrying the approach into coding, tool use and DevOps, and a first look at Stafford Beer's Viable System Model."
---

## The decentralized swarm pattern

Multi-agent systems often use a hierarchy with a central orchestrator that splits a task into subtasks and hands them out to subordinate agents. The alternative is a decentralized swarm: several equal agents work in parallel on top of a shared communication medium, coordinate their own steps, check each other's conclusions and assemble the final result.

This pattern is easy to examine through two open projects with different maturity and different application areas:

- [SmolSwarm-9B](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B) (Hugging Face, Apache 2.0 license): a compact 9B model and a self-distillation cycle on olympiad mathematics on top of a minimal asynchronous board and a sandbox.
- [Agensh 1.5](https://github.com/microsoft/Agensh) (Microsoft Research, MIT license, release 1.5 of 15.12.2026): a decentralized self-organizing swarm for real software engineering tasks, built on Gitea (a direct counterpart of Forgejo), Mattermost, shared context and pluggable coding agents.

Together they show the path from a minimal protocol for team interaction on compact weights to an engineering stack that scales to hundreds of parallel workers in a Git repository.

## SmolSwarm-9B: a minimal swarm protocol and self-distillation

### What the project is and where its limits are

[SmolSwarm-9B](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B) (code in [huggingface/smol-swarm](https://github.com/huggingface/smol-swarm), a detailed write-up on the [Hugging Face blog](https://huggingface.co/blog/smolswarm)) is an open 9B model based on [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), fine-tuned to work in a decentralized swarm of copies of itself without a central orchestrator.

The published weights are a narrow research release: 100% of the training set ([FineSwarms-Math](https://huggingface.co/datasets/HuggingFaceSwarms/FineSwarms-Math)) is olympiad mathematics. The model is tuned to its own harness (the shared board protocol and the [team.md](https://github.com/huggingface/smol-swarm/blob/main/evaluation/specs/team.md) instruction) and was trained with reasoning mode disabled (`enable_thinking=False`). Coding, SWE tasks, general tool use outside the math sandbox and multilingual use were neither trained nor tested on these weights.

The practical interest here is the reference architecture itself: simple asynchronous coordination of copies of a compact model, checking intermediate conclusions with code in a sandbox, and self-distillation on the team's own successful trajectories.

### A swarm without a central orchestrator, plus a sandbox

Instead of a manager and subordinates, several identical instances of `Qwen3.5-9B` (a hybrid Gated DeltaNet and full attention architecture in a 3:1 ratio) receive one task and run in parallel.

Coordination goes through a shared asynchronous message board with three primitives:

- `post` to publish a plan, an intermediate step, a counterexample or a candidate answer;
- `read` to read new entries from colleagues;
- `wait` to wait for updates on the board.

Participant behavior is set by the `team.md` team instruction and a wake-up prompt. Each agent keeps its own answer and, per the instruction, changes it only when someone points to a specific error. Every participant has access to an isolated sandbox with a shell and a Python interpreter, which turns the interaction from an exchange of textual guesses into checking derivations by running code.

### Self-distillation without a teacher model

Training uses neither a larger teacher model nor human demonstrations:

1. The base `Qwen3.5-9B` was run in teams of 4 agents on 4,703 olympiad math problems.
2. From these runs, 4,119 transcripts were selected (102.4M tokens, of which 52.6M assistant loss tokens) where the team reached the correct final answer and the agents actually interacted on the board.
3. The same `Qwen3.5-9B` was fine-tuned on these trajectories with SFT through [TRL](https://github.com/huggingface/trl) with FSDP2. A prefix-preserving chat template keeps the KV cache intact on long multi-step trajectories.

```text
+-------------------------------------------------------------------+
|                          Task + team.md                           |
+---------------------------------+---------------------------------+
                                  |
            +---------------------+---------------------+
            v                     v                     v
      +-----------+         +-----------+         +-----------+
      |  Agent 1  |         |  Agent 2  |   ...   |  Agent N  |
      | (9B copy) |         | (9B copy) |         | (9B copy) |
      +-----+-----+         +-----+-----+         +-----+-----+
            |  post / read / wait |                     |
            +---------------------+---------------------+
            |                                           |
            v                                           v
  +-------------------+                     +-----------------------+
  |    Async board    |                     | Sandbox (shell + py)  |
  +---------+---------+                     +-----------+-----------+
            |                                           |
            +---------------------+---------------------+
                                  v
            +-------------------------------------------+
            |  Answer verifier + collaboration filter   |
            |   (4,703 problems -> 4,119 transcripts)   |
            +---------------------+---------------------+
                                  v
            +-------------------------------------------+
            |   Self-distillation (SFT, TRL + FSDP2)    |
            |    updated weights for the next cycle     |
            +-------------------------------------------+
```

Inference in the reference setup runs on [vLLM](https://github.com/vllm-project/vllm) with tool calling enabled. The authors also published quantized weights [SmolSwarm-9B-GGUF](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B-GGUF) and a lightweight swarm launch client, [pi-swarm](https://github.com/huggingface/pi-swarm).

### Key SmolSwarm-9B measurements

All figures below come from the [SmolSwarm-9B model card](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B).

| Benchmark | Configuration | Result |
| :--- | :--- | :--- |
| AoPS-400 | 1 agent (same total token budget) | 65.0% |
| AoPS-400 | 4 base `Qwen3.5-9B` | 67.7% |
| AoPS-400 | 4 `SmolSwarm-9B` agents | 76.0% |
| SmallMath-600 | 4 base `Qwen3.5-9B` | 80.5% |
| SmallMath-600 | 4 `SmolSwarm-9B` agents | 85.2% |

Further observations from the authors' report:

- **Critical-path latency:** a swarm of 4 `SmolSwarm-9B` agents has roughly 2.5 times lower critical-path latency than a single agent at the same total token budget.
- **Output token savings:** 4 `SmolSwarm-9B` agents reach the accuracy of 16 base `Qwen3.5-9B` while spending 4.7 times fewer output tokens.
- **Scaling ("train small, swarm big"):** fine-tuning used only teams of 4 agents, yet the AoPS accuracy gain holds for swarms of 8 and 16 agents.
- **The effect comes from the team:** at a large budget, 1 `SmolSwarm-9B` agent scores 65.0% against 65.5% for the base `Qwen3.5-9B`, so solo solving does not get stronger.
- **Limited addressing:** only 17.5% of board messages are addressed to 1-2 specific agents; the rest stay broadcast.

## Agensh 1.5: a decentralized swarm in real software engineering

### Architecture and infrastructure stack

[Agensh](https://github.com/microsoft/Agensh) ([project page](https://aka.ms/Agensh), [release 1.5 post](https://aka.ms/Agensh-v1-5), [paper on arXiv](https://arxiv.org/abs/2609.26781), Python, MIT license) carries the idea of a decentralized swarm without a central orchestrator into software engineering tasks and scales to 1,024 agents.

Workers run asynchronously in a single loop: **gather context -> claim a subtask on their own -> act -> verify -> merge progress**. As the team grows, role specialization, peer coordination and integration pipelines emerge through self-organization.

Instead of an abstract text board, Agensh relies on familiar engineering tools:

- **Shared workspace:** Gitea for code, branches and pull requests (architecturally a direct counterpart of Forgejo).
- **Agent message bus:** Mattermost for asynchronous coordination and status exchange.
- **Shared context:** a mechanism adapted from [DeLM](https://github.com/yuzhenmao/DeLM).
- **Pluggable coding backends (single-agent harnesses):** Codex, Claude Code, Copilot CLI, Pi.

```text
+-------------------------------------------------------------------+
|                 Task repository (Gitea / Forgejo)                 |
+---------------------------------+---------------------------------+
                                  |
            +---------------------+---------------------+
            v                     v                     v
      +-----------+         +-----------+         +-----------+
      | Worker 1  |         | Worker 2  |   ...   | Worker N  |
      | (Codex /  |         | (Claude / |         |  (up to   |
      | Copilot)  |         |    Pi)    |         |   1024)   |
      +-----+-----+         +-----+-----+         +-----+-----+
            |  gather context -> claim -> act ->        |
            |  verify -> merge progress                 |
            +---------------------+---------------------+
            |                                           |
            v                                           v
  +-------------------+                     +-----------------------+
  |    Mattermost     |                     | Shared context (DeLM) |
  |   (message bus)   |                     |  + branches and PRs   |
  +-------------------+                     +-----------------------+
```

### Key results from the repository README

| Release and setup | Configuration | Result |
| :--- | :--- | :--- |
| Agensh 1.0, ProgramBench (5 hardest tasks, 6-hour budget without internet access, GPT-5.6-sol) | 1 agent vs 128 agents | Average test-pass rate rose from 19.31% to 28.78% (about +49% relative) |
| Agensh 1.0, Pandoc task (GPT-5.6-sol) | 1 vs 128 vs 1,024 agents | Test-pass rate rose from 33.89% to 50.94% (128 agents) and 55.06% (1,024 agents) |
| Agensh 1.0, Pandoc task (GPT-6.1-sol) | 1 agent vs 32 agents | Test-pass rate rose from 56.19% to 79.59% |
| Agensh 1.5, ProgramBench (fixed budget of 96 agent-hours: 1 agent x 96h vs 16 agents x 6h; Claude Opus 5.5 / Claude Code and GPT 6.1 Sol / Codex) | 1 agent (96h) vs 16 agents (6h) | The 16-agent team pushes both Pareto frontiers forward: cost-performance (token spend) and time-performance (wall-clock time) |

### Agensh 1.5 limitations

- The repository is packaged as a reproducible research harness for `ProgramBench` and `DeepSWE-Hard`. Using it as a ready production service would require separate work.
- Parallel agent work in a shared Git repository requires strict discipline around token budgets and branch and PR hygiene.

## Comparison and carrying the pattern into coding, tool use and DevOps

### SmolSwarm-9B vs Agensh 1.5

| Criterion | SmolSwarm-9B | Agensh 1.5 |
| :--- | :--- | :--- |
| Domain | Olympiad mathematics (math-only research release) | Software engineering (`ProgramBench`, `DeepSWE-Hard`) |
| Coordination | Async board (`post`, `read`, `wait`) and the `team.md` instruction | Mattermost as a chat bus, shared context based on DeLM, self-organizing roles |
| Execution environment | Isolated disposable sandbox (shell + Python) | Gitea (Forgejo counterpart) with branches and PRs, pluggable CLI agents |
| Models and training | Copies of a 9B model (`Qwen3.5-9B`) + SFT self-distillation without a teacher model | Pluggable single-agent harnesses (Codex, Claude Code, Copilot CLI, Pi) on top of external LLMs |
| Verification | Unambiguous reference answer + collaboration filter | Repository test suites, building and merging progress in Git |
| Limitations | Narrow domain, `enable_thinking=False`, low message addressing (17.5%) | Research harness, higher demands on token budget and Git hygiene |

### What carries over directly

- **A minimal asynchronous message bus.** A `post/read/wait` board or Mattermost channels fit tasks where it helps to check several hypotheses in parallel: finding the cause of an incident from logs and metrics, untangling a complex bug across several modules, comparing patch options.
- **Checking hypotheses by acting.** Running commands, tests, profilers and scripts inside an isolated environment disciplines the agents' dialogue and cuts off unfounded assumptions.
- **Two options for the compute layer.** For compact local models, several parallel copies with a shared prefix make good use of batching and the KV cache of a single `vLLM` instance. For hard engineering tasks, the same decentralized loop runs on a pool of 4-16 pluggable coding CLI agents.
- **A self-distillation cycle on your own runs.** Given a stable verifier, trajectories of successful team runs can be collected into a dataset and used to fine-tune a compact model for a specific harness and domain without depending on a proprietary teacher model.

### Engineering tasks when carrying it over

1. **A verifier instead of a reference answer.** In mathematics, correctness is checked unambiguously. In software engineering, tool use and DevOps, the verifier has to be a set of automated checks: unit and integration tests, linters, type checking, `terraform plan`, `kubectl diff`, migration dry-runs and invariant checks. With too little automated quality signal, the self-distillation filter will start selecting plausible-looking but wrong trajectories, and the share of broken PRs in the Git workflow will grow.
2. **Isolating mutable state and Git hygiene.** In a math problem the sandbox is disposable and has no side effects outside. With code or infrastructure, parallel agents compete for shared state. Each participant needs a separate working tree (its own `git worktree`, its own branch or an ephemeral container) and an explicit procedure for merging changes after the checks pass.
3. **Separating permissions, budget and action audit.** When external tools and APIs are connected, access inside the swarm has to be split into safe reads (logs, metrics, schemas, diffs) and mutating operations moved behind a separate gateway with policies and confirmation. Hard limits on token and time budget per team are needed as well. The board or chat log, together with the sandbox call log and commit history, gives a transparent trail for audit and for later selection of training data.
4. **Structuring the board or chat by role.** Since message addressing in the homogeneous `SmolSwarm-9B` swarm stays low (17.5%), applied tasks with different roles (log analysis, preparing a patch, writing a regression test, checking configuration) benefit from structured cards, threads or tags so participants duplicate less work.

In this form, the combination of `SmolSwarm-9B` principles and the `Agensh 1.5` engineering stack (Forgejo/Gitea, a chat bus, shared context and 4-16 parallel agents) fits tasks with cheap automated result checking well: finding and fixing bugs with a reproducing test, generating and validating configurations, diagnosing failures in an isolated test bench, and preparing candidate patches for later review.

## What's next: agent swarms and the Viable System Model (VSM)

Both projects solve the problem of coordination without a central orchestrator. This problem has a long-standing theory in management cybernetics, and that is where I start the next step.

### Who Stafford Beer was

[Stafford Beer](https://en.wikipedia.org/wiki/Stafford_Beer) (1926-2002) was a British management theorist and one of the founders of management cybernetics. He combined operations research, neurophysiology and organizational design. The best-known practical attempt to apply his ideas at the scale of a country was [Cybersyn](https://en.wikipedia.org/wiki/Project_Cybersyn), a system for managing the economy of Chile in the early 1970s.

### Books

- *Brain of the Firm* (1972, 2nd ed. 1981). The model is built by analogy with the human nervous system: from the reflexes of individual organs to the higher functions of the brain.
- *The Heart of Enterprise* (1979). The same model is derived strictly from first principles, without relying on the biological analogy.
- *Diagnosing the System for Organizations* (1985). A practical guide to diagnosing an organization through the VSM.

### The five VSM subsystems

- `System 1` (operations): autonomous operational units that directly create value in the external environment.
- `System 2` (coordination): standards, schedules and channels that damp oscillations and conflicts between `System 1` units.
- `System 3` (operational management and synergy), together with the sporadic audit channel `System 3*`: allocating resources and optimizing work "here and now".
- `System 4` (intelligence and development): working with the external environment, future scenarios, adaptation and innovation.
- `System 5` (policy and identity): norms, values, ethos and the balance between current operations (`System 3`) and the future (`System 4`).

![Stafford Beer's Viable System Model. Diagram: Mark Lambertz, Wikimedia Commons, CC BY-SA 4.0](/blog/vsm-stafford-beer.png)

*Diagram: [Mark Lambertz, "VSM Default Version English"](https://commons.wikimedia.org/wiki/File:VSM_Default_Version_English.png), Wikimedia Commons, license [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).*

### Why this matters for agent swarms

- **Autopoiesis.** In Beer's reading, a viable system is autopoietic: it reproduces and maintains its own organization both as a whole and at the level of each `System 1` unit. At the same time, `System 2-5` must not close in on reproducing themselves, otherwise pathological autopoiesis appears. For a swarm this is a direct question: at what point do the coordination mechanisms start serving themselves instead of the task.
- **Recursion and cybernetic isomorphism.** Each `System 1` is itself a full viable system with the same five subsystems, and this structure repeats at every level of nesting. An agent in a swarm, a team of agents and the whole engineering system are described by one and the same schema.

If we lay the two projects over this schema, some correspondences are visible right away: agents and coding workers resemble `System 1`, the `post/read/wait` board and the Mattermost channel resemble `System 2`, and the verifier and trajectory filter recall the sporadic audit of `System 3*`. Neither project has clear counterparts of `System 4` and `System 5` yet.

### Conclusion

Let's consider this note the official start of a study: how the agent approach and decentralized swarms can be implemented through the five VSM subsystems.

## Links

### SmolSwarm-9B

- [HuggingFaceSwarms/SmolSwarm-9B (model card)](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B)
- [huggingface/smol-swarm (code, training and harness)](https://github.com/huggingface/smol-swarm)
- [team.md (team board specification)](https://github.com/huggingface/smol-swarm/blob/main/evaluation/specs/team.md)
- [SmolSwarm on the Hugging Face blog](https://huggingface.co/blog/smolswarm)
- [HuggingFaceSwarms/FineSwarms-Math (dataset)](https://huggingface.co/datasets/HuggingFaceSwarms/FineSwarms-Math)
- [HuggingFaceSwarms/SmolSwarm-9B-GGUF](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B-GGUF)
- [huggingface/pi-swarm (swarm launch client)](https://github.com/huggingface/pi-swarm)
- [Qwen/Qwen3.5-9B (base model)](https://huggingface.co/Qwen/Qwen3.5-9B)
- [huggingface/trl](https://github.com/huggingface/trl)
- [vllm-project/vllm](https://github.com/vllm-project/vllm)

### Agensh 1.5

- [microsoft/Agensh (repository)](https://github.com/microsoft/Agensh)
- [Agensh project page](https://aka.ms/Agensh)
- [Agensh 1.5 release post](https://aka.ms/Agensh-v1-5)
- [Agensh paper on arXiv (2609.26781)](https://arxiv.org/abs/2609.26781)
- [yuzhenmao/DeLM (basis for the shared context mechanism)](https://github.com/yuzhenmao/DeLM)

### Stafford Beer and the VSM

- [Viable system model (Wikipedia)](https://en.wikipedia.org/wiki/Viable_system_model)
- [Stafford Beer (Wikipedia)](https://en.wikipedia.org/wiki/Stafford_Beer)
- [Project Cybersyn (Wikipedia)](https://en.wikipedia.org/wiki/Project_Cybersyn)
- [VSM diagram on Wikimedia Commons (Mark Lambertz, CC BY-SA 4.0)](https://commons.wikimedia.org/wiki/File:VSM_Default_Version_English.png)
