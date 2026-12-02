---
title: "mess.systems lab 在 2026 年 12 月 2 日的推理：两个网关和一张 RTX 4090"
date: 2026-12-02T22:30:00+03:00
lastmod: 2026-12-02T23:02:00+03:00
weight: 10
description: "我的 mess.systems lab 在 2026 年 12 月 2 日的推理是怎么搭的：NetBird Agent Network、中心 agentgateway、一张 RTX 4090 上带 llama.cpp 的第二个网关，以及同一网关后面的云端。"
---

**导语：** 这是一份技术概览，讲我的 mess.systems lab 在 2026 年 12 月 2 日的推理是怎么搭的。mess.systems lab 是 mess.systems 的共用实验室，由几处场地拼成。下面写的一切都是我在自己实验室里的搭法，你的环境可能不一样。智能体通过 NetBird Agent Network 到达中心 agentgateway。再往后，请求去往带一张 RTX 4090 的第二个网关，由 llama.cpp 在那里运行 Qwen3.8-27B 或 Inkling 2 Mini，或者去往云端。文中的数字是 12 月 2 日在我自己机器上的实测，关于模型和程序的每个说法都附有一手来源的链接。

*更新于 2026 年 12 月 2 日。*

这套环境不大，所以很适合整体展示。左边是智能体，例如 OpenCode。它们通过 NetBird Agent Network 到达中心 agentgateway。请求从这里分到两处：一张显卡上带 llama.cpp 的第二个网关，以及云端。Langfuse 收集请求日志，访问那台带显卡节点的密钥保存在 OpenBao 里。

![mess.systems lab 在 2026 年 12 月 2 日的推理示意图：智能体，例如 OpenCode，通过 NetBird Agent Network 到达中心 agentgateway；其中有 Keycloak SSO、按角色划分的 API 密钥和 OpenAI 兼容的提供方；节点的密钥保存在 OpenBao，追踪数据通过 OpenTelemetry 发往 Langfuse；中心网关通过 HTTPS 和自有根 CA（step-ca）访问一张 RTX 4090 节点上的第二个 agentgateway，那里 llama.cpp 在容器中运行 Qwen3.8-27B 或 Inkling 2 Mini，用预设切换，同一时间只有一个检查点；另一条分支通向按小时计费的云端 GPU 推理，以及通过 OpenAI 兼容 API 访问的云端模型](/blog/mess-systems-lab-inference-scheme.svg)

*2026 年 12 月 2 日的示意图。图上的标注是英文，各语言版本共用同一张图。*

Codex 在 JetBrains Air 里如何配合这样的网关工作，我在文章[在 JetBrains Air 里用 Codex，不必订阅 OpenAI](https://mess.systems/zh/blog/codex-in-air/)中写过。如何让人和智能体访问模型、MCP 工具以及彼此，整体思路在我的参考架构草稿 [ai-enablement](https://github.com/mess-systems/blueprints/tree/main/ai-enablement) 里（目前只有俄文）。

## 智能体通过 NetBird Agent Network 到达同一个地址

我把中心网关作为提供方发布到了 NetBird。在提供方目录里，agentgateway 列在 [AI Gateways](https://docs.netbird.io/agent-network/providers) 之下。模型我手动添加：文档里对应的是[在 Model 字段中填入模型标识符](https://docs.netbird.io/agent-network/providers)。截至 12 月 2 日，这个提供方里有 31 个模型。NetBird 里的价格按每 1k 输入和输出 token 设置，[用于 Usage 和 Logs 里的费用估算](https://docs.netbird.io/agent-network/providers)。本地模型的价格是 0/0，因为它们不花钱。云端模型我设置真实价格。

通过 Agent Network，在我的实验室里不只 OpenCode 能用，[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) 也能用。我没有找到对这种组合的单独公开说明，这是在我这里实际可用的情况。

我加入了 agentgateway 社区，在其中一次会议上，也就是 2026 年 7 月 29 日，我想到该讲一讲自己使用 NetBird 的案例。我看到那里已经加入了 LiteLLM 这类网关，就觉得里面一定还需要 agentgateway。我提出了这个建议，随后就实现了。之后有人创建了 [issue #6970](https://github.com/netbirdio/netbird/issues/6970)，现在这已经是平台的一部分。在 NetBird 中，agentgateway 在 [v0.78.0](https://github.com/netbirdio/netbird/releases/tag/v0.78.0) 进入提供方目录（[PR #7274](https://github.com/netbirdio/netbird/pull/7274)），并有一份[集成指南](https://docs.netbird.io/agent-network/integrations/agentgateway)。在 agentgateway 中现在有了[文档](https://agentgateway.dev/docs/standalone/latest/integrations/netbird/)和示例（[PR #3111](https://github.com/agentgateway/agentgateway/pull/3111)，包含在 [v1.6.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.6.0) 版本中）。很高兴看到社区这么快接住了这件事，并在 agentgateway 和 NetBird 两边都实现了。我甚至有一点点为自己感到得意。

## 中心 agentgateway 负责入口、密钥和日志

中心网关是 agentgateway [v1.7.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.7.0)，发布于 2026 年 10 月 27 日。它运行在 mess.systems lab 的一台虚拟机上，做四件事。

- 让人通过 Keycloak（SSO）进入。agentgateway 文档里为此有一个 [OIDC 策略](https://agentgateway.dev/docs/standalone/latest/documentation/configuration/security/authentication/oidc/)，既接受浏览器登录，也接受带 Bearer 令牌的请求，而[单独的 Keycloak 页面](https://agentgateway.dev/docs/standalone/latest/integrations/auth/keycloak)讲的是如何保护 MCP 服务器。
- 让智能体凭带角色的 API 密钥进入。密钥的[元数据](https://agentgateway.dev/docs/standalone/main/documentation/configuration/security/authentication/apikey-authn/)里保存角色，[基于 CEL 的访问规则](https://agentgateway.dev/docs/kubernetes/latest/llm/rbac/)就建立在这个角色上。
- 把追踪数据发往 Langfuse。[文档](https://agentgateway.dev/docs/standalone/latest/integrations/llm/observability/langfuse/)描述了通过 OpenTelemetry、以 OTLP over HTTP 方式导出。
- 把模型作为 [OpenAI 兼容的提供方](https://agentgateway.dev/docs/kubernetes/main/llm/providers/openai-compatible)接入。llama.cpp 没有单独的内置引擎，它和普通的 OpenAI 兼容后端走同一条路径。

## 第二个网关在一张 RTX 4090 的节点上

这是一台单独的节点，带一张 24 GB 的 RTX 4090。上面同样运行 agentgateway，旁边是容器里的 llama.cpp，镜像按标签和 digest 固定。一张卡同一时间只放一个检查点，Qwen3.8-27B 和 Inkling 2 Mini 之间我用预设切换。

两个模型用的 llama.cpp 镜像不同。Qwen3.8-27B 我用镜像 `server-cuda-b10603` 运行。Inkling 2 Mini 我用镜像 `ghcr.io/ggml-org/llama.cpp:server-cuda-b12921` 运行，标签 [b12921](https://github.com/ggml-org/llama.cpp/releases/tag/b12921) 发布于 2026 年 12 月 2 日，标为 pre-release。对 Inkling 2 Mini 的支持更早就有了，在 PR [#32694](https://github.com/ggml-org/llama.cpp/pull/32694) 中，模型发布后随即合并，所以这个标签已经包含它。

**Inkling 2 Mini** 来自 Thinking Machines Lab，采用 Apache 2.0 许可。根据[模型卡](https://thinkingmachines.ai/model-card/inkling-2-mini/)，它有 26.4B 参数，每次前向激活 3.4B，中间 12 层模型会运行三遍，所以每个 token 的有效参数是 5.4B。它是 looped MoE，接受文本和图像，推理深度由 reasoning_effort 参数设定（[GGUF 模型卡](https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF)）。我运行的权重是 [ggml-org 仓库](https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF)里的 `Inkling-2-Mini-IQ4_NL.gguf`（IQ4_NL 量化，17.6 GB），以及投影器 [mmproj-Inkling-2-Mini-Q8_0.gguf](https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF/blob/main/mmproj-Inkling-2-Mini-Q8_0.gguf)。Inkling 还设置了 ubatch 512 和 mmproj。

**Qwen3.8-27B** 按它的[模型卡](https://huggingface.co/Qwen/Qwen3.8-27B)，是带视觉编码器的模型，原生上下文为 262 144 个 token。我运行的文件是 `Qwen3.8-27B-UD-Q4_K_M.gguf`（Unsloth Dynamic），来自 [unsloth 仓库](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF)，没有加载 mmproj，所以在我这里它只处理文本，虽然模型本身是视觉语言模型。工具调用（tool calls）已验证。Qwen 还启用了 spec-type draft-mtp。Qwen3.8-27B 是我接下来排队要进一步验证的。

## 两个模型我都用 128K 上下文运行

两个模型的启动参数相同：`-c 131072`、`--parallel 1`、`cache-type-k` 和 `cache-type-v` 为 q8_0、flash-attn 开启、`n-gpu-layers 99`。这是我自己的设置：两个模型我都用 128K 上下文运行。模型本身的规格不同：Inkling 最高 1M token（[模型卡](https://thinkingmachines.ai/model-card/inkling-2-mini/)），Qwen3.8-27B 原生 262 144，经扩展最高 1 000 000。

12 月 2 日在这张 4090 上的实测：Inkling 2 Mini 在 128K 且 KV 为 q8_0 时，占用约 20.6 GiB 显存，输出约每秒 95 个 token。工具、视觉和 reasoning_effort 我都验证过。对于原始检查点（NVFP4 和 MXFP8 下约 20 GB），作者[建议 32 GB 或更多显存](https://thinkingmachines.ai/model-card/inkling-2-mini/)。17.6 GB 的量化 GGUF 连同 KV 缓存可以放进 24 GB，同样的 20.6 GiB 说明了这一点。

Inkling 2 Mini 在我这里也能在 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) 中运行：在那里它通过演示文稿插件来制作演示文稿。Harness 显示约每秒 83 个 token。这是 12 月 2 日的另一次单独测量，和 llama.cpp 里的约 95 token/s 不是同一个数。

## 网关之间通过 HTTPS 和自有根 CA 通信

中心网关通过 HTTPS 访问第二个网关。证书由 [step-ca](https://smallstep.com/docs/step-ca/) 上的内部 CA 签发。中心网关上的模型设置里指定了我自己的根 CA。在 agentgateway 中，这样的根证书[只对该后端替换系统证书包](https://agentgateway.dev/docs/standalone/latest/configuration/security/backend-tls/)，所以我不动系统信任库。节点的密钥保存在 OpenBao 里。

## 云端接在同一个中心网关后面

中心网关后面还有两条分支：按小时计费的云端 GPU 推理，没有请求时它会自己停止；以及通过 OpenAI 兼容 API 访问的云端模型。对智能体来说，这是 NetBird Agent Network 里的同一个地址。

## 4090 上的 Inkling 2 Mini 走 llama.cpp

4090 上的 Inkling 2 Mini 我通过 llama.cpp 运行。这张卡上我没有试过 vLLM：卡已经被 llama.cpp 占用。

按 [vLLM 博客](https://vllm.ai/blog/2026-11-20-inkling2-mini)，Inkling 2 Mini 的 day-0 vLLM 镜像 `vllm/vllm-openai:inkling-2-mini`（11 月 20 日）面向 Blackwell、Hopper 和 DGX Spark。11 月 27 日 [PR #69165](https://github.com/vllm-project/vllm/pull/69165) 合并进 main：它为 Ampere 和 Ada 加入了 Inkling 2。11 月 20 日的镜像和正式版本里都没有它。检查时 vLLM 的最新版本是 [11 月 16 日的 v0.34.0](https://github.com/vllm-project/vllm/releases)，所以这项支持可以从 11 月 27 日之后的 nightly 构建中获得。我没有验证过。

## 每个人都应该有自己的实验室

如今每个人都应该有自己的实验室，因为可扩展的项目后来都是从实验室里长出来的。我呼吁大家建这样的实验室：它们重复项目的整体轮廓，也就是带上全套企业配套：SSO、日志、追踪、备份，以及诸如此类的一切。

## 目前就这样

我知道两个网关在工作，Qwen3.8-27B 和 Inkling 2 Mini 在一张 4090 上同一时间各跑一个检查点，上面的数字是 12 月 2 日的实测。你用 Inkling 2 Mini 的体验如何？

对公司来说，这意味着入口、密钥和请求日志集中在一处，而它后面的模型可以更换，智能体使用的地址不用变。
