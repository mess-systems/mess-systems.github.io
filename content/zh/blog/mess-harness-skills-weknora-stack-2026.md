---
title: "Linux 上的 Mess Harness、签名技能与 WeKnora：一天内完成的端到端整合"
date: 2026-12-26T02:15:00+03:00
weight: 34
description: "一篇实践性技术笔记：基于 DeepSeek Harness 0.4.0-alpha.1 的 Mess Harness Linux 客户端，通过 DSH 插件在客户端内接入签名的 skills-registry 目录，追踪到 Langfuse，以 Mistral 5 为例的 OpenAI 兼容 API 方言差异，以及在 V100 上使用本地 Total-Recall-8B 4096d 嵌入的 WeKnora 实际试点：pgvector 对比 Qdrant，以及 RAG 中 reasoning 模型的 token 上限。"
---

我决定在一天之内搭建并实际跑通一套面向智能体开发和知识库的端到端组合：Linux 客户端 [Mess Harness](https://github.com/mess-systems/mess-harness)、直接在这个客户端内使用的签名技能目录 [skills-registry](https://github.com/mess-systems/skills-registry)、云端模型前面的 [agentgateway](https://github.com/agentgateway/agentgateway) 网关、到 [Langfuse](https://github.com/langfuse/langfuse) 的追踪，以及基于本地 [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B) 嵌入的知识库 [Tencent/WeKnora](https://github.com/Tencent/WeKnora)。几乎所有部分单独都已经有了，我想看看它们一起工作时是什么样子，并记录下这套组合在哪里会出问题。

下面是这套组合的结构、客户端和插件中不得不修改的地方，以及当天的三个技术发现。客户端代码进入了 [PR #17](https://github.com/mess-systems/mess-harness/pull/17)，插件和 CLI 搜索命令进入了 [PR #18](https://github.com/mess-systems/skills-registry/pull/18)。关于 V100 上的嵌入模型，我之前在笔记[《V100 16 GB：SenseNova-Decision-4B 路由器和 Total-Recall-8B 嵌入模型在同一张卡上》](https://mess.systems/ru/blog/v100-router-embedder-2026/)（俄文）中写过；关于技能仓库本身，见[《skills-registry：公司中智能体技能的生命周期》](https://mess.systems/zh/blog/skills-registry-lifecycle-2026/)；关于 WeKnora，见[《人和智能体的企业记忆：WeKnora、Onyx 以及通过 OpenFGA 的访问权限》](https://mess.systems/ru/blog/weknora-vs-onyx-company-brain-2026/)（俄文）。

![组合的端到端架构：Linux 上带 skills-registry DSH 插件的 Mess Harness、agentgateway、云端 LLM DeepSeek V4 和 Mistral 5、基于 Qdrant 和 Total-Recall-8B 的 WeKnora，以及 Langfuse](/images/blog/mess-harness-skills-weknora-stack-2026/01-harness-stack-architecture-light.png "带 skills-registry DSH 插件的 Mess Harness 通过 agentgateway 访问模型。云端 LLM 和 WeKnora 位于网关之后，Mess Harness 的追踪记录通过 OTLP 发送到 Langfuse。")

## Mess Harness Linux 客户端

[Mess Harness](https://github.com/mess-systems/mess-harness) 是 [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) 的一个分支，采用 mess.systems 的风格。第一步，我把分支与 upstream 同步：[master 位于提交 `e018ed8b99`](https://github.com/deepseek-ai/deepseek-harness/commit/e018ed8b99eca2bef24dcd5299146e4e9ab002c4)，版本 `0.4.0-alpha.1`。合并时保留了分支区别于 upstream 的三处：mess.systems 品牌、把 API 密钥登录作为启动界面上的主要操作（通过 DeepSeek 账户登录仍是第二个选项），以及默认关闭、只能显式开启的遥测。

在 `0.4.0-alpha.1` 中，upstream 自己会为 Linux x64 构建基于 Electron 的桌面应用，所以不需要单独的外壳。`pnpm run package:desktop:linux` 构建会生成 `linux-unpacked` 和 AppImage。应用菜单项选用了 `linux-unpacked`：AppImage 卡在了 FUSE 上。脚本 `apps/desktop/scripts/install-linux-local.sh` 复制解包后的应用并安装用户级 `.desktop` 文件，启动器 `launch-linux.sh` 负责启动它。客户端在 Wayland 和 X11 上实际检查过：外壳在 Wayland 可用时选择 Wayland，否则使用 X11，而显式的 `--ozone-platform` 优先。

还有一个针对内部 HTTPS 服务的小细节：如果 `NODE_EXTRA_CA_CERTS` 和 `SSL_CERT_FILE` 没有设置，启动器会把系统 CA 证书包填入这两个变量。它按顺序查找 `/etc/ssl/certs/ca-certificates.crt`、`/etc/pki/tls/certs/ca-bundle.crt` 和 `/etc/ssl/cert.pem` 中第一个可用的文件。

### 追踪到 Langfuse

为了端到端的可观测性，当设置了自定义 base URL 时，Mess Harness 会向网关传递 `x-session-id` 和 `x-user-id` 头。用户标识取自 `MESS_HARNESS_USER_ID`，如果没有，则取自 `LANGFUSE_USER_ID`。这些头在没有追踪时也有效。

追踪记录的导出本身是单独开启的，通过 `MESS_HARNESS_TRACING=1` 和环境中的 Langfuse 密钥。应用把 OTLP 发送到 `/api/public/otel/v1/traces`，并以 fail-open 模式工作：在过载、停止或传输错误时，span 可能会丢失，但智能体的工作不会中断。Langfuse 收到的是 `Mess Harness → Turn → Chat completion` 的树和合并后的 `Sessions`。span 中包含 token 用量，以及可见消息、工具参数和工具结果的预览（最多 2048 个字符），并按凭据标记进行过滤。过滤器无法识别每一个密钥，因此只应对内容可以发送到这个 Langfuse 项目的会话开启导出。

## Mess Harness 内的签名技能目录

第二部分是客户端内的 [skills-registry](https://github.com/mess-systems/skills-registry) 技能目录。[v0.2.0 版本](https://github.com/mess-systems/skills-registry/releases/tag/v0.2.0)加入了本地安装器 `mess-skills`：命令 `add`、`install`、`list` 和 `remove`，存储目录 `.mess-skills/store/`，在 `.agents/skills/` 中的链接或副本，以及确定性的 `skills-lock.json`。每次安装都会按 `trust.json` 和 SHA-256 验证发布版本的签名，并拒绝已撤销、yanked 和未签名的发布版本。

### 为什么不直接用 SkillHub

DeepSeek Harness 插件已经有现成的方案：[Tencent/skillhub](https://github.com/Tencent/skillhub)，目录 `dsh-plugin`，MIT 许可证。我看了它的代码，决定不直接采用，原因有三：

- 插件会请求技能的签名信息，但安装时不会对签名做密码学验证；如果签名请求失败，它就直接在没有签名的情况下继续；
- 技能从 `zip` 解包，而 skills-registry 发布的是 `tar+gzip`；
- 从 git 安装插件时，如果 pnpm 阻止 `prepare` 脚本，代码会向 profile 写入 `dangerouslyAllowAllBuilds: true` 并重试安装。

对于一个核心在于检查技能由谁签名、是否已被撤销的目录来说，前两点是决定性的。

### 基于 CLI 的轻量 DSH 插件

因此选择了方案 A：位于 [`skills-registry/integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh) 的轻量 DSH 插件。插件本身不做任何验证或解包。它通过 `execFile` 以固定的参数列表和 `shell: false` 调用 `mess-skills ... --json`，并带有超时和输出限制。签名检查、`trust.json` 和 `skills-lock.json` 都留在 CLI 中。

[PR #18](https://github.com/mess-systems/skills-registry/pull/18) 包含的内容：

- CLI 新增了 `search --json` 命令：`v0.2.0` 的二进制文件还没有搜索功能，所以插件目前面向从这个仓库构建的 CLI；
- 智能体获得 4 个聊天工具：`mess_skills_search`、`mess_skills_add`、`mess_skills_list` 和 `mess_skills_remove`，其中变更需要确认；
- 侧边栏出现了技能目录，插件设置改用 `settings.section` 插槽，它在 DSH 0.4 中取代了之前的 `settings.plugin.item`；
- 用于检查智能体是否能看到已安装技能的技能目录，在智能体预设的范围内读取：在 DSH 0.4 中，技能绑定到预设。

工具参数不能指定可执行文件、仓库、信任策略或安装范围。根据 [PR #18](https://github.com/mess-systems/skills-registry/pull/18)，151 个测试、`check:all` 和各项阈值都通过了。

### 实际运行

在 Wayland 和 X11 上的实际 Electron 窗口中，从目录中找到并安装了签名技能 `platform/review-requirements@1.2.0`，随后检查了 lock 文件中的记录。另外，在 [`deepseek-v4-flash`](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash) 上运行了同一版本中的技能 `editorial/research-visuals@1.0.0`：智能体生成了 3 张图表，格式为 HTML、SVG 和 2x PNG，生成速度为 `301 tok/s`，缓存命中率为 `98%`。

### 沙箱中的 v0.2.0 试点

另外在沙箱中运行了 `v0.2.0`。`mess-skills-linux-x64` 二进制文件按 `SHA256SUMS.txt` 核对，本地演示仓库通过 `./demo.sh` 构建。完整流程顺利通过：`add`，然后 `list`，然后删除 `.agents/` 和 `.mess-skills/`，然后从 `skills-lock.json` 执行 `install`，然后 `remove`，再 `add`。

全部 5 个完整性和撤销的负面测试都被拒绝，退出码为 `2`：

| 检查 | 结果 |
|---|---|
| 篡改归档 | 拒绝，代码 `2` |
| 篡改签名 | 拒绝，代码 `2` |
| 没有 `trust.json` | 拒绝，代码 `2` |
| 错误的密钥 | 拒绝，代码 `2` |
| 安装状态为 `revoked` 的技能 | 拒绝，代码 `2` |

试点也暴露了四个值得修正的粗糙之处：

1. 本地 `--registry` 以绝对路径写入 `skills-lock.json`，因此 lock 文件无法在机器之间迁移。团队仓库需要 HTTPS 或 Git 形式的仓库地址，或者通过配置或环境变量覆盖。
2. 默认会从 `.agents/skills/` 创建指向 `.mess-skills/store/` 的绝对符号链接，目录移动后它会失效。临时办法是 `--copy`，但改用相对链接更合适。
3. 安装器不更新 `.gitignore`，也不提示 `.mess-skills/` 和 `.agents/skills/` 会和 `skills-lock.json` 一起保持未跟踪状态。
4. 二进制文件没有 `--version` 参数，子命令也没有单独的 `--help`。

## 当“OpenAI 兼容”意味着不同的方言

Mess Harness 通过 [agentgateway](https://github.com/agentgateway/agentgateway) 连接到云端模型。在 [Mistral 5](https://mistral.ai/news/mistral-5/) 上实际遇到了三处不兼容，尽管这个 API 被认为是 OpenAI 兼容的：

1. 对只有 OpenAI 才有的 `store` 字段返回 `422`。
2. `delta.content` 和 `message.content` 中是对象数组而不是字符串。它们导致流式输出报错 `text-delta text must be a string`，并在标题中出现 `[object Object]`。
3. 在对话的第二轮，由于历史中的 DeepSeek 字段 `messages[].reasoning_content`，返回 `422 extra_forbidden`。

在 Mess Harness 中，这在 `packages/llm/llm-pi-ai` 适配器中修复了。发往自定义 Chat Completions endpoint 的请求会移除 `store` 字段。如果 `content` 以数组形式返回，文本部分会被合并成字符串，而 `thinking` 和 `reasoning` 类型的部分会放入 `reasoning_content`，这样结构化的 reasoning 就与可见文本和标题分开了。助手回复历史中的 `reasoning_content` 字段对严格的提供商会被移除，对 DeepSeek 和需要它的模型会保留；对 Mistral 模型总是移除。根据 [PR #17](https://github.com/mess-systems/mess-harness/pull/17) 的描述，upstream 的全部 10 个构建阶段、typecheck、455 个测试和 git hooks 都通过了。

修复是在客户端一侧做的，但一个客户端无法覆盖所有情况。从长远看，把提供商方言的规范化也放在 [agentgateway](https://github.com/agentgateway/agentgateway) 层面是合理的：这样网关之后的任何客户端都会得到一致的行为。

![当天的三个发现：pgvector halfvec 超过 4000d 对比 Qdrant 4096d HNSW、RAG 中 Mistral 5 Flash 的 max_completion_tokens 上限，以及 OpenAI 兼容 API 方言的规范化](/images/blog/mess-harness-skills-weknora-stack-2026/02-rag-and-api-findings-light.png "当天的三个发现：pgvector 对超过 4000d 的 halfvec 跳过 HNSW，响应时间为 110–307 ms，带 4096d HNSW 的 Qdrant 为 76–117 ms；Mistral 5 Flash 在 max_completion_tokens 为 2048 时回答被截断，为 16384 时给出干净的 EN↔RU 回答；store、content[] 和 reasoning_content 字段在 Mess Harness 中做了规范化。")

## 基于本地 4096d 嵌入的 WeKnora

第三部分是知识库 [Tencent/WeKnora](https://github.com/Tencent/WeKnora) 的实际试点。技术栈：WeKnora、[ParadeDB](https://github.com/paradedb/paradedb)、[Qdrant](https://github.com/qdrant/qdrant)、[Redis](https://github.com/redis/redis) 和 docreader，加上在 [llama.cpp](https://github.com/ggml-org/llama.cpp) 上以 [Q4_K_M](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF) 量化运行的本地 [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)。嵌入模型生成 4096 维向量，在 V100 上占用约 6.5–6.6 GiB 显存。整个技术栈占用约 4.4 GiB 内存和约 6.5–6.6 GiB 显存。用于回答的云端模型通过 [agentgateway](https://github.com/agentgateway/agentgateway) 接入：`deepseek-v4-pro`、`deepseek-v4-flash`、`deepseek-v4-flash-vision-exp`、`mistral/mistral-5-flash` 和 `mistral/mistral-medium-latest`。

### 4096d 下的 pgvector 和 Qdrant

[pgvector](https://github.com/pgvector/pgvector) 接受 `halfvec` 类型的 4096 维数据，不会报错。但 `halfvec` 的 HNSW 索引只在不超过 4000 维时才会构建，因此对于 4096d，索引会被静默跳过，日志中留下 `No HNSW index for 4096-dim embeddings`，搜索退化为 sequential scan。这种模式下混合搜索耗时 `110–307 ms`。

把 WeKnora 切换到 `--profile qdrant` 之后，4096d 向量用原生 HNSW 建立索引，混合搜索延迟降到了 `76–117 ms`。

| 向量存储 | 4096d 的索引 | 混合搜索 |
|---|---|---:|
| pgvector，`halfvec` | 跳过 HNSW，sequential scan | `110–307 ms` |
| Qdrant，`--profile qdrant` | 原生 HNSW | `76–117 ms` |

### RAG 中的 reasoning 模型

在 [Mistral 5 Flash](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview) 中，隐藏的推理和可见的回答共用一个 `max_completion_tokens`。使用默认上限 `2048` 时，推理耗尽了全部预算，回答在第一个词之前就被截断。把上限提高到 `16384` 之后，基于文档的跨语言 EN↔RU RAG 运行正常，并带有来源链接。

### 不带前缀的搜索

在之前关于 Total-Recall-8B 的笔记中，我写过前缀 `query: ` 和 `passage: ` 是必需的：没有它们，10 对中有一对的顺序会颠倒。WeKnora 通过通用的 OpenAI 兼容 embeddings 发送不带这些前缀的原始文本。即便如此，混合搜索和向量搜索仍然稳定地把英文、俄文和跨语言 EN↔RU 的文档排进前 3。在这组文档上，缺少前缀没有造成妨碍，但之前检查的结论仍然成立：带前缀时，正确片段和较难区分的错误片段之间的区分度更好。

## 结果

一天之内整套组合都运行起来了：Wayland 和 X11 上的 Mess Harness Linux 客户端、客户端内来自 skills-registry 的签名技能、通过 agentgateway 的云端模型、Langfuse 中的追踪记录，以及基于本地 4096d 嵌入的 WeKnora。对于 WeKnora 中的 4096d，适合的是 Qdrant，而不是使用 `halfvec` 的 pgvector。对于 RAG 中的 reasoning 模型，`max_completion_tokens` 上限需要为隐藏的推理留出余量。OpenAI 兼容 API 的方言差异目前在客户端中处理，`v0.2.0` 安装器的四个粗糙之处已记录为待办。

## 来源和项目

- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness), [PR #17](https://github.com/mess-systems/mess-harness/pull/17)
- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness), [`0.4.0-alpha.1`，提交 `e018ed8b99`](https://github.com/deepseek-ai/deepseek-harness/commit/e018ed8b99eca2bef24dcd5299146e4e9ab002c4)
- [mess-systems/brand](https://github.com/mess-systems/brand)
- [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry), [v0.2.0 版本](https://github.com/mess-systems/skills-registry/releases/tag/v0.2.0), [PR #18](https://github.com/mess-systems/skills-registry/pull/18), [`integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh)
- [Tencent/skillhub](https://github.com/Tencent/skillhub), `dsh-plugin`
- [agentgateway/agentgateway](https://github.com/agentgateway/agentgateway)
- [langfuse/langfuse](https://github.com/langfuse/langfuse)
- [Tencent/WeKnora](https://github.com/Tencent/WeKnora)
- [paradedb/paradedb](https://github.com/paradedb/paradedb)
- [qdrant/qdrant](https://github.com/qdrant/qdrant)
- [redis/redis](https://github.com/redis/redis)
- [pgvector/pgvector](https://github.com/pgvector/pgvector)
- [minimodels-ai/Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)
- [mradermacher/Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF)
- [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)
- [DeepSeek V4](https://api-docs.deepseek.com/news/news260424/), [deepseek-ai/DeepSeek-V4-Flash](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash)
- [Mistral 5](https://mistral.ai/news/mistral-5/), [Mistral 5 Flash](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview)
