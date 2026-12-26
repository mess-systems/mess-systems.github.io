---
title: "400 美元的 V100 与本地推理：想法、假设和测量计划"
date: 2026-12-11T20:00:00+03:00
weight: 23
description: "一篇技术笔记：我如何为编程和智能体任务的本地模型挑选一张便宜的显卡，如何计算 Qwen4-35B-A3B 和 Inkling 2 Mini 的大小，安装哪些软件，以及对测量有什么预期。"
---

## 想法

我决定试着搭一套不贵的本地模型环境，用于编程和智能体任务。主力模型是 Qwen4-35B-A3B，旁边还有几个备用模型。我想用不多的钱获得好的质量和速度，也想弄清楚一张老的服务器显卡在这里能带来什么。

我订购的 Tesla V100 16 GB 显卡还在路上。所以这篇笔记里没有 V100 上的测量，只有我在下单前做的计算、假设和计划。RTX 4080 不带 V100 的测量我已经有了，见下文。

我的出发点硬件：

- 主力 Linux PC：RTX 4080 16 GB、Ryzen 9 9950X、64 GB RAM，以及到货后的 V100 16 GB；
- 备用服务器 Huananzhi F8D Plus：两颗 Xeon E5-2696 v3（36 核）和 128 GB DDR4 ECC。它可以成为常开节点。

## 开放权重目前的情况

这周我读了关于开放模型访问的新闻。美国并没有禁止开放权重模型，讨论的是下载时的身份核验以及对来自个别国家的模型的限制。对本地环境来说，重要的只有一点：已经下载的权重仍然可以用来运行。

2026 年 12 月 9 日，众议员 Josh Gottheimer 和 John Moolenaar 提出了 TRACE Act 法案（H.R. 11301）。据报道，它要求 Hugging Face 和 GitHub 这类平台核验上传和下载“受覆盖”模型者的身份。受覆盖模型包括与中国、伊朗和朝鲜相关的模型，以及超过美国商务部日后设定的规模或能力门槛的模型。报道称，对平台的罚款最高 50,000 美元，对个人最高 10,000 美元。法案文本尚未公布，已提交委员会审议。众议院的 SAFE AI Act 法案草案规定在模型权重发布前对其进行检查。

12 月 10 日，弗吉尼亚州州长 Abigail Spanberger 提议，对为实施犯罪而移除开放权重模型防护限制的行为追究刑事责任。她还提议在宣布的紧急状态期间限制危险模型可用的算力。同一天，参议员 Tom Cotton 提出了 Open Source AI Leadership Act，旨在推动美国的开放模型。

据 NYT 报道，7 月 OpenAI 和 Anthropic 分别游说限制中国的开放权重模型，理由是蒸馏和国家安全。Anthropic 在 7 月 27 日的立场声明中写道，它从未主张禁止开放权重，并支持对足够强大的模型进行强制性安全测试。法案的提出者援引了真实的网络攻击。据 Politico 报道，Nvidia 和 Microsoft 牵头开展反对开放权重新规则的行业行动，其中最令人担忧的是可能变相起到禁令作用的“kill switch”提案。7 月 24 日，包括 Nvidia、Meta、Hugging Face 和 Linux Foundation 在内的 25 家公司签署了一封反对过早限制的公开信。

专家认为，全面禁止已经发布的权重实际上不可能：这样的禁令会遇到第一修正案的问题。评论者提到的最近的现实后果是：Hugging Face 和 GitHub 上的身份核验、政府和承包商系统中对中国模型的限制，以及对大型发布的检查。通过点对点网络的传播不在这类身份核验之内。如果美国商务部按 TRACE Act 设定门槛，这一过程会有公众意见征询期。

在美国之外，中国提出了对 23 项 AI 技术的出口管制。MERICS 的分析师写道，已经发布的中国开放模型不太可能受到影响，而许可制度可能会限制对未来模型的访问。

本节来源：[Yahoo，TRACE Act](https://www.yahoo.com/news/politics/articles/trace-act-put-kyc-open-140724835.html)、[ComputeLeap，TRACE Act](https://computeleap.com/blog/trace-act-open-weight-models)、[弗吉尼亚州，12 月 10 日](https://www.governor.virginia.gov/newsroom/news-releases/2026/december-releases/name-1131019-en.html)、[Yahoo，Cotton 的法案](https://www.yahoo.com/news/politics/articles/sen-cotton-targets-china-ai-194322357.html)、[Anthropic 谈开放权重](https://www.anthropic.com/news/position-open-weights-models)、[Commercient 谈禁令](https://www.commercient.com/us-ban-open-weight-ai-models/)、[MERICS 谈出口管制](https://mericseu.substack.com/p/export-controls-ai-toolbox-solar)、[CNBC 谈 25 家公司的公开信](https://www.cnbc.com/2026/07/24/nvidia-microsoft-meta-open-weight-ai-models.html)、[Implicator 谈 NYT 的报道](https://www.implicator.ai/openai-anthropic-lobby-washington-open-weight-ai/)、[SAFE AI Act 法案草案](https://sarajacobs.house.gov/imo/media/doc/safe_ai_act.pdf)。

## 假设

我的假设分三部分。

1. Qwen4-35B-A3B 是一个 {{< glossary_tooltip text="MoE" term_id="mixture-of-experts" >}} 模型，每个 token 激活 30 亿参数。它有一张 200 亿参数的嵌入表（engram），通过 {{< glossary_tooltip text="lazy loading" term_id="lazy-loading" >}} 按需加载，可以放在 RAM 或磁盘上。因此显存里只需要其余的权重，RTX 4080 和 V100 两张卡合起来能完整放下 Q5_K_M 量化。
2. 按层拆分时，两张卡的速度会适度提升，相对单张 4080 大约是 1.5-2 倍。两张卡的主要收益在容量：更好的量化、更长的上下文、旁边再放第二个模型。
3. 从纸面上看，400 美元的 V100 似乎比二手 RTX 3090 或 Mac Studio 每花一美元能带来更多能力。

下面我说明将如何检验每一部分。

## 计划：选卡

我订购的是 Tesla V100 16 GB HBM2，形式是装在 PCIe 板上的 SXM2 模块，已安装涡轮散热器。通过两个 8-pin PCIe 供电。卖家有三天时间检查缺陷，测试结果在下单后展示。价格约 400 美元。状况良好的卡售价 250-400 美元。带散热的组装模块是最稳妥的选择：裸 SXM2 需要底板和散热，这还要再花 150-250 美元。

V100 在纸面上的优势：

- HBM2 带宽 900 GB/s，RTX 4080 为 717 GB/s；
- FP16 张量核心，可用于 Whisper、嵌入模型和微调；
- 300-400 美元，而二手 RTX 3090 要 700-900 美元。

我考虑过并搁置的选项：

- RTX 3090 24 GB（700-900 美元）：卡更好，但超出预算。
- Tesla M40 24 GB（约 300 美元）：Maxwell 架构，288 GB/s，没有 FP16 和 DP4A，软件支持已经停止。
- Tesla P40 24 GB（250-320 美元）：最便宜的 24 GB，但 Pascal 已退出 llama.cpp 主分支，只存在于分支项目中。我订的 V100 是组装好的，带保修，价位相同。
- RX 6800 16 GB 和 RTX 3060 12 GB：安静且可用的选项，但对我的用途来说比 V100 弱。
- Mac Studio（M5 Max 64 GB 约 4,800 美元）：从纸面上看，我的 PC 加 V100 每美元能带来更多能力。如果安静、不间断的工作成为首要目标，我会再考虑 Mac。

## 计划：模型大小

Qwen4-35B-A3B（阿里巴巴，2026 年 12 月 4 日发布，Apache 2.0）是一个多模态 MoE 模型：接受图片和文本，输出文本。根据[模型卡片](https://huggingface.co/Qwen/Qwen4-35B-A3B)，它有 350 亿主参数，每个 token 激活 30 亿，外加一张 200 亿参数的 n-gram 表（PLE，我称之为 engram）和 20 亿参数的 MTP 头。整个检查点约 560 亿。只看“35B/3B”的写法，会低估它在磁盘和内存中的大小。

卡片上的架构：40 层，由 10 个块组成，每块为（3 层 Gated DeltaNet 和 1 层 Qwen Sparse Attention）。只有 40 层中的 10 个注意力层有增长的 KV 缓存。原生上下文为 1,048,576 个 token。

### KV 缓存

每个 token 的 {{< glossary_tooltip text="KV 缓存" term_id="kv-cache" >}} 大小是我根据卡片推算的：10 层，每层有键和值（2），2 个 KV 头，头大小 256，f16 下每个值 2 字节。得到 10 × 2 × 2 × 256 × 2 = 20,480 字节，即每个 token 20 KiB。32K token 时约为 0.6 GiB，1M token 时 f16 下约为 20 GiB。

### engram 不在 GPU 上时的权重

engram 表通过 lazy loading 按需加载，可以放在 RAM 或磁盘上。在 [Unsloth 指南](https://unsloth.ai/docs/models/qwen4)中，它默认被放到 SSD 上。对于 engram 不在 GPU 上的 Unsloth 转换版本，我得到的情况如下：

| 量化 | RAM/VRAM 中的权重 | 完整下载 | 备注 |
|---|---|---|---|
| UD-IQ4_XS | 约 20.5 GB | 32.0 GB | 基础量化 |
| UD-Q4_K_XL | 约 24.7 GB | 36.2 GB | 质量与空间的平衡 |
| UD-Q5_K_M | 约 27.0 GB | 42.4 GB | 日常使用的目标量化，KLD 0.038，Q8 为 0.029 |
| UD-Q8_K_XL | 约 40.5 GB | 62.3 GB | 只能配合专家卸载 |

厂商公布的智能体测试结果：Terminal Bench 4.1 为 21.2，APEX-Agents v1.1 为 59.0，DeepSWE v1.1 为 61.8。在编程方面，该模型领先于 Inkling 2 Mini（DeepSWE 上 48.2）。相关的 Qwen3.8-Flash-Next 在 TB 和 APEX 上更好，但不适合本地运行。

### 两张卡的 32 GB 能放下什么

两张卡名义上有 32 GB，实际约 30 GiB。在 engram 留在 RAM 的前提下，27.0 GB 的 Q5_K_M 能放下。32K 上下文可以轻松通过，计算缓冲区每张卡约 0.7 GiB，而 128K 会很勉强。这 32 GB 并不是一个统一的池：每张卡都需要自己的缓冲区，所以我在每张卡上留 2-3 GB 余量。Q8 无论如何都需要把专家卸载到 RAM，那时我预期 30-50 tok/s。

### 16 GB 上的 Inkling 2 Mini

计划中的第二个模型是 Thinking Machines Lab 的 [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini)（2026 年 11 月 20 日，Apache 2.0）：总共 264 亿参数，名义上 34 亿，实际激活 54 亿（24 层中中间的 12 层循环运行三次）。多模态，1M 上下文，可调节的推理。

原生检查点是混合的 NVFP4/MXFP4，约 20 GB。FP4 张量核心只有 Blackwell 才有，所以在 Volta 和 Ada 上我使用 GGUF 再量化版本。16 GB 的 V100 大约能放下 Q3：UD-Q3_K_XL 为 13.63 GB。四位 GGUF 占 15.7-17.6 GB：IQ4_XS 处于边缘，Q4_K_M 和 Q4_K_XL 加上上下文放不下。

该模型的 Terminal Bench 4.0 为 5.6%。它的强项是可观察的推理，而纯粹的编程能力 Qwen4 更好。

在 llama.cpp 中它有一些特点。我让它只在一张 GPU 上运行：对于循环架构，跨多张卡的按层拆分运行时会出错（[issue #32718](https://github.com/ggml-org/llama.cpp/issues/32718)）。参数用 `-ub 512` 或更小。12 GB 配方中的一个技巧是把循环层 6-17 的专家放在 GPU 上，据描述比普通的 `-ncmoe` 快 20-35%。

其他模型方面：gpt-oss-120b（1170 亿，激活 51 亿，MXFP4，63.4 GB）在 32 GB VRAM、64 GB RAM 并卸载专家的情况下，估计能达到 20-35 tok/s，适合夜间批处理任务。我没有把 GLM-4.7-Flash（Q4 约 19 GB）列为主力：它是 2026 年 1 月的模型，已被 GLM-5.3-Flash 取代，而且它的 MLA 注意力（DKQ 576）在 Volta 上回退 FlashAttention 时有已知问题（[#31555](https://github.com/ggml-org/llama.cpp/issues/31555)）。如果用得上，我会在单张 4080 上运行它。

## RTX 4080 不带 V100 的测量

这是我目前唯一已有的测量。硬件：CachyOS、Ryzen 9 9950X、64 GB RAM、Unsloth 构建的 llama.cpp b13146。

| 配置 | Prefill | Decode | 上下文上限 | 质量检查集 |
|---|---:|---:|---|---|
| Qwen4-35B-A3B UD-IQ4_XS，`-ncmoe 20 --moe-cache-mib 2048 -lzm on`，engram 在 CPU 上 | 约 1,800 tok/s | 8K 和 32K 下 55-57 tok/s | 32K 稳定，约 14.9 GB VRAM 和 22 GB RAM | 4 项中 4 项 |
| Inkling 2 Mini UD-Q3_K_XL（循环层专家的放置） | 约 1,020 tok/s | 52 tok/s | 32K 轻松 | 4 项中 3 项 |
| Inkling 2 Mini UD-Q4_K_XL（同样的卸载） | 743 tok/s | 46.5 tok/s | 无数据 | 结果相同 |
| Qwen2.5-Coder-14B Q4_K_M（用于对比的稠密模型） | 3,358 tok/s | 66 tok/s | 无数据 | 4 项中 4 项 |
| Qwen3.6-27B Q4_K_S，ngl=50 | 无数据 | 9.9 tok/s | 无数据 | 4 项中 4 项 |

Inkling 在一项检查（调试）中没有通过，原因是推理格式的一个问题，与模型的智能水平无关。Qwen3.6-27B 用作核对的基准，不太适合交互式工作。

我在实践中验证过的一个参数特点：`--moe-cache-mib auto` 会悄悄丢弃 `-ncmoe` 和 `-ot`，自行放置张量。我不再把自动模式和手动放置混用。

## 计划：软件

这里的所有决定都针对 Linux。

1. **R580 分支驱动。** 这是 LTS，也是最后一个支持 Volta 的分支，安全更新持续到 2028 年 10 月。我固定版本，不让包管理器升级到 590 及更新版本。RTX 4080 和 V100-SXM2-16GB 都在驱动 580.178.04 支持的芯片列表中，两张卡用同一个驱动。
2. **CUDA Toolkit 12.8。** 12.9 中已知有 sm_70 上权重缓冲区分配的错误（[#28416](https://github.com/ggml-org/llama.cpp/issues/28416)），而 13.x 移除了针对 Volta 的离线编译。
3. **主分支的 llama.cpp**，从 b13077 之后的新版本构建，以免 Qwen4 的 MTP 张量被悄悄丢弃：

```bash
cmake -B build \
  -DGGML_CUDA=ON \
  -DGGML_NATIVE=OFF \
  -DCMAKE_CUDA_ARCHITECTURES="70-real;89-real" \
  -DCMAKE_CUDA_TOOLKIT_ROOT_DIR=/opt/cuda-12.8
```

会有两个构建。单张 4080 继续使用 CUDA 13（sm_89）上的便携式 Unsloth 构建：上面的测量就是在它上面做的，但它无法支持 Volta。所有涉及 V100 的情况，包括两张卡的组合，都使用带两种架构的 CUDA 12.8 主构建。我还留一个旧版本（0.8.x）备用，以防 GDN 混合模型在 Volta 上出现 prefill 回退（[#32810](https://github.com/ggml-org/llama.cpp/issues/32810)、[#32245](https://github.com/ggml-org/llama.cpp/issues/32245)）。

两张卡的启动模板，Q5 的 Qwen4：

```bash
CUDA_DEVICE_ORDER=PCI_BUS_ID llama-server \
  -m Qwen4-35B-A3B-UD-Q5_K_M-00001-of-0000N.gguf \
  -dev CUDA0,CUDA1 \
  -sm layer \
  -ts <V100 份额>/<4080 份额> \
  -ngl 99 \
  --load-mode mmap --lazy-mode on \
  -ot per_layer_token_embd=CPU \
  -fa on -c 32768 -np 1 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 1
```

我从报告中整理出的参数规则：

- 只用 `-sm layer`。`-sm tensor` 模式对 MoE 和 Qwen4 没有实现（即使在两张 RTX 5090 上，qwen4exp 也会以 SPLIT_AXIS_UNKNOWN 失败），在 Volta 上会卡住，而且通过 PCIe 板没有 NVLink。
- MTP 从深度 1 开始（`-np 1`）。深度 2 及以上曾导致 CUDA illegal memory access（[#33673](https://github.com/ggml-org/llama.cpp/issues/33673)），等稳定运行后再提高。
- KV 缓存用 f16 或 q8_0。根据 [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp/blob/main/docs/pascal-volta.md) 的文档，q8_KV 类型会在 Volta 上导致崩溃，而且量化的 KV 目前会关闭 QSA 的稀疏路径（[#33776](https://github.com/ggml-org/llama.cpp/issues/33776)）。
- engram/PLE 表通过 `-ot per_layer_token_embd=CPU` 移出 GPU，加载通过从磁盘 lazy loading（mmap）进行。
- `--moe-cache-mib` 和 `--lazy-mode` 可能只存在于 Unsloth 构建中，我通过 `--help` 检查这些参数是否存在。
- 手动的 `-ts` 和 `-ncmoe` 可能破坏 `--fit` 的自动放置，并使其中一张卡溢出，所以我会查看每张卡的 VRAM 余量。

其他软件方面：

- PyTorch 只在微调时需要。最后一个支持 Volta 的 wheel 是带 cu126 的 2.14.1，从 2.15 起需要从源码构建。推理不需要它。
- [volta-forever](https://github.com/nbald/volta-forever) 是 Volta 上 CUDA 13 的 PTX 中间层，仍在维护且可用，但对 CUDA 12.8 上的 llama.cpp 来说是多余的。我把它留给 Xeon 服务器上使用新版 PyTorch 和 vLLM 的实验。它只能在 Linux 上运行。
- 分支项目：[llama.cpp-v100](https://github.com/1115714829/llama.cpp-v100) 只支持一张 V100（sm_70 是写死的，无法在同一进程中与 4080 一起工作），[ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp) 适合精细调优（在 Volta 上部分 FlashAttention 形状会回退到 CPU）。两者对我来说都不是必需的，我先测量主分支。

## 计划：测量

| 阶段 | 配置 | 测量内容 |
|---|---|---|
| A. 单张 V100 | Qwen4 UD-Q4_K_XL，专家在 RAM 中；Inkling UD-Q3_K_XL | decode、prefill、TTFT、8K 和 32K 下的 VRAM 和 RAM 峰值 |
| B. 单张 4080 | Qwen4 UD-IQ4_XS，调好的 `--n-cpu-moe`（从 20 开始） | 同样的指标，作为比较基准 |
| C. 两张卡 | Qwen4 UD-Q5_K_M 和 UD-Q4_K_XL，`-sm layer`，`-ts` 偏向 V100 | 同样的指标，以及深度 1 的 MTP 开启和关闭 |
| D. 质量 | 来自同一转换来源的 Q4、Q5 和 Q8 | 固定的编程和智能体任务盲测集；差异高于多次运行之间的波动时才算数 |

跨卡的 MTP 稳定性和当前构建中 Volta 上的 prefill 是文档最少的部分，由阶段 C 来检验。我会在 CSV 中记录构建哈希、参数、驱动、模型文件哈希和量化来源，以及温度。在预热后的系统上重复运行几次。

## 计划：PC 和服务器的角色

主力 PC（4080 和 V100）将成为日常交互式的编程智能体：两张卡上运行 UD-Q5_K_M 的 Qwen4-35B-A3B，深度 1 的 MTP，复杂任务使用“high”推理模式。

我把备用的 Xeon 服务器设想为一个常开的端点：在局域网中提供 OpenAI 兼容 API 的 llama-server。候选负载：利用 128 GB RAM 运行大上下文的 Q8 Qwen4、RAG 的嵌入索引、Whisper large-v3 以及小型 LoRA 微调。纯 CPU 解码约为 5-10 tok/s：对批处理任务够用，对交互来说太少。如果 V100 搬到那里，驱动和构建参数保持不变。如果涡轮风扇在 4080 旁边太吵，服务器就会成为它的备用去处。通过 RPC 在机器之间拆分，我视为实验，不纳入计划。

## 我如何核对数字

我把自己的计算交给几个 AI 助手检查，并把每个回答与一手来源核对：模型卡片、NVIDIA 文档和 llama.cpp 仓库中的讨论。出现的差异如下。左边是我在第一个回答中得到的内容，右边是来源确认的内容：

- 两张卡的速度 180-250 tok/s，而来源给出 70-80，带 MTP 时 100-120。180-250 这些数字针对的是带 NVLink 的两张 V100 上的分支项目，在主分支上无法达到：按层拆分不会让速度翻倍；
- 4 位的 Inkling “14 GB”，而来源给出 15.7-17.6 GB，16 GB 上只能放下 Q3；
- Inkling “慢一倍”，而按带宽计算约为 0.63；
- “Volta 需要分支项目”，而实际路径是主分支加 CUDA 12.8 构建，分支项目可选；
- Qwen4 被写成“35B/3B”，而加上 200 亿的 PLE 表和 20 亿的 MTP，总计约 560 亿，并且 engram 可以移出 GPU；
- gpt-oss-120b “10-20 tok/s”，而正确卸载专家后为 20-35；
- NVFP4 文件在 V100 和 4080 上只能软件解包，硬件路径在 Blackwell 上才有，所以我使用 GGUF 再量化版本。

## 预期

这些是根据厂商数据、社区报告和我的计算得出的估计。我没有 V100 上的测量。除非另有说明，所有数字都针对 Qwen4-35B-A3B。

| 配置 | Decode，tok/s | 依据 |
|---|---|---|
| RTX 4080，IQ4_XS，专家在 RAM 中 | 30-70（实测：55-57） | 计算；只有使用专家缓存（`--moe-cache-mib`，Unsloth 构建）才能达到约 90 及以上 |
| 单张 V100，Q4_K_XL，专家在 RAM 中，带 MTP | 约 40-50 | 在[我找到的报告](https://batchone.dev/blog/qwen4-35b-a3b-v100/)中，在 Xeon 和 DDR4 的主机上，32K 下代码生成为 51 tok/s |
| 4080 和 V100，按层拆分，Q4/Q5，不带 MTP | 70-80 | 两张卡依次工作，速度不相加，取带宽的调和平均值 |
| 4080 和 V100，带深度 1 的 MTP | 100-120 | MTP 大约带来 1.2-1.4 倍 |
| 单张 V100 上的 Inkling 2 Mini（Q3） | 约 40-60 | 由于循环，约为普通 MoE 速度的 0.63 |
| 带卸载的 gpt-oss-120b | 20-35 | 仅用于批处理任务 |

4080 上的测量在 IQ4 下就达到了 55-57 tok/s，我据此重新计算了预期。在同样的 IQ4 下，按层拆分将达到约 65-85 tok/s，即提升 15-50%。我对 V100 的首要期待是容量：

1. 质量：UD-Q5_K_M 完整放在 VRAM 中，而不是 IQ4；
2. 超过 32K 的上下文；
3. Inkling 用 Q4 而不是 Q3；
4. 在 4080 服务主模型的同时并行运行第二个模型（多智能体场景）；
5. 4080 上被桌面占用的约 3 GB VRAM。

V100 的使用寿命由软件支持决定：R580 的安全更新到 2028 年 10 月，PyTorch 停在 2.14.1/cu126，CUDA 13 需要 [volta-forever](https://github.com/nbald/volta-forever)。所以我把它看作在 llama.cpp 上扩展推理容量的卡，不打算在它上面使用新工具。Qwen4-35B-A3B 及其周围的量化生态只存在了一周，变化很快：专家缓存、MTP 修复和更快的 Volta 内核可能在几周内改变这些数字，所以在 llama.cpp 大版本发布后我会重新测量。如果这套环境超出了 V100 的能力，下一步是一张现代的 24-32 GB 显卡（700-900 美元的二手 3090）：它能以更高的速度兼顾两种角色。目前没有这个必要。

等显卡到货并全部测试完成后，我会发布结果。

## 来源

- [Qwen4-35B-A3B 模型卡片](https://huggingface.co/Qwen/Qwen4-35B-A3B)和 [Unsloth 的 Qwen4 指南](https://unsloth.ai/docs/models/qwen4)
- [Inkling 2 Mini 卡片](https://huggingface.co/thinkingmachines/Inkling-2-Mini)和 [Unsloth 的 Inkling 2 Mini 指南](https://unsloth.ai/docs/models/inkling-2-mini)
- [llama.cpp 多 GPU 文档](https://github.com/ggml-org/llama.cpp/blob/master/docs/multi-gpu.md)
- llama.cpp issues：[27366](https://github.com/ggml-org/llama.cpp/issues/27366)、[27428](https://github.com/ggml-org/llama.cpp/issues/27428)、[28416](https://github.com/ggml-org/llama.cpp/issues/28416)、[31555](https://github.com/ggml-org/llama.cpp/issues/31555)、[32245](https://github.com/ggml-org/llama.cpp/issues/32245)、[32718](https://github.com/ggml-org/llama.cpp/issues/32718)、[32810](https://github.com/ggml-org/llama.cpp/issues/32810)、[33673](https://github.com/ggml-org/llama.cpp/issues/33673)、[33776](https://github.com/ggml-org/llama.cpp/issues/33776)
- llama.cpp 讨论：[#33899](https://github.com/ggml-org/llama.cpp/discussions/33899)和 [#15396](https://github.com/ggml-org/llama.cpp/discussions/15396)
- llama.cpp PR：[#32694](https://github.com/ggml-org/llama.cpp/pull/32694)和 [#33626](https://github.com/ggml-org/llama.cpp/pull/33626)
- NVIDIA：[CUDA 13.0 发行说明](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-toolkit-release-notes/index.html)和[驱动 580.178.04 支持的芯片列表](https://download.nvidia.com/XFree86/Linux-x86_64/580.178.04/README/supportedchips.html)
- 社区项目：[llama.cpp-v100](https://github.com/1115714829/llama.cpp-v100)、[ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp)（文档 [pascal-volta.md](https://github.com/ikawrakow/ik_llama.cpp/blob/main/docs/pascal-volta.md)）和 [volta-forever](https://github.com/nbald/volta-forever)
- [社区关于 V100 16 GB 上 Qwen4-35B-A3B 的报告](https://batchone.dev/blog/qwen4-35b-a3b-v100/)
