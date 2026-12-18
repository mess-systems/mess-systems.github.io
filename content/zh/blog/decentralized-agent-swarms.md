---
title: "去中心化智能体群：SmolSwarm-9B 与 Agensh 1.5"
date: 2026-12-19T01:15:00+03:00
weight: 27
description: "技术笔记：以 SmolSwarm-9B（Hugging Face）和 Agensh 1.5（Microsoft Research）为例，拆解没有中央编排器的去中心化智能体群架构，包括经过核实的测量数据、对比、把这种方法迁移到 coding、tool use 和 DevOps 的条件，以及对 Stafford Beer 可行系统模型的初步介绍。"
---

## 去中心化智能体群模式

多智能体系统常用带中央编排器的层级结构：编排器把任务拆成子任务，再分给下属智能体。另一种做法是去中心化的智能体群：若干平等的智能体在共享的通信环境上并行工作，自己协调步骤，互相检查结论，并汇总最终结果。

这一模式可以通过两个成熟度不同、应用领域不同的开源项目来拆解：

- [SmolSwarm-9B](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B)（Hugging Face，Apache 2.0 许可）：一个紧凑的 9B 模型，以及在奥赛数学上、基于极简异步公告板和沙箱的自蒸馏循环。
- [Agensh 1.5](https://github.com/microsoft/Agensh)（Microsoft Research，MIT 许可，1.5 版于 2026 年 12 月 15 日发布）：面向真实软件开发任务的去中心化自组织智能体群，构建在 Gitea（与 Forgejo 直接对应）、Mattermost、共享上下文和可插拔编码智能体之上。

两者合起来展示了一条路径：从紧凑权重上的极简团队交互协议，到可以在 Git 仓库中扩展到数百个并行工作者的工程栈。

## SmolSwarm-9B：极简的群协议与自蒸馏

### 项目是什么，边界在哪里

[SmolSwarm-9B](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B)（代码见 [huggingface/smol-swarm](https://github.com/huggingface/smol-swarm)，详细介绍见 [Hugging Face 博客](https://huggingface.co/blog/smolswarm)）是基于 [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) 的开源 9B 模型，经过微调，能在由自身副本组成、没有中央编排器的去中心化群中工作。

公开的权重是一个范围很窄的 research release：训练集（[FineSwarms-Math](https://huggingface.co/datasets/HuggingFaceSwarms/FineSwarms-Math)）100% 是奥赛数学。模型针对自己的 harness（共享公告板协议和 [team.md](https://github.com/huggingface/smol-swarm/blob/main/evaluation/specs/team.md) 指令）调优，训练时关闭了推理模式（`enable_thinking=False`）。coding、SWE 任务、数学沙箱之外的通用 tool use 以及多语言能力都没有在这些权重上训练或测试过。

这里真正有实用价值的是参考架构本身：紧凑模型副本之间简单的异步协调、在沙箱中用代码检查中间结论，以及基于团队自身成功轨迹的自蒸馏。

### 没有中央编排器的群与沙箱

这里没有管理者和下属，而是若干个相同的 `Qwen3.5-9B` 实例（Gated DeltaNet 与 full attention 按 3:1 混合的架构）接收同一个任务并行运行。

协调通过一个共享的异步消息公告板进行，只有三个原语：

- `post`：发布计划、中间步骤、反例或候选答案；
- `read`：读取同伴的新记录；
- `wait`：等待公告板更新。

参与者的行为由团队指令 `team.md` 和 wake-up prompt 设定。每个智能体维护自己的答案，按照指令，只有在有人指出具体错误时才修改。每个参与者都能使用带 shell 和 Python 解释器的隔离沙箱，这让交互从交换文字猜测变成通过运行代码来检验推导。

### 无需教师模型的自蒸馏

训练既不需要更大的教师模型，也不需要人工示范：

1. 让基础 `Qwen3.5-9B` 以 4 个智能体为一组，在 4703 道奥赛数学题上运行。
2. 从这些运行中筛选出 4119 份记录（1.024 亿 token，其中 5260 万为 assistant loss tokens），条件是团队得到了正确的最终答案，并且智能体确实在公告板上进行了交互。
3. 在这些轨迹上用 [TRL](https://github.com/huggingface/trl) 和 FSDP2 对同一个 `Qwen3.5-9B` 做 SFT 微调。为了在长的多步轨迹上保留 KV 缓存，使用了 prefix-preserving chat template。

```text
+-------------------------------------------------------------------+
|                          任务 + team.md                           |
+---------------------------------+---------------------------------+
                                  |
            +---------------------+---------------------+
            v                     v                     v
      +-----------+         +-----------+         +-----------+
      | 智能体 1  |         | 智能体 2  |   ...   | 智能体 N  |
      | (9B 副本) |         | (9B 副本) |         | (9B 副本) |
      +-----+-----+         +-----+-----+         +-----+-----+
            |  post / read / wait |                     |
            +---------------------+---------------------+
            |                                           |
            v                                           v
  +-------------------+                     +-----------------------+
  |    异步公告板     |                     |   沙箱 (shell + py)   |
  +---------+---------+                     +-----------+-----------+
            |                                           |
            +---------------------+---------------------+
                                  v
            +-------------------------------------------+
            |           答案验证器 + 协作过滤           |
            |        (4703 道题 -> 4119 份记录)         |
            +---------------------+---------------------+
                                  v
            +-------------------------------------------+
            |         自蒸馏 (SFT, TRL + FSDP2)         |
            |             为下一轮更新权重              |
            +-------------------------------------------+
```

参考配置中的推理运行在开启 tool calling 的 [vLLM](https://github.com/vllm-project/vllm) 上。作者还发布了量化权重 [SmolSwarm-9B-GGUF](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B-GGUF) 以及轻量级的群启动客户端 [pi-swarm](https://github.com/huggingface/pi-swarm)。

### SmolSwarm-9B 关键测量数据

以下数据均来自 [SmolSwarm-9B 模型卡](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B)。

| 基准 | 配置 | 结果 |
| :--- | :--- | :--- |
| AoPS-400 | 1 个智能体（相同的总 token 预算） | 65.0% |
| AoPS-400 | 4 个基础 `Qwen3.5-9B` | 67.7% |
| AoPS-400 | 4 个 `SmolSwarm-9B` 智能体 | 76.0% |
| SmallMath-600 | 4 个基础 `Qwen3.5-9B` | 80.5% |
| SmallMath-600 | 4 个 `SmolSwarm-9B` 智能体 | 85.2% |

作者报告中的其他观察：

- **关键路径延迟：**在相同总 token 预算下，4 个 `SmolSwarm-9B` 智能体组成的群，关键路径延迟约为单个智能体的 1/2.5。
- **节省输出 token：**4 个 `SmolSwarm-9B` 智能体达到 16 个基础 `Qwen3.5-9B` 的准确率，输出 token 少 4.7 倍。
- **扩展性（"train small, swarm big"）：**微调只用了 4 个智能体的团队，但 AoPS 上的准确率提升在 8 个和 16 个智能体的群中依然存在。
- **效果来自团队：**在大预算下，1 个 `SmolSwarm-9B` 智能体得分 65.0%，基础 `Qwen3.5-9B` 为 65.5%，也就是说单独解题并没有变强。
- **定向性有限：**公告板上只有 17.5% 的消息指向 1-2 个具体智能体，其余仍是广播。

## Agensh 1.5：真实软件开发中的去中心化智能体群

### 架构与基础设施栈

[Agensh](https://github.com/microsoft/Agensh)（[项目主页](https://aka.ms/Agensh)，[1.5 版发布文章](https://aka.ms/Agensh-v1-5)，[arXiv 论文](https://arxiv.org/abs/2609.26781)，Python，MIT 许可）把没有中央编排器的去中心化群思路带到软件工程任务中，可扩展到 1024 个智能体。

工作者按统一循环异步运行：**收集上下文 -> 自主认领子任务 -> 执行 -> 验证 -> 合并进展**。随着团队规模增长，角色分工、同伴协调和集成流水线通过自组织形成。

Agensh 不用抽象的文本公告板，而是依靠熟悉的工程工具：

- **共享工作区：**Gitea，用于存放代码、分支和 pull request（在架构上与 Forgejo 直接对应）。
- **智能体消息总线：**Mattermost，用于异步协调和交换状态。
- **共享上下文：**改编自 [DeLM](https://github.com/yuzhenmao/DeLM) 的机制。
- **可插拔编码后端（single-agent harnesses）：**Codex、Claude Code、Copilot CLI、Pi。

```text
+-------------------------------------------------------------------+
|                    任务仓库 (Gitea / Forgejo)                     |
+---------------------------------+---------------------------------+
                                  |
            +---------------------+---------------------+
            v                     v                     v
      +-----------+         +-----------+         +-----------+
      | 工作者 1  |         | 工作者 2  |   ...   | 工作者 N  |
      | (Codex /  |         | (Claude / |         |   (最多   |
      | Copilot)  |         |    Pi)    |         | 1024 个)  |
      +-----+-----+         +-----+-----+         +-----+-----+
            |  收集上下文 -> 认领 -> 执行 ->            |
            |  验证 -> 合并进展                         |
            +---------------------+---------------------+
            |                                           |
            v                                           v
  +-------------------+                     +-----------------------+
  |    Mattermost     |                     |   共享上下文 (DeLM)   |
  |    (消息总线)     |                     |    + Git 分支与 PR    |
  +-------------------+                     +-----------------------+
```

### 仓库 README 中的关键结果

| 版本与设置 | 配置 | 结果 |
| :--- | :--- | :--- |
| Agensh 1.0，ProgramBench（5 个最难任务，6 小时预算，无互联网访问，GPT-5.6-sol） | 1 个智能体 vs 128 个智能体 | 平均 test-pass rate 从 19.31% 升至 28.78%（相对提升约 49%） |
| Agensh 1.0，Pandoc 任务（GPT-5.6-sol） | 1 vs 128 vs 1024 个智能体 | test-pass rate 从 33.89% 升至 50.94%（128 个智能体）和 55.06%（1024 个智能体） |
| Agensh 1.0，Pandoc 任务（GPT-6.1-sol） | 1 个智能体 vs 32 个智能体 | test-pass rate 从 56.19% 升至 79.59% |
| Agensh 1.5，ProgramBench（固定预算 96 agent-hours：1 个智能体 x 96 小时 对比 16 个智能体 x 6 小时；Claude Opus 5.5 / Claude Code 与 GPT 6.1 Sol / Codex） | 1 个智能体（96 小时）vs 16 个智能体（6 小时） | 16 个智能体的团队同时推进两条帕累托前沿：cost-performance（按 token 消耗）和 time-performance（按实际时间） |

### Agensh 1.5 的局限

- 仓库目前是面向 `ProgramBench` 和 `DeepSWE-Hard` 的可复现研究 harness。要作为现成的生产服务使用，还需要单独开发。
- 多个智能体在共享 Git 仓库中并行工作，需要严格管理 token 预算以及分支和 PR 的规范。

## 对比，以及把模式迁移到 coding、tool use 和 DevOps

### SmolSwarm-9B 与 Agensh 1.5 对比

| 维度 | SmolSwarm-9B | Agensh 1.5 |
| :--- | :--- | :--- |
| 领域 | 奥赛数学（math-only research release） | 软件工程（`ProgramBench`、`DeepSWE-Hard`） |
| 协调方式 | 异步公告板（`post`、`read`、`wait`）和 `team.md` 指令 | Mattermost 作为聊天总线，基于 DeLM 的共享上下文，角色自组织 |
| 执行环境 | 隔离的一次性沙箱（shell + Python） | 带分支和 PR 的 Gitea（对应 Forgejo），可插拔 CLI 智能体 |
| 模型与训练 | 9B 模型（`Qwen3.5-9B`）的副本 + 无教师模型的 SFT 自蒸馏 | 基于外部 LLM 的可插拔 single-agent harnesses（Codex、Claude Code、Copilot CLI、Pi） |
| 验证 | 明确的标准答案 + 协作过滤 | 仓库测试集，在 Git 中构建并合并进展 |
| 局限 | 领域狭窄，`enable_thinking=False`，消息定向性低（17.5%） | 研究 harness，对 token 预算和 Git 规范要求更高 |

### 可以直接迁移的部分

- **极简的异步消息总线。**`post/read/wait` 公告板或 Mattermost 频道适合需要并行检验多个假设的任务：根据日志和指标查找事故原因，拆解跨多个模块的复杂 bug，比较不同补丁方案。
- **用行动检验假设。**在隔离环境中运行命令、测试、性能分析器和脚本，能约束智能体之间的对话，排除没有依据的猜测。
- **计算层的两种选择。**对紧凑的本地模型，多个共享前缀的并行副本可以充分利用单个 `vLLM` 实例的批处理和 KV 缓存。对复杂的开发任务，同样的去中心化循环可以运行在 4-16 个可插拔编码 CLI 智能体组成的池上。
- **基于自身运行的自蒸馏循环。**只要有稳定的验证器，就可以把成功团队运行的轨迹收集成数据集，针对具体 harness 和领域微调紧凑模型，而不依赖专有的教师模型。

### 迁移时的工程任务

1. **用验证器代替标准答案。**数学题的正确性可以明确判定。在软件开发、tool use 和 DevOps 中，验证器需要由一组自动检查组成：单元测试和集成测试、linter、类型检查、`terraform plan`、`kubectl diff`、迁移 dry-run 以及不变量检查。如果自动质量信号太少，自蒸馏过滤器会开始挑选看起来合理但实际错误的轨迹，Git 工作流中坏掉的 PR 比例也会上升。
2. **隔离可变状态与 Git 规范。**数学题中的沙箱是一次性的，对外没有副作用。处理代码或基础设施时，并行智能体会争夺共享状态。每个参与者都需要独立的工作树（独立的 `git worktree`、自己的分支或临时容器），并且需要明确的规则，在检查通过后合并变更。
3. **权限划分、预算与操作审计。**接入外部工具和 API 时，群内访问需要分成安全的读取（日志、指标、schema、diff）和变更操作，后者放到带策略和确认的独立网关之后。同时还需要对每个团队的 token 和时间预算设定硬性上限。公告板或聊天记录，加上沙箱调用日志和提交历史，为审计和后续筛选训练数据留下透明的痕迹。
4. **按角色组织公告板或聊天。**既然在同质的 `SmolSwarm-9B` 群中消息定向性仍然很低（17.5%），在角色不同的实际任务中（日志分析、准备补丁、编写回归测试、检查配置），引入结构化卡片、线程或标签会有帮助，让参与者少做重复工作。

这样，`SmolSwarm-9B` 的原则与 `Agensh 1.5` 的工程栈（Forgejo/Gitea、聊天总线、共享上下文和 4-16 个并行智能体）结合起来，很适合结果可以低成本自动检查的任务：用可复现测试查找并修复 bug，生成并验证配置，在隔离测试环境中诊断故障，以及准备候选补丁供后续评审。

## 下一步：智能体群与可行系统模型（VSM）

两个项目解决的都是没有中央编排器时的协调问题。这个问题在管理控制论中早有理论，我的下一步就从这里开始。

### Stafford Beer 是谁

[Stafford Beer](https://en.wikipedia.org/wiki/Stafford_Beer)（1926-2002）是英国管理理论家，管理控制论的奠基人之一。他把运筹学、神经生理学和组织设计结合在一起。把他的思想应用到国家规模的最著名实践是 [Cybersyn](https://en.wikipedia.org/wiki/Project_Cybersyn)：20 世纪 70 年代初智利的经济管理系统。

### 著作

- *Brain of the Firm*（1972，第 2 版 1981）。模型以人的神经系统为类比构建：从单个器官的反射到大脑的高级功能。
- *The Heart of Enterprise*（1979）。同一个模型严格从第一性原理推导出来，不依赖生物学类比。
- *Diagnosing the System for Organizations*（1985）。用 VSM 诊断组织的实用指南。

### VSM 的五个子系统

- `System 1`（运营）：自主的运营单元，直接在外部环境中创造价值。
- `System 2`（协调）：标准、日程和渠道，用来抑制 `System 1` 各单元之间的波动和冲突。
- `System 3`（运营管理与协同），以及抽查审计渠道 `System 3*`：分配资源，优化"此时此地"的工作。
- `System 4`（情报与发展）：面向外部环境、未来情景、适应和创新。
- `System 5`（政策与身份）：规范、价值观、精神气质，以及当前运营（`System 3`）与未来（`System 4`）之间的平衡。

![Stafford Beer 的可行系统模型（Viable System Model）。图：Mark Lambertz，Wikimedia Commons，CC BY-SA 4.0](/blog/vsm-stafford-beer.png)

*图：[Mark Lambertz，"VSM Default Version English"](https://commons.wikimedia.org/wiki/File:VSM_Default_Version_English.png)，Wikimedia Commons，许可 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。*

### 为什么这和智能体群有关

- **自创生（autopoiesis）。**按照 Beer 的理解，可行系统是自创生的：它在整体上以及在每个 `System 1` 单元的层面上复制并维持自身的组织。同时，`System 2-5` 不应封闭于复制自身，否则就会出现病态的自创生。对智能体群来说，这是一个直接的问题：协调机制从什么时候开始为自己服务，而偏离了任务本身。
- **递归与控制论同构。**每个 `System 1` 本身就是一个完整的可行系统，具有同样的五个子系统，这种结构在每一层嵌套中重复。群中的一个智能体、一个智能体团队以及整个开发系统，都可以用同一个模式描述。

如果把这两个项目放到这个模式上，一些对应关系马上就能看到：智能体和编码工作者类似 `System 1`，`post/read/wait` 公告板和 Mattermost 频道类似 `System 2`，验证器和轨迹过滤器让人想到 `System 3*` 的抽查审计。两个项目目前都还没有明确对应 `System 4` 和 `System 5` 的部分。

### 结论

就把这篇笔记当作一项研究的正式开端：如何通过 VSM 的五个子系统来实现智能体方法和去中心化智能体群。

## 链接

### SmolSwarm-9B

- [HuggingFaceSwarms/SmolSwarm-9B（模型卡）](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B)
- [huggingface/smol-swarm（代码、训练和 harness）](https://github.com/huggingface/smol-swarm)
- [team.md（团队公告板规范）](https://github.com/huggingface/smol-swarm/blob/main/evaluation/specs/team.md)
- [Hugging Face 博客中的 SmolSwarm](https://huggingface.co/blog/smolswarm)
- [HuggingFaceSwarms/FineSwarms-Math（数据集）](https://huggingface.co/datasets/HuggingFaceSwarms/FineSwarms-Math)
- [HuggingFaceSwarms/SmolSwarm-9B-GGUF](https://huggingface.co/HuggingFaceSwarms/SmolSwarm-9B-GGUF)
- [huggingface/pi-swarm（群启动客户端）](https://github.com/huggingface/pi-swarm)
- [Qwen/Qwen3.5-9B（基础模型）](https://huggingface.co/Qwen/Qwen3.5-9B)
- [huggingface/trl](https://github.com/huggingface/trl)
- [vllm-project/vllm](https://github.com/vllm-project/vllm)

### Agensh 1.5

- [microsoft/Agensh（仓库）](https://github.com/microsoft/Agensh)
- [Agensh 项目主页](https://aka.ms/Agensh)
- [Agensh 1.5 发布文章](https://aka.ms/Agensh-v1-5)
- [Agensh 的 arXiv 论文（2609.26781）](https://arxiv.org/abs/2609.26781)
- [yuzhenmao/DeLM（共享上下文机制的基础）](https://github.com/yuzhenmao/DeLM)

### Stafford Beer 与 VSM

- [Viable system model（Wikipedia）](https://en.wikipedia.org/wiki/Viable_system_model)
- [Stafford Beer（Wikipedia）](https://en.wikipedia.org/wiki/Stafford_Beer)
- [Project Cybersyn（Wikipedia）](https://en.wikipedia.org/wiki/Project_Cybersyn)
- [Wikimedia Commons 上的 VSM 图（Mark Lambertz，CC BY-SA 4.0）](https://commons.wikimedia.org/wiki/File:VSM_Default_Version_English.png)
