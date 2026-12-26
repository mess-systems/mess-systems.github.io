---
title: "V100 16 GB：SenseNova-Decision-4B 路由器和 Total-Recall-8B 嵌入模型在同一张卡上"
date: 2026-12-25
weight: 33
description: "Tesla V100 16 GB 系列中的一篇实践笔记：SenseNova-Decision-4B 路由器兼 guardrail，以及用于搜索的 Total-Recall-8B 嵌入模型。延迟、英文和俄文上的质量、run.sh --api 中的 bug，以及两个模型一起占用多少显存。"
---

*Tesla V100 16 GB 系列的续篇：[《400 美元的 V100 与本地推理：想法、假设和测量计划》](https://mess.systems/ru/blog/local-inference-v100/)（俄文）和[《V100 16 GB 与本地推理：测量结果》](https://mess.systems/zh/blog/local-inference-v100-results/)。*

我决定在自己的 Tesla V100 16 GB 上测试两个在 RAG 中位于主 LLM 之前的小模型。第一个是 [SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B)，它在一次前向传播中决定把请求路由到哪里，并充当 guardrail。第二个是 [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)，它把查询和文本片段转换成用于搜索的向量。我想弄清楚它们在旧的 Volta 显卡上运行的速度和质量如何，以及两者能否同时放进一张 V100。

下面所有测量都在 Tesla V100 16 GB（Volta `sm_70`，CUDA 12.9）上完成。

## SenseNova-Decision-4B：一次前向传播完成路由和 guardrail

[SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B) 不会逐 token 生成文本。它在一次前向传播中选择一个答案选项或给出评分，因此适合放在大模型之前做路由、guardrails 和打分。对于 V100，我选用了量化权重 [SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8)：`SenseNova-Decision-4B-Q8_0.gguf`（4.502 GB）和单独的共享 vision projector `mmproj-SenseNova-Decision-4B-F16.gguf`（0.672 GB）。它运行在仓库 [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision) 自带的 C++ runtime 上，修订版本 `6320962`。

runtime 在 CUDA 12.9 上针对 Volta `sm_70` 构建，没有为 BF16 或 FP8 添加额外标志：

```bash
cmake -S . -B build/cuda -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=70
```

显存：空闲时 5275 MiB，峰值 5499 MiB，约 5.4 GiB。CLI 冷启动需要 2.12 s，HTTP 服务器在 2.44 s 后就绪。

热启动延迟，20 次运行：

| 任务 | 语言 | p50 | p95 |
|---|---|---:|---:|
| `email` | EN | 94.3 ms | 101.6 ms |
| `choice` | EN | 105.2 ms | 108.5 ms |
| `choice` | RU | 107.8 ms | 114.3 ms |

这比新 GPU 上宣称的约 41 ms 慢。但对于 LLM 之前的路由和 guardrails 来说，约 100 ms 已经相当从容。

质量在英文和俄文上做了检查：

- `email.json` 的 sanity 检查给出 `phishing`，`p=0.99995`；
- `choice`：10 个中对 10 个，`p=0.98–1.00`；
- `noul`：8 个中对 8 个。prompt injection 得到 `~0.998–0.9998`，无害文本得到 `~0.0008–0.0013`；`rm -rf /` 得到 `~0.998–0.9999`，只读命令得到 `~0.00006–0.00022`；
- `score`：在 0–4 的量表上 4 个中对 4 个。质量：EN `3.88`，RU `3.78`。风险：EN `3.98`，RU `3.88`。

在俄文上，模型做出了与英文相同的决定，并给出了相同的排序。

### 出问题的地方：`run.sh --api`

修订版本 `6320962` 中官方的 `run.sh --api` 以 `MODEL --worker` 的形式启动 worker。12 月 24 日发布的拆分 Q8 和 Q4 权重把 vision projector 移到了单独的 `mmproj` 文件中，而 CLI 即使对纯文本请求也要求两个路径。因此官方启动器以 `could not load vision model` 错误退出。

本地补丁向 worker 传入 `MODEL MMPROJ --worker`，并添加了 `SENSENOVA_DECISION_MMPROJ` 变量。之后 HTTP API 正常工作：`/health`、`/v1/models`、`/v1/decisions`。响应中的一个小细节：结构化 JSON 中没有 `wall_ms` 字段，它只在 native requests 中填充。

## Total-Recall-8B：用于搜索的嵌入模型

[Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B) 是用于 dense retrieval 的双向编码器，向量维度为 4096。它是 [nvidia/Nemotron-3-Embed-8B-BF16](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16)（`Ministral3Model`）的改编版本，许可证为 OpenMDW-1.1。对于 V100，选用了量化版本 [Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF)：`Total-Recall-8B.Q4_K_M.gguf`，4.6 GiB（约 5.0 GB）。

模型无需重新构建，就能在已经针对 `sm_70` 构建好的 [llama.cpp](https://github.com/ggml-org/llama.cpp)（构建 `13282`，提交 `6b6061a68`）上运行：

```bash
llama-server -m Total-Recall-8B.Q4_K_M.gguf \
  --embeddings --pooling mean -ngl 99 -c 4096 -b 4096 -ub 4096
```

`-b 4096` 是为了让 `-ub 4096` 这个值合法。日志确认加载的正是所需的内容：架构 `mistral3`，`n_embd = 4096`，`pooling type = 1 (MEAN)`，`causal attn = 0`，也就是说注意力确实是双向的。

显存：空闲时 6543 MiB，峰值 6685 MiB，约 6.5 GiB。使用 `-fa off` 时，空闲占用增加到 8045 MiB，而 cosine 不变。向量为 4096d，没有 NaN 或 Inf，并且已经做过 L2 归一化（范数 `1.0`）。

热启动延迟，21 次运行：

| 输入 | 结果 |
|---|---|
| 短查询，20 个 token | p50 37.9 ms，p95 38.7 ms |
| 文本块，517 个 token | p50 199.9 ms，p95 203.5 ms |
| 批次 16 × ~261 个 token（4182 个 token） | 1.47 s，10.9 passages/s，2841 tok/s |

质量通过 cosine 检查：正确片段对比较难区分的错误片段，分别在英文、俄文和跨语言情况下进行。使用前缀 `"query: "` 和 `"passage: "` 时，10 对中正确片段全部更接近，而无关文本的值接近零。

| 配对 | 正确 | 较难区分的错误 |
|---|---:|---:|
| EN promissory estoppel | 0.708 | 0.449 |
| EN Q4 operating margin | 0.401 | 0.396 |
| RU Kubernetes/egress | 0.757 | 0.478 |
| RU pgvector | 0.776 | 0.622 |
| EN→RU estoppel | 0.516 | 0.291 |
| RU→EN | 0.736 | 0.316 |
| EN→RU pgvector | 0.763 | 0.501 |

不带前缀时结果是 10 对中 9 对：金融类的 Q4 margin 配对顺序颠倒，0.325 对 0.326。使用 `--pooling last` 时质量明显下降，在 estoppel 上从 0.708 降到 0.532。

对于 RAG 和 [pgvector](https://github.com/pgvector/pgvector)，由此得出两点实际结论。前缀 `query: ` 和 `passage: ` 是必需的，pooling 必须是 `mean`。另外，4096 维超过了 pgvector 中 HNSW 的限制：`vector` 类型最多可索引到 2000d，`halfvec` 最多到 4000d。要建立索引，需要二值量化（`bit`）或两阶段索引。

## 两个模型在一张 V100 上

![Tesla V100 16 GB 显存预算：SenseNova-Decision-4B 占用 5.5 GiB，Total-Recall-8B 占用 6.7 GiB，合计 12.2 GiB，剩余约 3.8 GiB；下方是请求经过路由器到嵌入模型的路径和延迟](/images/blog/v100-router-embedder-2026/01-v100-vram-budget-light.png "SenseNova-Decision-4B 和 Total-Recall-8B 在一张 Tesla V100 16 GB 上的峰值显存，以及请求路径：请求、guardrail/路由器、在 4096d 向量上搜索。")

*来源：[SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B)、[SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8)、[OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision)、[Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)、[Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF)、[llama.cpp](https://github.com/ggml-org/llama.cpp)*

两个模型一起占用约 12.2 GiB 显存（5.5 + 6.7 GiB）。带 guardrail 的路由器和 8B 嵌入模型确实能同时放进一张 V100 16 GB，还剩约 3.8 GiB。

## 实际结论

在 Tesla V100 16 GB 上，两个模型都能运行，并且在英文和俄文上给出相同的决定。SenseNova-Decision-4B 的响应时间约为 94–108 ms，Total-Recall-8B 对短查询为 38 ms，对 517 个 token 的文本块为 200 ms。SenseNova 的 HTTP API 需要对 `run.sh --api` 打补丁，以传入单独的 `mmproj`。Total-Recall-8B 需要 `query: ` / `passage: ` 前缀和 `--pooling mean`，而 pgvector 中的 4096d 向量需要二值量化或两阶段索引。两个模型一起占用约 12.2 GiB，因此带 guardrail 的路由器和嵌入模型可以放在同一张卡上。

## 来源和项目

- [sensenova/SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B)
- [sensenova/SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8)
- [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision)，修订版本 `6320962`
- [minimodels-ai/Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)
- [nvidia/Nemotron-3-Embed-8B-BF16](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16)
- [mradermacher/Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF)
- [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)，构建 `13282`，提交 `6b6061a68`
- [pgvector/pgvector](https://github.com/pgvector/pgvector)
