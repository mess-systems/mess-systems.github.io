---
title: "V100 16 GB and local inference: measurement results"
date: 2026-12-16T14:00:00+03:00
weight: 25
description: "A technical note: the speed of current open models on a used Tesla V100 16 GB, and the effect of the engine, memory placement, draft models and a second card over the network."
---

*A follow-up to the note [“V100 for $400 and local inference: idea, hypothesis and measurement plan”](https://mess.systems/blog/local-inference-v100/) from December 11, 2026. That note had the calculations, the hypothesis and the plan. This one has the measurement results.*

## Update of December 27, 2026

A comment on the [JetBrains article on running Inkling-2-Mini with 500k context on a 16 GB GPU](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/) linked to this note and said that the [JetBrains fork of llama.cpp](https://github.com/JetBrains-Hardware/llama.cpp), built for sm_70, was slower on the V100 than plain [llama.cpp](https://github.com/ggml-org/llama.cpp). The cause is described below, in the “Other engines” section: the kernels are in the build, but they are not selected on Volta, and attention is computed on the CPU. What was done after that is described below.

The work was done in the [PavelMessSystems/llama.cpp fork](https://github.com/PavelMessSystems/llama.cpp), in the issue [Volta (sm_70) support for KVQ decode and Inkling relative-bias flash attention](https://github.com/PavelMessSystems/llama.cpp/issues/1). The cause is recorded there as follows: [Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) passes a relative-position bias to flash attention even with KVQ off. The flash attention kernel selector required Turing MMA for it (`fattn.cu`), and the KVQ backend rejected every GPU without Ampere MMA (`kvq-attn.cu`).

The patch adds a KVQ path for Volta and routes Inkling to the Volta kernels (vec and MMA-f16). The paths for Turing and newer architectures were not changed. The change is 4 files, +139/−24. Longer CUDA tests were added to `test-backend-ops`: the old ones stopped at 2048 keys, below the 4096-key decode threshold. 291/291 relative-bias cases and 84/84 LSE cases pass, and KVQ CPU/GPU equivalence passes for 128- and 256-dim heads. The final numbers are recorded in the [comment on issue #1](https://github.com/PavelMessSystems/llama.cpp/issues/1#issuecomment-8105075844). The code is in the [`volta-sm70` branch](https://github.com/PavelMessSystems/llama.cpp/tree/volta-sm70); the changes are visible in the [comparison with `inkling2-mini-500k`](https://github.com/PavelMessSystems/llama.cpp/compare/inkling2-mini-500k...volta-sm70).

KVQ off, Inkling-2-Mini UD-Q3_K_XL, depth 32,768, q8_0 KV cache:

| Build | pp512, tok/s | tg128, tok/s |
|---|---:|---:|
| Base fork, attention on the CPU | 10.67 | 3.87 |
| Plain llama.cpp, earlier recorded run | 762.85 | 52.53 |
| `volta-sm70`, final build | 964.62 | 53.23 |

With `--kvq` on, on the V100 16 GB, the same model, full prompts, 128 generated tokens ([issue #5](https://github.com/PavelMessSystems/llama.cpp/issues/5) and the [comment with the results](https://github.com/PavelMessSystems/llama.cpp/issues/5#issuecomment-8105076582)):

| Depth | Prefill, tok/s | Decode, tok/s | Peak VRAM, MiB | Peak host RSS, MiB | Needle |
|---|---:|---:|---:|---:|---|
| 32,768 | 1,437.88 | 35.35 | 14,393 | 2,182 | found |
| 131,072 | 1,118.85 | 22.97 | 14,407 | 4,207 | found |
| 393,216 | 709.40 | 13.37 | 14,743 | 9,614 | found |
| 500,000 | 617.09 | 11.10 | 15,107 | 11,817 | found |

The needle here is a random six-digit code placed in the middle of the prompt. At depth 500,000, prefill took 13 min 30 s, and host RSS was about 12 GB. The needle shows that the code is found at these depths; long-context reasoning quality was not tested by it.

Plain llama.cpp is fast on this card, but without the two-level cache a 393,216 context did not fit: about 6.5 GB was missing for the cache (the “Long context” section below). With the two-level cache and the Volta path, a 500,000-token context runs on the V100 16 GB.

Not done yet: perplexity before and after the patch, `skills/code-review/SKILL.md` and local CI (the checklist in [issue #1](https://github.com/PavelMessSystems/llama.cpp/issues/1)), and an Ampere control run; only the V100 has been tested so far ([issue #4](https://github.com/PavelMessSystems/llama.cpp/issues/4)). Qwen4-35B-A3B is rejected by the KVQ model check, which accepts only the `qwen35` and `inkling2` architectures ([issue #3](https://github.com/PavelMessSystems/llama.cpp/issues/3)).

## Setup

The measurements ran on a home server: two Xeon E5-2696 v3, 128 GB DDR4 ECC, two memory nodes (NUMA), a Tesla V100 SXM2 16 GB on a PCIe 3.0 x16 adapter board, attached to node 1. Ubuntu 24.04.5, NVIDIA driver 580.196.07, CUDA 12.9. The main engine was llama.cpp build 6b6061a68, compiled for sm_70. Besides it, ik_llama.cpp 294604fa, the JetBrains fork of llama.cpp 77ca8d5 and Strata 16d6fc8 were tested, all built for sm_70. The second card in the network experiments: an RTX 4080 16 GB in a separate machine, where the desktop takes about 2.9 GiB of its memory.

The measurement plan was laid out in nine stages. All stages were completed in three calendar days, December 14-16, 2026.

Speed was measured mostly with llama-bench: pp means prompt processing, tg means token generation. Answers were checked with one task: the model writes a Python function that converts an ISO 8601 duration (for example, “P3DT4H5M”) into seconds, and the code is run on several examples. It is a single task, so its result says something about speed and about passing this task, and the overall quality of a model is not judged by it.

## What was measured against the plan

| Plan phase | What the measurements produced |
|---|---|
| A. V100 alone: Qwen4 and Inkling UD-Q3_K_XL | Done. Qwen4 was measured in the UD-IQ4_XS quant with part of the experts in system RAM. Other downloaded models were measured as well |
| B. 4080 alone | There is no separate 4080 run in these measurements. The earlier 4080 measurement is in the [first note](https://mess.systems/blog/local-inference-v100/) |
| C. Pair of cards, layer split | The pair was assembled over the network through the llama.cpp RPC backend: the V100 in the server, the 4080 in the main machine. A layer split between two cards in one machine was not measured |
| D. Quality on a fixed task set | No task set was assembled. Answers were checked with one ISO 8601 duration parsing task |

## Models on a single V100

| Model | Quant and placement | pp512 / tg128, tok/s | Check task |
|---|---|---|---|
| Inkling-2-Mini | UD-Q3_K_XL, fully on GPU | 1297 / 64.9 | passed |
| Qwen4-35B-A3B | UD-IQ4_XS, experts of 12 layers in RAM | 628 / 53.6 | passed |
| Qwen4-35B-A3B on ik_llama.cpp | same | 638 / 58.6 | passed |
| Inkling-2-Mini | UD-Q4_K_XL, experts of 4 layers in RAM | 717 / 43.5 | failed even with a 24576 limit: the function rejects “P1W” |
| Qwen3.8-3.6-27B blend | IQ4_XS, fully on GPU | 835 / 41.6 | passed |
| Gemma 4 26B-A4B | UD-IQ4_XS, fully on GPU | 3262 / 112.8 | with a 3000 limit the answer was cut off; with 24576 it passed |
| Nemotron-3.5-Lightning | IQ4_XS, experts of 8 layers in RAM | 1062 / 98.8 | with a 3000 limit there was no code; with 24576 it passed |
| Mellum2.1 Thinking | Q4_K_M, fully on GPU | 3949 / 211.7 | the function rejects weeks (“P1W”) |
| Hy4-flash (219B) | IQ2_XXS, experts in RAM | 94 / 8.3 | no function was produced within 3000 tokens |

The expectation from the first note for a single V100 was about 40-50 tok/s for Qwen4 in Q4_K_XL with MTP and about 40-60 tok/s for Inkling Q3. Measured: 53.6 tok/s for Qwen4 in UD-IQ4_XS without drafts and 64.9 tok/s for Inkling Q3. The quants and conditions differ from the calculated ones, so this is an order-of-magnitude comparison.

At stage 4, nine models were checked with a 3000-token limit, and for seven of them the answer was cut off at that limit. On a rerun with a 24576 limit, Gemma 4 26B, Sage-A1.5 and Lightning reached the end and passed the task. The fastest small models (Mellum about 212 tok/s, Nano about 199, Agents-A1 about 175) made mistakes in duration parsing on this task. The result of one task, especially with a short token limit, says little about model quality, so no decisions about models based on these checks are given here.

## Speculative decoding

A draft (a separate small DSpark or DFlash model, or a built-in MTP head) sped up generation by 1.1-1.7x where it fit in memory next to the main model:

| Main model and draft | Without draft → with draft, tok/s |
|---|---|
| Inkling Q3 + DSpark | 62.4 → 79.5 |
| 27B blend + DFlash2 | 40.9 → 58.9 |
| Qwen3.6-27B, MTP | 41.4 → 68.7 |
| GigaChat4, MTP | 35.4 → 53.4 |
| Bolt + DFlash | 109.5 → 152.6 |

For Inkling Q4, the draft did not fit next to the fastest offload setting. With more offload it gave 32.3 tok/s, while without a draft at the fast setting it was 41.7. Lightning with MTP and experts of 12 layers in RAM gave 84.3 tok/s, and without a draft at 8 layers 98.8.

## NUMA memory placement

On December 14, Qwen4 with experts of 12 layers in RAM on the GPU's node gave about 42 tok/s, and on the other node about 54. At that moment about 2.2 GB was free on the GPU's node, and a build was running in parallel. On December 15, a clean repeat with free memory on both nodes showed the opposite picture: GPU's node, 18 threads, 54.3 tok/s; other node, 18 threads, 41.5 tok/s.

According to this matrix, generation depends on the node where the CPU threads run, and prompt processing on the node where the expert memory lives. This is a working hypothesis; it was not checked with memory controller counters. For Qwen4, the GPU's node and 18 threads were chosen.

The 125B model takes about 52 GiB, and the GPU's node has about 64 GB. When memory was allowed to spill to the other node (preferred=1 mode), generation on plain llama.cpp went up from about 14 to 17-18 tok/s.

## Long context

Inkling Q3 with a q8_0 cache: at 32,768 tokens, pp512 763 and tg128 52.5 tok/s. A 131,072 context loads, but with the default batch size there was not enough memory for the compute buffer; with a batch of 256, processing was 342 tok/s and generation 40.8 tok/s. A 393,216 context did not fit: about 6.5 GB short for the cache. For Qwen4, with experts of 12 layers in RAM, a context of up to 110,592 tokens loaded, and with 16 layers up to 208,896. This is a load check; speed and quality at that length were not measured.

## Other engines

**The JetBrains fork of llama.cpp**, build 77ca8d5 for sm_70, Inkling Q3:

| Depth | Plain llama.cpp, pp / tg | Fork, pp / tg |
|---|---|---|
| 0 | 1294 / 59.8 | 265 / 42.9 |
| 8,192 | 1045 / 56.9 | 43.6 / 12.3 |
| 32,768 | 763 / 52.5 | 10.7 / 3.9 |

The build contains the two-level cache and attention kernels, but they are not selected: two-level attention is enabled starting with Ampere, and attention with this model's position table starting with Turing. So attention is computed on the CPU, and at depth 8192 the fork's median GPU utilization is 9%. This applies to this particular sm_70 build.

**ik_llama.cpp**: Qwen4 at depth 0 gives 58.6 tok/s versus 53.4 for plain llama.cpp in the same session, and at 8K and 32K almost the same (49.7 versus 50.1 and 47.3 versus 48.3). Inkling Q3 is slower on ik: 52.8 versus 59.7 at depth 0 and 43.9 versus 56.9 at 8K; at 32K the context could not be created in ik.

## The 125B model and Strata

Qwen3.8-Flash-Next, UD-IQ3_XXS, 83.6 GB.

| Setting | 4K | 16K | 32K |
|---|---:|---:|---:|
| Plain llama.cpp, preferred=1, generation, tok/s | 17.4 | 17.9 | 17.3 |
| Strata with MTP, repeated phrase, tok/s | 42.0 | 35.9 | 47.9 |
| Strata without the MTP file, lookup only, repeated phrase, tok/s | 53 | 80 | 100 |

On ordinary requests with MTP: code 36.4 tok/s (52% of drafts accepted), text 34.5 tok/s (53% accepted). On a repeated phrase about 95% of drafts are accepted, so the speed there is higher than on ordinary text. Drafts cannot be fully turned off in this package: it requires a draft depth of at least 2, so the share of drafts in the speed cannot be separated yet. Check task on Strata: the function rejected “P1W”.

The 125B model and the Strata engine remain in progress.

## Strata on Qwen4 Compact and Inkling

| Model on Strata | 512 | 4K | 16K | 32K |
|---|---:|---:|---:|---:|
| Qwen4 Compact with MTP, repeated phrase | 162 | 131 | 132 | 136 |
| Qwen4 Compact without MTP, repeated phrase | 92 | 90 | 90 | 89 |
| Inkling Q3, drafts off | 70.6 | 67.9 | 63.9 | 59.6 |
| Inkling Q4, file larger than the card | 46.6 | 56 | 51 | 18 |

Qwen4 Compact on ordinary requests with a chat template: code about 100 tok/s, text about 84 tok/s. Strata's Qwen4 Compact and our Qwen4 UD-IQ4_XS are different files and different quants, so their speeds are not directly compared. Our Qwen4 UD-IQ4_XS was not run on Strata. Inkling Q3 on plain llama.cpp gave about 64.9 tok/s on the same file.

## Two cards over the network

**Stage 8.** Qwen4 UD-IQ4_XS, experts of 12 layers in RAM, an even layer split between the V100 and the 4080:

| | pp512 | tg128 |
|---|---:|---:|
| Single V100 | 628 | 53.6 |
| V100 + 4080 over the network | 288.6 | 28.3 |

The cause of the slowdown has not been established. Qwen4 fits on a single V100 with part of the experts in RAM, so this stage measured the cost of splitting.

**Stage 9.** Dense Qwen3.8-27B Q8_0, 27.05 GiB:

| Setting | pp | tg |
|---|---:|---:|
| Single V100, all layers | did not load | did not load |
| Single V100, 32 layers on GPU | 204 | 0.98 |
| Two cards, prompt 512 | 933 | 23.3 |
| Two cards, prompt 4096 | 989 | 23.0 |

16K and 32K contexts did not fit on the pair: the 4080 was 599 and 896 MiB short. Inkling Q4 did not load on the pair with an even split: a single 15.49 GiB buffer was requested on the V100, and it cannot be split between cards. The ping between the machines was 1.17 ms at stage 8 and 0.27 ms at stage 9.

The combined memory of two cards paid off where the model does not fit in one card: about 23 tok/s versus about 1 tok/s when the CPU computes part of the layers of the same model.

## Reasoning level

Qwen4, the same task, limit 24576, temperature 0:

| Level | Task result | Reasoning tokens | Answer tokens | Time |
|---|---|---:|---:|---:|
| low | the function rejected the example “P3DT4H5M” itself | 1455 | 1221 | 67 s |
| high | passed, 7 tests | 1637 | 1035 | 67 s |

For comparison, there is a number from JetBrains' internal benchmark: Qwen4 LOW 57.0% versus XHIGH 49.0%. That is their measurement, and it was not repeated here. Our run was done on one task and at the low and high levels, so it neither confirms nor refutes that result.

## Conclusions

- On a single V100 16 GB, MoE models run at 50-65 tok/s: Qwen4-35B-A3B 53.6 tok/s on llama.cpp and 58.6 on ik_llama.cpp, Inkling Q3 64.9 tok/s.
- The engine and memory placement change speed noticeably. Strata gave the 125B model 36-48 tok/s on a repeated phrase and 34-36 on ordinary requests versus 17-18 on plain llama.cpp. Binding to a memory node changes Qwen4 generation from 41.5 to 54.3 tok/s.
- Drafts speed up generation by 1.1-1.7x if they fit in memory. The share of accepted drafts depends on the text.
- Two cards over the network are useful for a model that does not fit in one card.
- An engine build for an old architecture may fail to select the kernels it has, as in the JetBrains fork build for sm_70.

## Next

These measurements were a first pass. They showed which models and engines work on the V100 and at what speed. Quality was checked with one task, ISO 8601 duration parsing.

What is needed next is a real quality evaluation method: take existing formal evaluation methods or build my own. For that, it makes sense to look at real everyday tasks and pick those that can be turned into a benchmark with a clear sign of a correct result, assemble a repeatable set from them and run the models that did well on speed through it. There is already a start: the local model evaluation lab, set up on November 22 with the same goal.

Technical questions stay secondary, after the method: disk space, long context on two cards, Inkling over the network with a different split, the Colibri and Avalon engines.

## Sources and projects

**Engines**

- [llama.cpp](https://github.com/ggml-org/llama.cpp), the main engine, build [6b6061a68](https://github.com/ggml-org/llama.cpp/commit/6b6061a68). Speed was measured with [llama-bench](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md) from the same project, and the two cards were connected through the llama.cpp [RPC backend](https://github.com/ggml-org/llama.cpp/blob/master/tools/rpc/README.md). GigaChat4 ran on a build from [PR #32767](https://github.com/ggml-org/llama.cpp/pull/32767).
- [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp), build [294604fa](https://github.com/ikawrakow/ik_llama.cpp/commit/294604fa5941a2512d2cde14d8374103b9104eea).
- [JetBrains fork of llama.cpp](https://github.com/JetBrains-Hardware/llama.cpp), branch [inkling2-mini-500k](https://github.com/JetBrains-Hardware/llama.cpp/tree/inkling2-mini-500k), build [77ca8d5](https://github.com/JetBrains-Hardware/llama.cpp/commit/77ca8d537bdba8ef3216596e7c84bdebed858b76). How the two-tier cache works: [JetBrains article on running Inkling-2-Mini with 500k context on a 16 GB GPU](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/).
- [Strata](https://github.com/Niko1221/Strata), build [16d6fc8](https://github.com/Niko1221/Strata/commit/16d6fc8).

**Models**

| Model in the note | Model card | File used |
|---|---|---|
| Inkling-2-Mini | [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) | [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF), UD-Q3_K_XL and UD-Q4_K_XL |
| DSpark for Inkling | | DSpark Q8_0 drafter from [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) |
| Qwen4-35B-A3B | [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), UD-IQ4_XS |
| Qwen4 Compact | | [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata) |
| Qwen3.8-3.6-27B blend | [JetBrains/Qwen3.8-3.6-27B-blend](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend) | [JetBrains/Qwen3.8-3.6-27B-blend-GGUF](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend-GGUF), IQ4_XS |
| DFlash2 for blend | [JetBrains/Qwen3.8-3.6-27B-blend-DFlash2](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend-DFlash2) | |
| Gemma 4 26B-A4B | [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it) | [unsloth/gemma-4-26B-A4B-it-GGUF](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF), UD-IQ4_XS |
| Nemotron-3.5-Lightning | [nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16) | [bartowski/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF](https://huggingface.co/bartowski/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF), IQ4_XS |
| Mellum2.1 Thinking | [JetBrains/Mellum2.1-12B-A2.5B-Thinking](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking) | [JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF), Q4_K_M |
| Hy4-flash | [tencent/Hy4-flash](https://huggingface.co/tencent/Hy4-flash) | [bartowski/Hy4-flash-GGUF](https://huggingface.co/bartowski/Hy4-flash-GGUF), IQ2_XXS |
| Sage-A1.5 | [InternScience/Sage-A1.5](https://huggingface.co/InternScience/Sage-A1.5) | [mradermacher/Sage-A1.5-i1-GGUF](https://huggingface.co/mradermacher/Sage-A1.5-i1-GGUF), IQ4_XS |
| Nano (Nemotron-3-Nano-4B) | [nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16) | [nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF), Q4_K_M |
| Agents-A1 | [InternScience/Agents-A1-4B](https://huggingface.co/InternScience/Agents-A1-4B) | [InternScience/Agents-A1-4B-Q4_K_M-GGUF](https://huggingface.co/InternScience/Agents-A1-4B-Q4_K_M-GGUF) |
| Qwen3.6-27B | [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B) | [unsloth/Qwen3.6-27B-MTP-GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-MTP-GGUF), Q4_K_S |
| GigaChat4 | [ai-sage/GigaChat4-37B-A4B](https://huggingface.co/ai-sage/GigaChat4-37B-A4B) | [ai-sage/GigaChat4-37B-A4B-GGUF](https://huggingface.co/ai-sage/GigaChat4-37B-A4B-GGUF), Q4_K_M |
| Bolt (Nemotron-3.5-Bolt-E4B) | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-BF16) | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB), Q4_K_M |
| DFlash for Bolt | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB-DFlash](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB-DFlash) | |
| Qwen3.8-Flash-Next (125B) | [Qwen/Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) | [unsloth/Qwen3.8-Flash-Next-GGUF](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF), UD-IQ3_XXS |
| Qwen3.8-27B | [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) | [unsloth/Qwen3.8-27B-GGUF](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF), Q8_0 |

**Reasoning effort comparison**

The JetBrains figure "Qwen4 LOW 57.0% against XHIGH 49.0%" comes from the chart in [Nick Frolov's (JetBrains) LinkedIn post](https://www.linkedin.com/posts/nfrolov_qwen4-35b-a3b-is-the-best-local-model-weve-activity-7535302689199452160-4Kxq) about the 100-task internal Junie Local benchmark.

**Update of December 27, 2026**

- [PavelMessSystems/llama.cpp fork](https://github.com/PavelMessSystems/llama.cpp), branch [`volta-sm70`](https://github.com/PavelMessSystems/llama.cpp/tree/volta-sm70).
- [Issue #1: Volta (sm_70) support for KVQ decode and Inkling relative-bias flash attention](https://github.com/PavelMessSystems/llama.cpp/issues/1), [final numbers with KVQ off](https://github.com/PavelMessSystems/llama.cpp/issues/1#issuecomment-8105075844).
- [Issue #5: 384K and 500K context on V100](https://github.com/PavelMessSystems/llama.cpp/issues/5), [results with KVQ on](https://github.com/PavelMessSystems/llama.cpp/issues/5#issuecomment-8105076582).
- [Issue #3: Qwen4-35B-A3B (`qwen4exp`) is rejected by the KVQ model check](https://github.com/PavelMessSystems/llama.cpp/issues/3).
- [Issue #4: Ampere+ control run (no regression)](https://github.com/PavelMessSystems/llama.cpp/issues/4).
