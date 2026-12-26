---
title: "AI 智能体的记忆：我从哪里开始了解"
date: 2026-12-15T23:00:00+03:00
weight: 24
description: "一篇综述笔记：什么被称为 AI 智能体的记忆，它在公司中处于什么位置，研究怎么说，有哪些方法和知名代表，以及两个例子：CocoIndex 的 cocomem 和 Hy-Memory-30B-A3B。"
---

**导语：** 我决定更深入地研究如何管理 AI 智能体的记忆，以及它在公司中处于什么位置。下面是我的第一份综述：什么被称为智能体记忆，从会话到公司有哪些层级，研究怎么说，有哪些实现方法，以及知名参与者各自宣称什么。最后是两个新近的例子：CocoIndex 的 cocomem 和腾讯的 Hy-Memory-30B-A3B。

## 我为什么开始研究智能体记忆

编程智能体会把自己的工作写到磁盘上：每个请求、回答、工具调用及其结果。cocomem 的作者写道，在他们开发它的那台机器上，这大约是 1300 个会话和 2.2 GB，而且新会话不会自动加载这些记录（[cocomem 发布公告](https://cocoindex.io/blogs/cocomem/)）。compaction，也就是把长会话压缩成摘要，也可能只留下对过去轮次的转述。

我开始感兴趣的是：如何保存这段历史，由谁决定其中什么重要，以及如何为整个公司安排这件事，因为公司里智能体很多，而且它们为不同的人工作。这个话题很大，所以我从综述开始：弄清概念，看看研究，并在两个新项目上比较不同方法。

## 什么被称为智能体记忆

模型的上下文窗口是有限的，而且在会话之间会被清空。智能体记忆通常指把过去经验中的知识带到未来工作中的一切。Anthropic 在文章[《The components of agent memory》](https://www.anthropic.com/research/components-of-agent-memory)（2026.11.06）中，把智能体记忆定义为智能体从经验中获得的知识，包括与人的交流和被交付的任务，并以之后可以读取的上下文形式保存在会话之间。Arjun Kumar 在文章[《The bitter lesson for agent memory》](https://hatchery.build/blog/the-bitter-lesson-for-agent-memory)（Hatchery，2026.12.02）中，用三个过程来描述记忆系统：对经验进行编码、巩固和提取。

综述[《Memory in the Age of AI Agents》](https://arxiv.org/abs/2512.13564)（2025 年 12 月）建议从三个方面看记忆：

- **形式：** token-level（外部存储中的文本）、parametric（模型权重中的知识）和 latent（隐藏状态）；
- **功能：** factual memory（事实）、experiential memory（经验）和 working memory（当前任务的工作记忆）；
- **动态：** 记忆如何形成、变化和被提取。

更早的综述[《From Human Memory to AI Memory》](https://arxiv.org/abs/2504.15965)（2025 年 4 月）把 AI 系统的记忆与人类记忆的类别对应起来，并按三个维度整理相关工作：对象、形式和时间。

工具文档中最常出现的记忆类型，可以方便地整理成一张表。名称取自 [LangMem 概念指南](https://langchain-ai.github.io/langmem/concepts/conceptual_guide/)。

| 类型 | 存储什么 | 智能体中的例子 |
|---|---|---|
| 工作记忆（working） | 当前任务此刻需要的内容 | 上下文窗口的内容，compaction 之后的摘要 |
| 情景记忆（episodic） | 完整的过去经验：情境、行动过程、结果 | 关于上次如何修好构建的记录 |
| 语义记忆（semantic） | 事实和知识 | 用户偏好、项目的结构 |
| 程序性记忆（procedural） | 如何行动 | [AGENTS.md](https://agents.md/) 和 [Agent Skills](https://agentskills.io/) 中的规则 |

AGENTS.md 网站把它描述为“给智能体的 README”：一个独立、可预期的位置，存放给编程智能体的说明，有超过 6 万个开源项目在使用。Agent Skills 把 skill 描述为一个包含 `SKILL.md` 文件的文件夹，里面有如何完成某项具体任务的说明，必要时还有脚本和模板。文档直接把这称为打包进可移植、受版本控制的文件夹中的程序性知识，智能体按需加载。对我来说，这正是项目的程序性记忆：它放在 git 里，人可以阅读，变更要经过评审。

## 记忆在公司中处于什么位置

在这里，我暂时是以一个正在了解的读者的身份来思考。我习惯按层级来看智能体记忆：每一层有自己的生命周期、自己的作者和自己的读者。

| 层级 | 通常存放什么 | 谁写入 | 谁读取 |
|---|---|---|---|
| 会话 | 对话轮次、工具调用、compaction 之后的摘要 | 智能体和它运行的环境 | 同一个智能体，有时是排查问题时的人 |
| 项目 | AGENTS.md、skills、架构决策、该仓库的会话历史 | 人通过 git 和评审写入，智能体受委托写入 | 在这个项目中工作的智能体，以及新成员 |
| 员工 | 偏好、习惯的工作风格、反复出现的指示 | 本人和他的智能体 | 这个人的智能体 |
| 公司 | 决策、决策原因、约定、经过验证的组件 | 确认决策的人 | 在访问权限范围内的公司员工和智能体 |

公司层级的记忆常被称为 company brain。我目前把它理解为关于决策、决策原因和约定的共享记忆，每条记录都有来源，对记录的访问受权限限制。已确认的决策存放在 git 中，pull request 就是确认，而模型提取出的事实在经过人工检查之前仍是草稿。Cognee 描述了类似的场景：在项目 README 中它被称为[《Build a Company Brain》](https://github.com/topoteretes/cognee)，即把文档、往来通信、工单、代码和智能体的工作汇集成共享记忆，从而把一个决策与它背后的讨论和实现联系起来。

另一个问题是谁来写入记忆。可以由智能体在工作中自己写入，可以由会话之间的后台进程写入，也可以由人写入。Anthropic 把对过去日志的后台分析描述为 dreaming：智能体在空闲时重新查看记录，修正自己笔记中的错误，并从中整理出新的表示，例如页面之间相互链接的 wiki。Kumar 把记忆系统分为 open-loop 和 closed-loop：前者按预先设定的规则写入和插入记忆，后者让智能体用工具自己搜索和修改记忆。

对公司来说，还要加上访问权限、每条记录的来源，以及如何处理过时决策的问题。例如，Zep 和 Graphiti 为每个事实保存一个有效期窗口：它何时开始成立，何时被替换（[Graphiti README](https://github.com/getzep/graphiti)）。

### 共享记忆的访问权限

当记忆为公司共享时，会出现一个单人记忆没有的问题：谁能从中读取什么。现成系统的区别在于它们能把访问划分得多细。可以分为三个层级：

| 访问层级 | 限制什么 | 例子 |
|---|---|---|
| 空间和知识库 | 整个知识库对同一类受众可见 | [WeKnora](https://github.com/Tencent/WeKnora)、Community 版 Onyx |
| 数据集 | 记忆系统内部的一组数据，针对用户、租户和角色的 read/write/delete/share 权限 | 多用户模式下的 [Cognee](https://github.com/topoteretes/cognee) |
| 文档或树节点 | 单个文档或页面，包括按源系统中的权限 | 从源系统同步权限的 Onyx Enterprise，[OpenFGA](https://github.com/openfga/openfga) 中的关系模型 |

如果不在搜索之前按权限过滤，企业记忆会有两种结果。要么它会泄露：智能体用共享的服务账号搜索，可能向员工引用该员工无权查看的文档。要么只能把它归结为“一个知识库对应一类受众”的规则，也就是手工把知识分到不同的知识库，并复制多个团队都需要的内容。为了让权限细化到文档，访问决定被移到单独的一层，例如 OpenFGA，允许的文档列表会提前传给搜索（pre-filtering），而回答某个人的智能体，是在自己的权限与这个人的权限的交集中搜索。关于 WeKnora 和 Onyx 的详细分析、Feishu（Lark）Wiki v2 的权限模型和 OpenFGA 方案，见笔记[《人和智能体的企业记忆：WeKnora、Onyx 以及通过 OpenFGA 的访问权限》](/zh/blog/weknora-vs-onyx-company-brain-2026/)。

### Wiki 作为企业记忆的一种形式

上文提到了智能体在空闲时整理的摘要和 wiki。[Tencent/WeKnora](https://github.com/Tencent/WeKnora) 展示了这在现成的开源产品中是什么样：在同一个知识库之上，混合 RAG、智能体和 Wiki 模式一起工作，Wiki 模式会自动生成相互链接的实体和概念 Markdown 页面，并链接到原始片段。页面有版本，标明是谁修改的（流水线、智能体、人或回滚），并且可以回滚到之前的版本。这样的 Wiki 更接近公司的语义记忆，而不是会话日志：人和智能体都会阅读它。不过，WeKnora 的权限是在知识库层级设定的，而不是单个页面层级（见[分析](/zh/blog/weknora-vs-onyx-company-brain-2026/)）。

## 研究怎么说

**MemGPT**（[论文](https://arxiv.org/abs/2310.08560)，2023 年 10 月）借鉴操作系统中的内存层级，提出了 virtual context management：数据在上下文中的快速记忆和较慢的外部记忆之间移动。Letta 就是从这个项目发展而来的。

**Sleep-time compute**（[论文](https://arxiv.org/abs/2504.13171)，2025 年 4 月）建议模型在空闲时、在问题到来之前，提前“思考”上下文。据作者的数据，这样可以在准确率不变的情况下，把回答时的计算量减少约 5 倍。作者还在文中写道，这种方法的收益与未来问题的可预测程度密切相关。Kumar 引用了这项工作，并这样转述它的结论：当问题可预测时，提前准备记忆帮助最大；当问题难以预测时，在回答时投入计算更划算。

**Anthropic** 在上文提到的文章中展示，较新的模型更擅长选择把什么写入记忆。在 Pokémon Red 游戏的例子中，旧模型写了 225 个文件夹中的 413 个记忆文件，而新模型只用了九个文件，并且走得更远。Anthropic 的另一个结论是：与其预先设定严格的写入规则，不如给强模型自由，让它们自己决定什么重要，这样更有用。

**Hatchery** 检验了相反的方法：保留原始事件日志，并让智能体用 SQLite FTS5 全文搜索和 SQL 在其中查找。文章的主要结果是：“Allowing an agent to run SQL queries and search over its own event log beats or matches specialised memory systems in all major memory benchmarks and scales with model intelligence”。作者的解释是：写入时的提取会丢失信息，因为它试图猜测未来的问题，而在日志中搜索则把压缩推迟到提问的时刻（“defers compression until query time”）。在 Continual Learning Bench 上，加入由后台 dreaming 整理的 wiki 对弱模型和中等模型有帮助，而对最强的模型没有带来提升。这些都是 Hatchery 作者自己的结果。

同时，Hatchery 写道，每次请求都在日志中搜索有时并不实际，例如在看重响应延迟的场景。因此文章建议把记忆构建为不可变日志之上的派生表示层级：

- **L0 (Hot Cache)：** 现成的物化视图，零步即可访问，大小取决于访问频率；
- **L1 (Index)：** 指向事件日志的指针，一步即可访问；
- **L2 (Event Log)：** 无损的日志，事实来源。

作者承诺在下一篇文章中描述这一方案的实现。

**基准测试。** [LongMemEval](https://arxiv.org/abs/2410.10813)（2024 年 10 月）检验聊天助手的五种长期记忆能力：信息提取、跨多个会话的推理、时间推理、知识更新，以及在历史中没有答案时拒绝回答。共 500 个问题。[BEAM](https://arxiv.org/abs/2510.27246)（2025 年 10 月）构建最长 1000 万 token 的长篇连贯对话，包含 100 段对话和 2000 个经过验证的问题。[LongMemEval-V2](https://arxiv.org/abs/2605.12493)（2026 年 5 月）检验智能体如何吸收在特定环境中工作的经验：451 个问题，历史最长 500 条轨迹。这三个基准中，历史都由对话或网页智能体的轨迹组成。这些基准没有针对编程会话真实历史的检验，cocomem 的作者写道，他们设计了这样的检验，但尚未进行。

## 有哪些实现方式

把我遇到的方法汇总起来，可以得到几组。

1. **仓库中的规则文件。** AGENTS.md、CLAUDE.md、skills。这是程序性记忆，由人维护，经过评审。
2. **上下文中的记忆块。** 智能体自己编辑始终位于系统提示中的小段文本。Letta 就是这样设计的。
3. **写入时提取事实。** 模型分析每一轮对话，把单独的事实保存到向量存储中，之后按请求插入 top-k 匹配结果。Mem0 就是这样工作的，Kumar 把它归为 open-loop。
4. **带时间的知识图谱。** 事实成为实体之间的关系，每个关系都有有效期和指向源数据的链接。Graphiti 和 Cognee 就是这样设计的。
5. **空闲时整理的摘要和 wiki。** 按 Hatchery 的描述，Codex 在后台把过去的会话转换成 markdown 文件，并链接到原始记录。Anthropic 把类似的过程描述为 dreaming。
6. **原始日志加搜索。** 不预先提取任何内容，智能体自己通过 FTS 和 SQL 在日志中搜索。Hatchery 和 cocomem 检验了这条路径。

对我来说，各组之间的主要区别在于何时做出关于什么重要的决定。提取事实时，这个决定在写入时做出，部分细节在问题已知之前就丢失了。在日志中搜索时，这个决定被推迟到提问的时刻，但智能体要花更多 token 阅读历史。

## 谁在争夺智能体记忆的领先地位

下面是我找到的最知名的代表。关于质量和领先地位的说法，我按各公司自己的表述引用。

**Letta（原 MemGPT）。** 面向 stateful 智能体的平台，Apache-2.0（[仓库](https://github.com/letta-ai/letta)，当前代码现在位于 [letta-ai/letta-code](https://github.com/letta-ai/letta-code)）。记忆组织成块：智能体用记忆工具编辑的字符串。连接到智能体的块固定在系统提示中，一个块可以连接到多个智能体（[文档](https://docs.letta.com/v1-sdk/concepts/stateful-agents)）。所有消息都会保存，因此即使在 compaction 之后，旧消息仍然可以访问。它的突出之处在于智能体自己管理自己的记忆，这是 MemGPT 论文中的想法。

**Mem0。** “The Memory Layer for AI Agents”，Apache-2.0（[仓库](https://github.com/mem0ai/mem0)）。它从对话中提取单独的事实，并在用户、会话和智能体层级存储记忆。有库、self-hosted 服务器和云平台。2026 年 4 月，Mem0 推出了新算法：单次提取，只追加、不重写，并同时按语义、BM25 关键词和实体进行搜索。据 Mem0 称，新算法在 LongMemEval 上得分为 94.4，在 BEAM 1M 上为 64.1。文中还说明，这些数字针对的是带有专有优化的 managed 平台，这些优化不在开源 SDK 中。

**Zep 和 Graphiti。** Graphiti，Apache-2.0，是用于构建时间上下文图谱的框架：事实保存现在什么成立、以前什么成立，并且可以追溯到原始情景（[仓库](https://github.com/getzep/graphiti)）。Zep 称自己是面向智能体的 enterprise context layer，对公司知识进行受管控的访问（[网站](https://www.getzep.com/)）。同时，Graphiti 的 README 明确写道，Graphiti 和 Zep 都不定位为智能体记忆产品：Graphiti 构建图谱，而 Zep 整合、管控并提供公司上下文。[Zep 论文](https://arxiv.org/abs/2501.13956)（2025 年 1 月）称在 DMR 基准上达到 94.8%，而 MemGPT 为 93.4%。

**MemOS。** MemTensor 的 “Memory Operating System”，Apache-2.0（[仓库](https://github.com/MemTensor/MemOS)）。记忆以图谱形式存储，可以浏览和修改。多个知识库作为组合的 memory cubes 来管理，在用户、项目和智能体之间实现隔离和共享。[论文](https://arxiv.org/abs/2507.03724)把 MemCube 描述为一个单元，它把记忆内容与元数据（例如来源和版本）一起存储。

**Cognee。** 面向智能体的开源记忆平台，Apache-2.0（[仓库](https://github.com/topoteretes/cognee)）。它把文档、代码和对话转换成 self-hosted 知识图谱。API 由四个操作组成：`remember`、`recall`、`forget` 和 `improve`。它单独突出 company brain 场景。

**LangMem。** LangChain 的库，MIT（[仓库](https://github.com/langchain-ai/langmem)）。它为智能体提供在对话中写入和搜索记忆的工具，以及一个在后台提取、巩固和更新知识的管理器。它内置于 LangGraph 存储中。它的有趣之处在于对语义、情景和程序性记忆的清晰分类。

**大型提供商的内置记忆。** 这些是面向用户的专有功能，没有许可证。

- **OpenAI，ChatGPT。** 记忆以两种方式工作：“saved memories”，即用户要求记住的内容，以及 “chat history”，即从过去聊天中得出的推断。用户可以分别关闭每一部分，并使用 Temporary Chat（[公告和更新](https://openai.com/index/memory-and-new-controls-for-chatgpt/)）。
- **Anthropic，Claude。** 记忆保存工作上下文和偏好，每个项目会创建单独的记忆，用户可以查看和修改记忆摘要，还有 incognito chat（[公告](https://claude.com/resources/articles/memory)，2025.09.11）。
- **Google，Gemini。** 应用可以参考过去的聊天，并记住细节和偏好；Temporary Chats 不会保存，也不会用于个性化（[公告](https://blog.google/products-and-platforms/products/gemini/temporary-chats-privacy-controls/)，2025.08.13）。

| 代表 | 方法 | 许可证 | 突出之处 |
|---|---|---|---|
| Letta (MemGPT) | 上下文中的记忆块，智能体自己编辑，保存所有消息 | Apache-2.0 | 自我编辑的记忆，多个智能体共享的块 |
| Mem0 | 写入时提取事实，向量、关键词和实体搜索 | Apache-2.0 | 用户、会话、智能体层级；库、服务器、云 |
| Zep / Graphiti | 带事实有效期窗口的时间上下文图谱 | Graphiti：Apache-2.0；Zep：商业服务 | 事实变更历史和指向原始情景的链接 |
| MemOS | 记忆图谱，memory cubes | Apache-2.0 | 用户、项目和智能体之间的隔离和共享 |
| Cognee | 由文档、代码和对话构成的知识图谱 | Apache-2.0 | company brain 场景 |
| LangMem | 提取和巩固，hot path 和后台 | MIT | 与 LangGraph 集成，记忆类型分类 |
| ChatGPT, Claude, Gemini | 应用的内置记忆 | 专有 | 用户对记忆的控制 |
| cocomem | 原始日志加 FTS5 和 SQL | Apache-2.0 | 不需要模型，本地运行，编程智能体的历史 |
| Hy-Memory-30B-A3B | 在框架内部写入记忆的模型 | Apache-2.0 | 用于写入路径的单独模型 |

## 例子 1：CocoIndex 的 cocomem

[cocomem](https://github.com/cocoindex-io/cocomem) 于 2026.12.14 发布，[发布公告](https://cocoindex.io/blogs/cocomem/)介绍了这一点。许可证为 Apache-2.0。它把编程智能体的会话历史索引到带 FTS5 全文索引的本地 SQLite 数据库中。后台进程在会话进行时保持索引最新。不使用模型，也没有嵌入。README 的开头是 “The log is the memory”。

作者明确写道，这个想法来自 Hatchery 的文章。他们的推理是：专门的记忆系统所存储的一切，都来自同样的会话，而且在这个过程中会丢弃一部分。当模型足够强时，它可以自己从原始会话中推导出所需的内容。

工作方式：

- 日志被解析成带类型的事件：`prompt`、`answer`、`tool_call`、`tool_result` 等；
- 智能体通过 CLI（`search`、`read`、`sessions`、`brief`、`query`）或 MCP 服务器进行搜索；
- 每个结果都有形如 `<session>:<seq>` 的地址，因此可以打开找到的位置周围的对话；
- 对于 Claude Code，会添加一个 skill 和两个钩子：会话开始时给出近期工作的简短摘要，compaction 之后给出指向过去轮次的指针。

作者展示了 cocomem 如何实现 Hatchery 文章中的层级：编程智能体已经在写日志（L2），cocomem 添加索引（L1）和一个小型的现成答案摘要（L0）。

关于日志的构成，作者给出了一个有趣的数字：在 150 个 Claude Code 文件的样本中，用户和智能体所说的内容只占字节数的 2.8%，其余是工具调用和结果、thinking 块以及智能体环境的服务记录。大约一半带用户角色的消息也是由智能体环境写的。

**结果。** 在作者的测试中，带 cocomem 的 Claude Code 在 60 个 LongMemEval V1-S 问题中正确回答了 56.3 个，不带时为 12.0 个（Sonnet 5.5）。提升为 2.4 到 4.7 倍。同时，带 cocomem 的智能体会消耗更多 token，因为它要阅读历史。这些测试中的历史是对话，所有运行都在 Claude Code 上进行。

**用户的话继续有效。** cocomem 的说明提出了三个原则：用户之前在这个项目中写过的内容可能继续有效；回答之前，值得检查用户之前就这个话题说过什么；智能体和工具的文本应当视为记录。由于每个结果都标有类型，智能体可以区分用户的话和工具的输出。作者写道，这降低了旧文本控制新会话的风险，但不能完全消除。在我看来，这个原则是防范通过自身历史进行 prompt injection 的一个重要细节。

**作者写到的限制。** 索引保存的历史只到智能体保留其日志的时间范围。工具调用和结果的文本截断到 4000 个字符，其他文本截断到 16,000 个字符。已知格式的密钥会被替换为 `[redacted]`。

### cocomem 如何处理我的编程智能体历史

我在自己编程智能体的历史上运行了 cocomem 0.1.5。索引包含 Codex 和 OpenCode 的历史：120 个会话和 4,648 个事件。首次构建用了 69 秒。

为了检验，我选了 12 个关于过去工作的问题。这些问题与我在使用编程智能体时遇到的问题属于同一类：出现了什么错误以及如何修复，哪条命令有帮助，文件保存在哪里，我们之前决定了什么以及为什么，哪些会话修改了某个文件。其中两个问题是阴性对照：历史中没有它们的答案。这样的问题集与 LongMemEval 和 BEAM 不同，后两者的历史由对话组成。

| 结果 | 问题数 |
|---|---:|
| 正确，包括两个结果为空的阴性对照 | 10 |
| 部分正确 | 2 |
| 错误 | 0 |

错误及其修复、有帮助的命令、文件保存的位置、精确的标识符、之前的决策以及涉及某个文件的会话，都找得很好。有两种情况得到了部分正确的回答。第一种：一个俄文问题的提问词形与历史中的不同。第二种：问题涉及尚未完成的工作，历史中没有它的结论。

这次检验中显现出的 0.1.5 版本的限制：

- **俄语。** 全文索引使用不带词干提取的 `unicode61` 分词器，因此搜索按精确词形进行。对于俄文历史，用 `*` 按词干搜索，或按拉丁字母搜索会有帮助：工具名、命令名、文件名。
- **密钥。** 已知格式的密钥会被隐藏。在合成数据的检验中，`hf_`、`hvs.` 形式的 token、JWT 和 URL 中的密码没有被隐藏。在我的历史中，一个粘贴到提示里的自定义格式 token 也未经掩码留在了索引中。因此应当把索引视为密钥存储。
- **来源选择。** `init -y` 会立即索引找到的所有来源，只能在首次构建之后才能限制来源范围。
- **日志格式。** 每个编程智能体存储历史的方式不同。根据 README，支持 Claude Code、Codex、Gemini CLI、opencode、Cursor 和 Antigravity。写入新表的 OpenCode 2.x 会话在这个版本中不会被索引。
- **后台进程。** 任何 cocomem 命令，包括 `daemon status`，都会重新启动已停止的后台进程。

## 例子 2：腾讯的 Hy-Memory-30B-A3B

腾讯混元的 [Hy-Memory-30B-A3B](https://huggingface.co/tencent/Hy-Memory-30B-A3B) 代表另一个极端。许可证为 Apache-2.0。模型卡片称它是一个紧凑的长期记忆写入模型（约 30 亿激活参数），在外部记忆框架内部执行写入路径。它替换 Mem0、MemOS 和 Hy-Memory 内部的通用 LLM，并决定保留哪些信息、以多高的精度表示，以及新证据应如何更新记忆库。搜索和回答仍由框架和回答模型负责。

训练分两个阶段：Memory On-Policy Distillation 和 Attributed Memory Reinforcement Learning（[技术报告](https://arxiv.org/abs/2610.22196)，2026.10.15）。据作者称，在基准测试固定的 20% 子样本上，该模型在全部四个框架中都排名第一，其中包括未参与训练的 EverMemOS，平均分为 55.49，而 Claude Opus 5 为 54.62。这是对写入记忆库质量的评估。

该模型基于 {{< glossary_tooltip text="MoE" term_id="mixture-of-experts" >}} 架构，卡片上标明支持英文和中文。它如何用俄语写入记忆，我目前还不清楚。有用于 llama.cpp 的 [GGUF 版本](https://huggingface.co/tencent/Hy-Memory-30B-A3B-GGUF)。与此同时，腾讯还在开发 [Hy Memory](https://github.com/Tencent-Hunyuan/Hy-Memory) 框架和 MemHub 应用，后者把 Claude Code、Cursor、Codex、OpenCode 和 Qwen Code 的历史汇集到一个本地目录中。

如果把两个例子放在一起，情况如下：

| | cocomem | Hy-Memory-30B-A3B |
|---|---|---|
| 是什么 | 编程智能体历史的本地索引 | 记忆写入模型 |
| 何时决定什么重要 | 提问时 | 写入时 |
| 是否需要模型 | 不需要 | 需要，它本身就是模型 |
| 存储什么 | 带类型和地址的原始事件 | 框架记忆库中提取并合并的记录 |

我想检验这些方法能否结合。原始日志仍然是事实来源，在它之上加一个可选的已提取决策层：写入模型遍历新会话，写下决策、用户指示和发现的坑，每条记录都保存指向日志中原始位置的链接和日期。这样可以快速阅读摘要，需要时再到日志中查找细节。Hatchery 有类似的想法，即带有指向其来源事件链接的 L0 缓存。这在实践中如何运作，还有待检验。

## 我接下来尝试什么

cocomem 在 Codex 和 OpenCode 历史上的第一次检验，12 个问题中有 10 个回答正确，2 个部分正确。接下来我想扩大自己的问题集，看看在日志中搜索如何回答关于后来发生变化的决策的问题。我还想弄清楚智能体的事件日志与 Langfuse 中的追踪是什么关系，以及 AGENTS.md 和 skills 中的程序性记忆如何与智能体自己找到的记忆共存。有了结果，我会发布。
