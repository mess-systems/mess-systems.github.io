---
title: "V100 16 GB 与本地推理：测量结果"
date: 2026-12-16T14:00:00+03:00
weight: 25
description: "一篇技术笔记：当前开源模型在一张二手 Tesla V100 16 GB 上的速度，以及推理引擎、内存放置、草稿模型和通过网络连接的第二张显卡带来的影响。"
---

*这是 2026 年 12 月 11 日笔记[《400 美元的 V100 与本地推理：想法、假设和测量计划》](https://mess.systems/zh/blog/local-inference-v100/)的续篇。那篇笔记里是计算、假设和计划，这篇是测量结果。*

## 2026 年 12 月 27 日更新

在 [JetBrains 关于在 16 GB 显卡上以 500k 上下文运行 Inkling-2-Mini 的文章](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/)下的一条评论中，有指向这篇笔记的链接，并提到针对 sm_70 构建的 [JetBrains 的 llama.cpp 分支](https://github.com/JetBrains-Hardware/llama.cpp)在 V100 上比普通 [llama.cpp](https://github.com/ggml-org/llama.cpp) 慢。原因在下文“其他引擎”一节中有说明：构建中有这些内核，但在 Volta 上不会被选中，注意力在 CPU 上计算。下面是之后所做的工作。

这项工作在 [PavelMessSystems/llama.cpp 分支](https://github.com/PavelMessSystems/llama.cpp)中进行，对应 issue [Volta (sm_70) support for KVQ decode and Inkling relative-bias flash attention](https://github.com/PavelMessSystems/llama.cpp/issues/1)。其中记录的原因如下：[Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) 即使在关闭 KVQ 时也会向 flash attention 传入相对位置偏置（relative-position bias）。flash attention 的内核选择器为此要求 Turing MMA（`fattn.cu`），而 KVQ 后端会拒绝任何没有 Ampere MMA 的 GPU（`kvq-attn.cu`）。

补丁为 Volta 增加了 KVQ 路径，并把 Inkling 路由到 Volta 内核（vec 和 MMA-f16）。Turing 及更新架构的路径没有改动。改动涉及 4 个文件，+139/−24。`test-backend-ops` 中加入了更长的 CUDA 测试：原来的测试在 2048 个 key 处停止，低于 decode 的 4096 个 key 阈值。291/291 个 relative-bias 用例和 84/84 个 LSE 用例通过，128 维和 256 维 head 的 KVQ CPU/GPU 等价性测试通过。最终数字记录在 [issue #1 的评论](https://github.com/PavelMessSystems/llama.cpp/issues/1#issuecomment-8105075844)中。代码位于 [`volta-sm70` 分支](https://github.com/PavelMessSystems/llama.cpp/tree/volta-sm70)，改动可在[与 `inkling2-mini-500k` 的对比](https://github.com/PavelMessSystems/llama.cpp/compare/inkling2-mini-500k...volta-sm70)中查看。

关闭 KVQ，Inkling-2-Mini UD-Q3_K_XL，深度 32,768，q8_0 KV 缓存：

| 构建 | pp512，tok/s | tg128，tok/s |
|---|---:|---:|
| 基础分支，注意力在 CPU 上 | 10.67 | 3.87 |
| 普通 llama.cpp，较早记录的运行 | 762.85 | 52.53 |
| `volta-sm70`，最终构建 | 964.62 | 53.23 |

在 V100 16 GB 上开启 `--kvq`，同一模型，完整 prompt，生成 128 个 token（[issue #5](https://github.com/PavelMessSystems/llama.cpp/issues/5)和[结果评论](https://github.com/PavelMessSystems/llama.cpp/issues/5#issuecomment-8105076582)）：

| 深度 | Prefill，tok/s | Decode，tok/s | VRAM 峰值，MiB | 主机 RSS 峰值，MiB | Needle |
|---|---:|---:|---:|---:|---|
| 32,768 | 1,437.88 | 35.35 | 14,393 | 2,182 | 找到 |
| 131,072 | 1,118.85 | 22.97 | 14,407 | 4,207 | 找到 |
| 393,216 | 709.40 | 13.37 | 14,743 | 9,614 | 找到 |
| 500,000 | 617.09 | 11.10 | 15,107 | 11,817 | 找到 |

这里的 needle 是放在 prompt 中间的随机六位数字代码。在深度 500,000 时，prefill 用时 13 分 30 秒，主机 RSS 约 12 GB。Needle 表明在这些深度上能找到该代码；长上下文推理质量没有通过它来测试。

普通 llama.cpp 在这张卡上速度很快，但没有两级缓存时 393,216 的上下文放不下：缓存还差约 6.5 GB（见下文“长上下文”一节）。有了两级缓存和 Volta 路径，500,000 个 token 的上下文可以在 V100 16 GB 上运行。

尚未完成：补丁前后的 perplexity 对比、`skills/code-review/SKILL.md` 和本地 CI（见 [issue #1](https://github.com/PavelMessSystems/llama.cpp/issues/1) 的清单），以及 Ampere 对照运行，目前只测试了 V100（[issue #4](https://github.com/PavelMessSystems/llama.cpp/issues/4)）。Qwen4-35B-A3B 会被 KVQ 模型检查拒绝，该检查只接受 `qwen35` 和 `inkling2` 架构（[issue #3](https://github.com/PavelMessSystems/llama.cpp/issues/3)）。

## 条件

测量在一台家用服务器上进行：两颗 Xeon E5-2696 v3，128 GB DDR4 ECC，两个内存节点（NUMA），一张 Tesla V100 SXM2 16 GB 装在 PCIe 3.0 x16 转接板上，连接到节点 1。Ubuntu 24.04.5，NVIDIA 驱动 580.196.07，CUDA 12.9。主引擎是 llama.cpp 构建 6b6061a68，针对 sm_70 编译。此外还测试了 ik_llama.cpp 294604fa、JetBrains 的 llama.cpp 分支 77ca8d5 和 Strata 16d6fc8，均针对 sm_70 构建。网络实验中的第二张卡：另一台机器上的 RTX 4080 16 GB，桌面占用了它约 2.9 GiB 显存。

测量计划分为九个阶段。所有阶段在三个日历日内完成，即 2026 年 12 月 14-16 日。

速度主要用 llama-bench 测量：pp 表示提示词处理（prompt processing），tg 表示 token 生成。回答用一个任务检查：模型用 Python 写一个函数，把 ISO 8601 格式的时长（例如“P3DT4H5M”）换算成秒，然后在几个示例上运行代码。这只是一个任务，所以它的结果说明的是速度和是否通过这个任务，不能据此评价模型的整体质量。

## 相对于计划测了什么

| 计划阶段 | 测量结果 |
|---|---|
| A. 单张 V100：Qwen4 和 Inkling UD-Q3_K_XL | 已完成。Qwen4 以 UD-IQ4_XS 量化测量，部分专家放在系统内存中。此外还测量了其他已下载的模型 |
| B. 单张 4080 | 这次测量中没有单独的 4080 运行。之前的 4080 测量见[第一篇笔记](https://mess.systems/zh/blog/local-inference-v100/) |
| C. 两张卡，按层切分 | 两张卡通过 llama.cpp 的 RPC 后端经网络组合：V100 在服务器里，4080 在主机里。同一台机器内两张卡之间的按层切分没有测量 |
| D. 固定任务集上的质量 | 没有构建任务集。回答用一个 ISO 8601 时长解析任务检查 |

## 单张 V100 上的模型

| 模型 | 量化与放置 | pp512 / tg128，tok/s | 检查任务 |
|---|---|---|---|
| Inkling-2-Mini | UD-Q3_K_XL，全部在 GPU 上 | 1297 / 64.9 | 通过 |
| Qwen4-35B-A3B | UD-IQ4_XS，12 层的专家在内存中 | 628 / 53.6 | 通过 |
| Qwen4-35B-A3B，ik_llama.cpp | 同上 | 638 / 58.6 | 通过 |
| Inkling-2-Mini | UD-Q4_K_XL，4 层的专家在内存中 | 717 / 43.5 | 即使限制为 24576 也未通过：函数拒绝“P1W” |
| Qwen3.8-3.6-27B blend | IQ4_XS，全部在 GPU 上 | 835 / 41.6 | 通过 |
| Gemma 4 26B-A4B | UD-IQ4_XS，全部在 GPU 上 | 3262 / 112.8 | 限制为 3000 时回答被截断；限制为 24576 时通过 |
| Nemotron-3.5-Lightning | IQ4_XS，8 层的专家在内存中 | 1062 / 98.8 | 限制为 3000 时没有代码；限制为 24576 时通过 |
| Mellum2.1 Thinking | Q4_K_M，全部在 GPU 上 | 3949 / 211.7 | 函数拒绝周（“P1W”） |
| Hy4-flash (219B) | IQ2_XXS，专家在内存中 | 94 / 8.3 | 3000 个 token 内没有写出函数 |

第一篇笔记对单张 V100 的预期是：Qwen4 在 Q4_K_XL 加 MTP 下约 40-50 tok/s，Inkling Q3 约 40-60 tok/s。实测：Qwen4 在 UD-IQ4_XS 不用草稿时 53.6 tok/s，Inkling Q3 64.9 tok/s。量化和条件与计算时不同，所以这只是数量级上的比较。

在第 4 阶段，九个模型以 3000 token 的限制接受检查，其中七个的回答在这个限制处被截断。以 24576 的限制重跑时，Gemma 4 26B、Sage-A1.5 和 Lightning 完成了回答并通过了任务。最快的小模型（Mellum 约 212 tok/s，Nano 约 199，Agents-A1 约 175）在这个任务的时长解析上出了错。单个任务的结果，尤其是在较短的 token 限制下，很难说明模型质量，所以这里不给出基于这些检查的模型取舍决定。

## 投机解码

草稿（单独的小模型 DSpark 或 DFlash，或者内置的 MTP 头）在能与主模型一起放进显存的情况下，把生成速度提高了 1.1-1.7 倍：

| 主模型与草稿 | 无草稿 → 有草稿，tok/s |
|---|---|
| Inkling Q3 + DSpark | 62.4 → 79.5 |
| 27B blend + DFlash2 | 40.9 → 58.9 |
| Qwen3.6-27B，MTP | 41.4 → 68.7 |
| GigaChat4，MTP | 35.4 → 53.4 |
| Bolt + DFlash | 109.5 → 152.6 |

对于 Inkling Q4，在最快的卸载设置下草稿放不下。卸载更多时它给出 32.3 tok/s，而在快速设置下不用草稿是 41.7。Lightning 加 MTP、12 层专家在内存中时为 84.3 tok/s，不用草稿、8 层时为 98.8。

## NUMA 内存放置

12 月 14 日，Qwen4 的 12 层专家放在显卡所在节点的内存中时约 42 tok/s，放在另一个节点时约 54。当时显卡所在节点只剩约 2.2 GB 空闲内存，并且同时在进行编译。12 月 15 日在两个节点都有空闲内存的情况下干净地重复测量，结果相反：显卡所在节点，18 个线程，54.3 tok/s；另一个节点，18 个线程，41.5 tok/s。

根据这组矩阵，生成速度取决于 CPU 线程运行在哪个节点，而提示词处理取决于专家权重的内存在哪个节点。这是一个工作假设，没有用内存控制器计数器验证。对 Qwen4 选择了显卡所在节点和 18 个线程。

125B 模型约占 52 GiB，而显卡所在节点约有 64 GB。如果允许内存溢出到另一个节点（preferred=1 模式），普通 llama.cpp 上的生成速度从约 14 提高到 17-18 tok/s。

## 长上下文

Inkling Q3 使用 q8_0 缓存：32,768 个 token 时 pp512 为 763，tg128 为 52.5 tok/s。131,072 的上下文可以加载，但在默认批大小下计算缓冲区内存不足；批大小为 256 时处理 342 tok/s，生成 40.8 tok/s。393,216 的上下文放不下：缓存还差约 6.5 GB。Qwen4 在 12 层专家放在内存中时可加载最多 110,592 个 token 的上下文，16 层时最多 208,896。这只是加载检查，这种长度下的速度和质量没有测量。

## 其他引擎

**JetBrains 的 llama.cpp 分支**，构建 77ca8d5，针对 sm_70，Inkling Q3：

| 深度 | 普通 llama.cpp，pp / tg | 分支，pp / tg |
|---|---|---|
| 0 | 1294 / 59.8 | 265 / 42.9 |
| 8,192 | 1045 / 56.9 | 43.6 / 12.3 |
| 32,768 | 763 / 52.5 | 10.7 / 3.9 |

构建中包含两级缓存和注意力的内核，但不会被选中：两级注意力从 Ampere 开始启用，而带有该模型位置表的注意力从 Turing 开始启用。因此注意力在 CPU 上计算，在深度 8192 时该分支的 GPU 利用率中位数为 9%。这只适用于这个 sm_70 构建。

**ik_llama.cpp**：Qwen4 在深度 0 时为 58.6 tok/s，同一会话中普通 llama.cpp 为 53.4；在 8K 和 32K 时几乎相同（49.7 对 50.1，47.3 对 48.3）。Inkling Q3 在 ik 上更慢：深度 0 时 52.8 对 59.7，8K 时 43.9 对 56.9；32K 时 ik 无法创建上下文。

## 125B 模型与 Strata

Qwen3.8-Flash-Next，UD-IQ3_XXS，83.6 GB。

| 设置 | 4K | 16K | 32K |
|---|---:|---:|---:|
| 普通 llama.cpp，preferred=1，生成，tok/s | 17.4 | 17.9 | 17.3 |
| Strata 加 MTP，重复短语，tok/s | 42.0 | 35.9 | 47.9 |
| Strata 不用 MTP 文件，仅 lookup，重复短语，tok/s | 53 | 80 | 100 |

在普通请求上使用 MTP：代码 36.4 tok/s（接受 52% 的草稿），文本 34.5 tok/s（接受 53%）。在重复短语上约有 95% 的草稿被接受，所以那里的速度高于普通文本。这个软件包无法完全关闭草稿：它要求草稿深度不小于 2，因此目前还无法分离出草稿在速度中所占的份额。Strata 上的检查任务：函数拒绝了“P1W”。

125B 模型和 Strata 引擎仍在继续研究中。

## Strata 上的 Qwen4 Compact 和 Inkling

| Strata 上的模型 | 512 | 4K | 16K | 32K |
|---|---:|---:|---:|---:|
| Qwen4 Compact 加 MTP，重复短语 | 162 | 131 | 132 | 136 |
| Qwen4 Compact 不用 MTP，重复短语 | 92 | 90 | 90 | 89 |
| Inkling Q3，关闭草稿 | 70.6 | 67.9 | 63.9 | 59.6 |
| Inkling Q4，文件大于显存 | 46.6 | 56 | 51 | 18 |

Qwen4 Compact 在使用聊天模板的普通请求上：代码约 100 tok/s，文本约 84 tok/s。Strata 的 Qwen4 Compact 和我们的 Qwen4 UD-IQ4_XS 是不同的文件和不同的量化，所以它们的速度不直接比较。我们的 Qwen4 UD-IQ4_XS 没有在 Strata 上运行。同一个文件的 Inkling Q3 在普通 llama.cpp 上约为 64.9 tok/s。

## 通过网络连接的两张卡

**第 8 阶段。** Qwen4 UD-IQ4_XS，12 层专家在内存中，在 V100 和 4080 之间按层平均切分：

| | pp512 | tg128 |
|---|---:|---:|
| 单张 V100 | 628 | 53.6 |
| V100 + 4080 经网络 | 288.6 | 28.3 |

变慢的原因尚未确定。Qwen4 在部分专家放在内存中时可以装进单张 V100，所以这个阶段测量的是切分的代价。

**第 9 阶段。** 稠密模型 Qwen3.8-27B Q8_0，27.05 GiB：

| 设置 | pp | tg |
|---|---:|---:|
| 单张 V100，全部层 | 未能加载 | 未能加载 |
| 单张 V100，32 层在 GPU 上 | 204 | 0.98 |
| 两张卡，提示词 512 | 933 | 23.3 |
| 两张卡，提示词 4096 | 989 | 23.0 |

16K 和 32K 上下文在两张卡上放不下：4080 分别差 599 和 896 MiB。Inkling Q4 在平均切分下未能在两张卡上加载：V100 上请求了一个 15.49 GiB 的缓冲区，而它无法在两张卡之间切分。两台机器之间的 ping 在第 8 阶段为 1.17 ms，在第 9 阶段为 0.27 ms。

在模型装不进一张卡的情况下，两张卡的合并显存带来了收益：约 23 tok/s，而当同一模型的部分层由 CPU 计算时约为 1 tok/s。

## 推理级别

Qwen4，同一个任务，限制 24576，temperature 0：

| 级别 | 任务结果 | 推理 token | 回答 token | 时间 |
|---|---|---:|---:|---:|
| low | 函数拒绝了示例“P3DT4H5M”本身 | 1455 | 1221 | 67 s |
| high | 通过，7 个测试 | 1637 | 1035 | 67 s |

作为对比，JetBrains 的内部基准测试有一个数字：Qwen4 LOW 57.0% 对 XHIGH 49.0%。这是他们的测量，这里没有重复。我们的运行只用了一个任务，并且只在 low 和 high 两个级别上，所以它既不能证实也不能否定那个结果。

## 结论

- 在单张 V100 16 GB 上，MoE 模型的速度为 50-65 tok/s：Qwen4-35B-A3B 在 llama.cpp 上 53.6 tok/s，在 ik_llama.cpp 上 58.6，Inkling Q3 64.9 tok/s。
- 引擎和内存放置会明显改变速度。Strata 让 125B 模型在重复短语上达到 36-48 tok/s，在普通请求上 34-36，而普通 llama.cpp 上为 17-18。绑定内存节点使 Qwen4 的生成速度从 41.5 变为 54.3 tok/s。
- 草稿如果能放进显存，可以把生成速度提高 1.1-1.7 倍。草稿的接受比例取决于文本。
- 对于一张卡装不下的模型，通过网络连接的两张卡是有用的。
- 针对旧架构构建的引擎可能选不中已有的内核，就像 JetBrains 分支的 sm_70 构建那样。

## 下一步

这些测量是第一轮尝试。它们显示了哪些模型和引擎能在 V100 上运行，以及速度如何。质量只用一个任务检查，即 ISO 8601 时长解析。

接下来需要一套真正的质量评估方法：采用现成的正式评估方法，或者自己构建一套。为此值得观察真实的日常任务，挑选那些能变成有明确正确结果判据的基准测试的任务，把它们组成可重复的集合，再用它测试在速度上表现好的模型。已经有了一个开端：11 月 22 日为同一目标建立的本地模型评估实验室。

技术问题放在第二位，排在方法之后：磁盘空间、两张卡上的长上下文、以不同切分方式通过网络运行 Inkling、Colibri 和 Avalon 引擎。

## 来源与项目

**推理引擎**

- [llama.cpp](https://github.com/ggml-org/llama.cpp)：主要引擎，构建版本 [6b6061a68](https://github.com/ggml-org/llama.cpp/commit/6b6061a68)。速度主要由同一项目中的 [llama-bench](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md) 测量，两张显卡通过 llama.cpp 的 [RPC 后端](https://github.com/ggml-org/llama.cpp/blob/master/tools/rpc/README.md) 连接。GigaChat4 使用来自 [PR #32767](https://github.com/ggml-org/llama.cpp/pull/32767) 的构建。
- [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp)，构建版本 [294604fa](https://github.com/ikawrakow/ik_llama.cpp/commit/294604fa5941a2512d2cde14d8374103b9104eea)。
- [JetBrains 的 llama.cpp 分支](https://github.com/JetBrains-Hardware/llama.cpp)，分支 [inkling2-mini-500k](https://github.com/JetBrains-Hardware/llama.cpp/tree/inkling2-mini-500k)，构建版本 [77ca8d5](https://github.com/JetBrains-Hardware/llama.cpp/commit/77ca8d537bdba8ef3216596e7c84bdebed858b76)。两级缓存的说明见 [JetBrains 关于在 16 GB 显卡上以 500k 上下文运行 Inkling-2-Mini 的文章](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/)。
- [Strata](https://github.com/Niko1221/Strata)，构建版本 [16d6fc8](https://github.com/Niko1221/Strata/commit/16d6fc8)。

**模型**

| 笔记中的模型 | 模型卡片 | 使用的文件 |
|---|---|---|
| Inkling-2-Mini | [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) | [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF)，UD-Q3_K_XL 和 UD-Q4_K_XL |
| Inkling 的 DSpark | | 来自 [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) 的 DSpark Q8_0 草稿模型 |
| Qwen4-35B-A3B | [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)，UD-IQ4_XS |
| Qwen4 Compact | | [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata) |
| Qwen3.8-3.6-27B blend | [JetBrains/Qwen3.8-3.6-27B-blend](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend) | [JetBrains/Qwen3.8-3.6-27B-blend-GGUF](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend-GGUF)，IQ4_XS |
| blend 的 DFlash2 | [JetBrains/Qwen3.8-3.6-27B-blend-DFlash2](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend-DFlash2) | |
| Gemma 4 26B-A4B | [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it) | [unsloth/gemma-4-26B-A4B-it-GGUF](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF)，UD-IQ4_XS |
| Nemotron-3.5-Lightning | [nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16) | [bartowski/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF](https://huggingface.co/bartowski/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF)，IQ4_XS |
| Mellum2.1 Thinking | [JetBrains/Mellum2.1-12B-A2.5B-Thinking](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking) | [JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF)，Q4_K_M |
| Hy4-flash | [tencent/Hy4-flash](https://huggingface.co/tencent/Hy4-flash) | [bartowski/Hy4-flash-GGUF](https://huggingface.co/bartowski/Hy4-flash-GGUF)，IQ2_XXS |
| Sage-A1.5 | [InternScience/Sage-A1.5](https://huggingface.co/InternScience/Sage-A1.5) | [mradermacher/Sage-A1.5-i1-GGUF](https://huggingface.co/mradermacher/Sage-A1.5-i1-GGUF)，IQ4_XS |
| Nano（Nemotron-3-Nano-4B） | [nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16) | [nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF)，Q4_K_M |
| Agents-A1 | [InternScience/Agents-A1-4B](https://huggingface.co/InternScience/Agents-A1-4B) | [InternScience/Agents-A1-4B-Q4_K_M-GGUF](https://huggingface.co/InternScience/Agents-A1-4B-Q4_K_M-GGUF) |
| Qwen3.6-27B | [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B) | [unsloth/Qwen3.6-27B-MTP-GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-MTP-GGUF)，Q4_K_S |
| GigaChat4 | [ai-sage/GigaChat4-37B-A4B](https://huggingface.co/ai-sage/GigaChat4-37B-A4B) | [ai-sage/GigaChat4-37B-A4B-GGUF](https://huggingface.co/ai-sage/GigaChat4-37B-A4B-GGUF)，Q4_K_M |
| Bolt（Nemotron-3.5-Bolt-E4B） | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-BF16) | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB)，Q4_K_M |
| Bolt 的 DFlash | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB-DFlash](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB-DFlash) | |
| Qwen3.8-Flash-Next（125B） | [Qwen/Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) | [unsloth/Qwen3.8-Flash-Next-GGUF](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF)，UD-IQ3_XXS |
| Qwen3.8-27B | [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) | [unsloth/Qwen3.8-27B-GGUF](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF)，Q8_0 |

**推理强度对比**

JetBrains 的数字“Qwen4 LOW 57.0% 对 XHIGH 49.0%”来自 [JetBrains 的 Nick Frolov 在 LinkedIn 上的帖子](https://www.linkedin.com/posts/nfrolov_qwen4-35b-a3b-is-the-best-local-model-weve-activity-7535302689199452160-4Kxq)中的图表，该帖介绍了 Junie Local 的 100 个任务内部基准测试。

**2026 年 12 月 27 日更新**

- [PavelMessSystems/llama.cpp 分支](https://github.com/PavelMessSystems/llama.cpp)，分支 [`volta-sm70`](https://github.com/PavelMessSystems/llama.cpp/tree/volta-sm70)。
- [Issue #1: Volta (sm_70) support for KVQ decode and Inkling relative-bias flash attention](https://github.com/PavelMessSystems/llama.cpp/issues/1)，[关闭 KVQ 时的最终数字](https://github.com/PavelMessSystems/llama.cpp/issues/1#issuecomment-8105075844)。
- [Issue #5: 384K and 500K context on V100](https://github.com/PavelMessSystems/llama.cpp/issues/5)，[开启 KVQ 时的结果](https://github.com/PavelMessSystems/llama.cpp/issues/5#issuecomment-8105076582)。
- [Issue #3: Qwen4-35B-A3B (`qwen4exp`) is rejected by the KVQ model check](https://github.com/PavelMessSystems/llama.cpp/issues/3)。
- [Issue #4: Ampere+ control run (no regression)](https://github.com/PavelMessSystems/llama.cpp/issues/4)。
