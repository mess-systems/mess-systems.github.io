---
title: "V100 for $400 and local inference: idea, hypothesis and measurement plan"
date: 2026-12-11T20:00:00+03:00
weight: 23
description: "A technical note: how I chose a cheap card for local models for coding and agents, how I calculated the sizes of Qwen4-35B-A3B and Inkling 2 Mini, which software I install and what I expect from the measurements."
---

## Idea

I decided to try building an inexpensive rig for local models for coding and agent tasks. The main model is Qwen4-35B-A3B, with a few backup ones next to it. I want good quality and speed for little money, and I want to understand what an old server card gives here.

The Tesla V100 16 GB card I am ordering is still on its way. So this note has no measurements on the V100. It has the calculations I made before ordering, the hypothesis and the plan. I already have measurements on the RTX 4080 without the V100; they are below.

The hardware I start from:

- main PC on Linux: RTX 4080 16 GB, Ryzen 9 9950X, 64 GB RAM, and a V100 16 GB once it arrives;
- spare server Huananzhi F8D Plus: two Xeon E5-2696 v3 (36 cores) and 128 GB DDR4 ECC. It can become an always-on node.

## What is happening with open weights right now

This week I read the news about access to open models. There is no ban on open-weight models in the US; what is being discussed is identity checks when downloading and restrictions on models from certain countries. For a local rig, one thing matters: weights that have already been downloaded remain usable.

On December 9, 2026, Representatives Josh Gottheimer and John Moolenaar introduced the TRACE Act (H.R. 11301). According to reports, it requires platforms such as Hugging Face and GitHub to verify the identity of those who upload and download “covered” models. These include models linked to China, Iran and North Korea, and models above size or capability thresholds that the Department of Commerce will set later. Fines of up to $50,000 for platforms and up to $10,000 for individuals are reported. The text of the bill has not been published yet; it was referred to committee. The SAFE AI Act bill in the House of Representatives provides for checks of a model before its weights are released.

On December 10, Virginia Governor Abigail Spanberger proposed criminal liability for removing safeguards from open-weight models in order to commit crimes. She also proposed limiting compute for dangerous models during a declared state of emergency. The same day, Senator Tom Cotton introduced the Open Source AI Leadership Act, which aims to promote American open models.

According to the NYT, in July OpenAI and Anthropic separately lobbied for restrictions on Chinese open-weight models, citing distillation and national security. In its position of July 27, Anthropic writes that it has never advocated banning open weights and supports mandatory safety testing for sufficiently powerful models. The authors of the bill cite real cyberattacks. According to Politico, Nvidia and Microsoft lead an industry campaign against new rules for open weights, and the biggest concern there is “kill switch” proposals that could work as a ban by other means. On July 24, 25 companies, including Nvidia, Meta, Hugging Face and the Linux Foundation, signed a letter against premature restrictions.

Experts consider a full ban on already published weights practically impossible: such a ban would run into First Amendment questions. The nearest realistic consequences named by commentators are identity checks on Hugging Face and GitHub, restrictions on Chinese models in government and contractor systems, and checks for large releases. Distribution through peer-to-peer networks remains outside such identity checks. If the Department of Commerce sets thresholds under the TRACE Act, that process will have a public comment period.

Outside the US, China proposed export controls for 23 AI technologies. MERICS analysts write that Chinese open models already released are unlikely to be affected, while licensing may restrict access to future ones.

Sources for this section: [Yahoo, TRACE Act](https://www.yahoo.com/news/politics/articles/trace-act-put-kyc-open-140724835.html), [ComputeLeap, TRACE Act](https://computeleap.com/blog/trace-act-open-weight-models), [Virginia, December 10](https://www.governor.virginia.gov/newsroom/news-releases/2026/december-releases/name-1131019-en.html), [Yahoo, Cotton's bill](https://www.yahoo.com/news/politics/articles/sen-cotton-targets-china-ai-194322357.html), [Anthropic on open weights](https://www.anthropic.com/news/position-open-weights-models), [Commercient on the ban](https://www.commercient.com/us-ban-open-weight-ai-models/), [MERICS on export controls](https://mericseu.substack.com/p/export-controls-ai-toolbox-solar), [CNBC on the letter of 25 companies](https://www.cnbc.com/2026/07/24/nvidia-microsoft-meta-open-weight-ai-models.html), [Implicator on the NYT report](https://www.implicator.ai/openai-anthropic-lobby-washington-open-weight-ai/), [SAFE AI Act bill](https://sarajacobs.house.gov/imo/media/doc/safe_ai_act.pdf).

## Hypothesis

My hypothesis has three parts.

1. Qwen4-35B-A3B is a {{< glossary_tooltip text="MoE" term_id="mixture-of-experts" >}} model with 3 billion active parameters per token. It has an embedding table of 20 billion parameters (engram), which is loaded through {{< glossary_tooltip text="lazy loading" term_id="lazy-loading" >}} and can sit in RAM or on disk. So only the remaining weights are needed in VRAM, and the RTX 4080 and V100 pair together holds the Q5_K_M quant in full.
2. The speed of the pair of cards with a layer split will grow moderately, about 1.5-2 times relative to a single 4080. The main gain of the pair is capacity: a better quant, a longer context, a second model alongside.
3. On paper, a V100 for $400 seems to give more capability per dollar spent than a used RTX 3090 or a Mac Studio.

Below I lay out how I will test each part.

## Plan: choosing the card

I am ordering a Tesla V100 16 GB HBM2 in the form of an SXM2 module on a PCIe board with a blower cooler installed. Power comes through two 8-pin PCIe connectors. The seller has three days to check for defects, and the test results are shown after the order. The price is about $400. A healthy card costs $250-400. A module in an assembly with cooling is the safest option: a bare SXM2 needs a board and cooling, which is another $150-250.

What the V100 gives on paper:

- HBM2 bandwidth of 900 GB/s, versus 717 GB/s for the RTX 4080;
- FP16 tensor cores for Whisper, embeddings and fine-tuning;
- $300-400 versus $700-900 for a used RTX 3090.

Options I considered and set aside:

- RTX 3090 24 GB ($700-900): a better card, but it goes beyond the budget.
- Tesla M40 24 GB (about $300): Maxwell architecture, 288 GB/s, no FP16 or DP4A, software support is dead.
- Tesla P40 24 GB ($250-320): the cheapest 24 GB, but Pascal left the main branch of llama.cpp and lives only in forks. The V100 in my order comes assembled and with a warranty in the same price class.
- RX 6800 16 GB and RTX 3060 12 GB: quiet and workable options, but weaker than the V100 for my roles.
- Mac Studio (about $4,800 for an M5 Max 64 GB): on paper, the pair of my PC and the V100 gives more capability per dollar. I will come back to the Mac if quiet, uninterrupted work becomes the main thing.

## Plan: model sizes

Qwen4-35B-A3B (Alibaba, released December 4, 2026, Apache 2.0) is a multimodal MoE model: it takes image and text and outputs text. According to the [model card](https://huggingface.co/Qwen/Qwen4-35B-A3B), it has 35 billion main parameters, 3 billion active per token, plus an n-gram table of 20 billion (PLE, I call it engram) and an MTP head of 2 billion. The whole checkpoint is about 56 billion. Going by the “35B/3B” label, you would underestimate the size on disk and in memory.

Architecture according to the card: 40 layers, a pattern of 10 blocks of (3 Gated DeltaNet layers and 1 Qwen Sparse Attention layer). A growing KV cache exists only in the 10 attention layers out of 40. The native context is 1,048,576 tokens.

### KV cache

I derived the size of the {{< glossary_tooltip text="KV cache" term_id="kv-cache" >}} per token from the card: 10 layers, keys and values in each (2), 2 KV heads, head size 256, 2 bytes per value in f16. That gives 10 × 2 × 2 × 256 × 2 = 20,480 bytes, that is, 20 KiB per token. For 32K tokens this is about 0.6 GiB, for 1M tokens about 20 GiB in f16.

### Weights with engram off the GPU

The engram table is loaded through lazy loading as needed and can sit in RAM or on disk. In the [Unsloth guide](https://unsloth.ai/docs/models/qwen4) it is offloaded to SSD by default. For Unsloth conversions with engram off the GPU, I got this picture:

| Quant | Weights in RAM/VRAM | Full download | Notes |
|---|---|---|---|
| UD-IQ4_XS | about 20.5 GB | 32.0 GB | base quant |
| UD-Q4_K_XL | about 24.7 GB | 36.2 GB | balance of quality and space |
| UD-Q5_K_M | about 27.0 GB | 42.4 GB | target quant for everyday work, KLD 0.038 versus 0.029 for Q8 |
| UD-Q8_K_XL | about 40.5 GB | 62.3 GB | only with expert offloading |

Agent test results published by the vendor: Terminal Bench 4.1 gives 21.2, APEX-Agents v1.1 gives 59.0, DeepSWE v1.1 gives 61.8. In coding the model is ahead of Inkling 2 Mini (48.2 on DeepSWE). The related Qwen3.8-Flash-Next is better on TB and APEX, but it is not suitable for running locally.

### What fits into the 32 GB of two cards

Two cards give 32 GB nominally and about 30 GiB in practice. Q5_K_M at 27.0 GB fits, provided engram stays in RAM. A 32K context goes through comfortably, the compute buffer is about 0.7 GiB per card, and 128K will be tight. These 32 GB do not work as a pool: each card needs its own buffers, so I leave 2-3 GB of headroom on each. Q8 requires offloading experts to RAM in any case, and then I expect 30-50 tok/s.

### Inkling 2 Mini on 16 GB

The second model in the plan is [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) from Thinking Machines Lab (November 20, 2026, Apache 2.0): 26.4 billion parameters in total, 3.4 billion nominal and 5.4 billion active (the middle 12 layers out of 24 are run in a loop three times). Multimodal, 1M context, configurable reasoning.

The native checkpoint is mixed NVFP4/MXFP4, about 20 GB. FP4 tensor cores exist only on Blackwell, so on Volta and Ada I take GGUF requantizations. About Q3 fits on a 16 GB V100: UD-Q3_K_XL weighs 13.63 GB. Four-bit GGUFs take 15.7-17.6 GB: IQ4_XS is borderline, and Q4_K_M and Q4_K_XL do not fit with context.

The model's Terminal Bench 4.0 is 5.6%. Its strong side is observable reasoning, while raw coding is better in Qwen4.

For llama.cpp it has some specifics. I keep it on one GPU: layer splitting across several cards works with errors for the looped architecture ([issue #32718](https://github.com/ggml-org/llama.cpp/issues/32718)). The parameter `-ub 512` or less. A trick from the recipe for 12 GB, where the experts of the looped layers 6-17 sit on the GPU, is described as 20-35% faster than plain `-ncmoe`.

Among additional models: gpt-oss-120b (117 billion, 5.1 billion active, MXFP4, 63.4 GB) with 32 GB VRAM, 64 GB RAM and expert offloading will give an estimated 20-35 tok/s and will do for overnight batch tasks. I did not take GLM-4.7-Flash (about 19 GB in Q4) as a main model: it is a model from January 2026, already superseded by GLM-5.3-Flash, and its MLA attention (DKQ 576) has known problems with FlashAttention fallback on Volta ([#31555](https://github.com/ggml-org/llama.cpp/issues/31555)). If it comes in handy, I will run it on a single 4080.

## Measurements on the RTX 4080 without the V100

These are the only measurements I already have. Hardware: CachyOS, Ryzen 9 9950X, 64 GB RAM, llama.cpp b13146 in the Unsloth build.

| Configuration | Prefill | Decode | Context ceiling | Quality check set |
|---|---:|---:|---|---|
| Qwen4-35B-A3B UD-IQ4_XS, `-ncmoe 20 --moe-cache-mib 2048 -lzm on`, engram on CPU | about 1,800 tok/s | 55-57 tok/s at 8K and 32K | 32K stable, about 14.9 GB VRAM and 22 GB RAM | 4 of 4 |
| Inkling 2 Mini UD-Q3_K_XL (placement of the experts of the looped layers) | about 1,020 tok/s | 52 tok/s | 32K easily | 3 of 4 |
| Inkling 2 Mini UD-Q4_K_XL (same offloading) | 743 tok/s | 46.5 tok/s | no data | same result |
| Qwen2.5-Coder-14B Q4_K_M (dense model for comparison) | 3,358 tok/s | 66 tok/s | no data | 4 of 4 |
| Qwen3.6-27B Q4_K_S, ngl=50 | no data | 9.9 tok/s | no data | 4 of 4 |

For Inkling, in one check (debugging) the run did not pass because of an artifact of the reasoning format; this has nothing to do with the model's level of intelligence. Qwen3.6-27B serves as a reference for cross-checking and is less suitable for interactive work than the others.

A flag peculiarity I checked in practice: `--moe-cache-mib auto` silently discards `-ncmoe` and `-ot` and places tensors itself. I no longer combine automatic mode with manual placement.

## Plan: software

All decisions here are for Linux.

1. **Driver branch R580.** It is LTS and the last branch with Volta, with security updates until October 2028. I pin the version and do not let the package manager pull in 590 or newer. The RTX 4080 and the V100-SXM2-16GB are both in the list of supported chips of driver 580.178.04, one driver for both cards.
2. **CUDA Toolkit 12.8.** In 12.9 there is a known weight buffer allocation error on sm_70 ([#28416](https://github.com/ggml-org/llama.cpp/issues/28416)), and in 13.x offline compilation for Volta was removed.
3. **llama.cpp from the main branch**, built from a fresh release after b13077, so that the MTP tensors of Qwen4 are not silently discarded:

```bash
cmake -B build \
  -DGGML_CUDA=ON \
  -DGGML_NATIVE=OFF \
  -DCMAKE_CUDA_ARCHITECTURES="70-real;89-real" \
  -DCMAKE_CUDA_TOOLKIT_ROOT_DIR=/opt/cuda-12.8
```

There will be two builds. For the 4080 alone, the portable Unsloth build on CUDA 13 (sm_89) remains: the measurements above ran on it, but it cannot serve Volta. Everything involving the V100, including the pair, goes on the main CUDA 12.8 build with two architectures. I keep one more old version (0.8.x) in reserve in case of a prefill regression on Volta for GDN hybrids ([#32810](https://github.com/ggml-org/llama.cpp/issues/32810), [#32245](https://github.com/ggml-org/llama.cpp/issues/32245)).

Launch template for the pair, Qwen4 in Q5:

```bash
CUDA_DEVICE_ORDER=PCI_BUS_ID llama-server \
  -m Qwen4-35B-A3B-UD-Q5_K_M-00001-of-0000N.gguf \
  -dev CUDA0,CUDA1 \
  -sm layer \
  -ts <V100 share>/<4080 share> \
  -ngl 99 \
  --load-mode mmap --lazy-mode on \
  -ot per_layer_token_embd=CPU \
  -fa on -c 32768 -np 1 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 1
```

Flag rules I wrote down from reports:

- Only `-sm layer`. The `-sm tensor` mode is not implemented for MoE and Qwen4 (qwen4exp fails with SPLIT_AXIS_UNKNOWN even on two RTX 5090), hangs on Volta, and there is no NVLink through the PCIe board.
- I start MTP at depth 1 (`-np 1`). Depth 2 and above caused a CUDA illegal memory access ([#33673](https://github.com/ggml-org/llama.cpp/issues/33673)); I will raise it after stable operation.
- KV cache in f16 or q8_0. The q8_KV type causes a crash on Volta, according to the [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp/blob/main/docs/pascal-volta.md) documentation, and a quantized KV currently disables the sparse QSA path ([#33776](https://github.com/ggml-org/llama.cpp/issues/33776)).
- The engram/PLE table leaves the GPU through `-ot per_layer_token_embd=CPU`, and loading goes through lazy loading from disk (mmap).
- `--moe-cache-mib` and `--lazy-mode` may exist only in Unsloth builds; I check whether the flags are present through `--help`.
- Manual `-ts` and `-ncmoe` can break the automatic placement of `--fit` and overflow one of the cards, so I watch the VRAM headroom on each.

The rest of the software:

- PyTorch is needed only for fine-tuning. The last wheel with Volta is 2.14.1 with cu126; starting from 2.15 it has to be built from source. This is not required for inference.
- [volta-forever](https://github.com/nbald/volta-forever), a PTX shim for CUDA 13 on Volta, is alive and working, but unnecessary for llama.cpp on CUDA 12.8. I keep it for experiments on the Xeon server with new PyTorch and vLLM. It works only on Linux.
- Forks: [llama.cpp-v100](https://github.com/1115714829/llama.cpp-v100) serves only one V100 (sm_70 is hard-coded, it cannot work with the 4080 in one process), [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp) is suitable for fine tuning (on Volta some FlashAttention shapes fall back to the CPU). Neither is mandatory for me; first I will measure the main branch.

## Plan: measurements

| Phase | Configuration | What I measure |
|---|---|---|
| A. V100 alone | Qwen4 UD-Q4_K_XL, experts in RAM; Inkling UD-Q3_K_XL | decode, prefill, TTFT, peak VRAM and RAM at 8K and 32K |
| B. 4080 alone | Qwen4 UD-IQ4_XS, tuned `--n-cpu-moe` (I will start with 20) | the same metrics, the baseline for comparison |
| C. Pair | Qwen4 UD-Q5_K_M and UD-Q4_K_XL, `-sm layer`, `-ts` biased toward the V100 | the same metrics, and MTP depth 1 on and off |
| D. Quality | Q4, Q5 and Q8 from one conversion source | a fixed blind set of coding and agent tasks; a difference counts if it is above the spread between runs |

MTP stability across cards and prefill on Volta in the current build are the least documented, and phase C checks them. In the CSV I record the build hash, flags, driver, model file hash and quant source, and temperatures. I repeat runs several times on a warmed-up system.

## Plan: roles of the PC and the server

The main PC (4080 and V100) will become the daily interactive coding agent: Qwen4-35B-A3B in UD-Q5_K_M on two cards, MTP depth 1, “high” reasoning mode for complex tasks.

I think of the spare Xeon server as an always-on endpoint: llama-server with an OpenAI-compatible API on the local network. Candidates for the load: Qwen4 in Q8 with a large context from 128 GB RAM, embedding indexing for RAG, Whisper large-v3 and small LoRA fine-tunes. CPU-only decode runs at about 5-10 tok/s: fine for batch tasks, too little for interactive use. If the V100 moves there, the driver and build flags stay the same. If the blower turns out to be too loud next to the 4080, the server will become its spare home. I consider splitting between machines over RPC an experiment and do not include it in the plan.

## How I checked the numbers

I ran my calculations through several AI assistants and checked every answer against primary sources: model cards, NVIDIA documentation and discussions in the llama.cpp repository. The discrepancies were as follows. On the left is what I got in the first answer, on the right is what was confirmed by the sources:

- speed of the pair of cards 180-250 tok/s, while the sources give 70-80 and 100-120 with MTP. The 180-250 figures referred to forks on two V100s with NVLink; on the main branch they are unattainable: a layer split does not double the speed;
- Inkling in 4 bits “14 GB”, while the sources give 15.7-17.6 GB, and only Q3 fits on 16 GB;
- Inkling “twice as slow”, while by bandwidth it comes out to about 0.63;
- “Volta needs forks”, while the path goes through the main branch with a CUDA 12.8 build, forks optional;
- Qwen4 as “35B/3B”, while with the 20-billion PLE table and the 2-billion MTP the total is about 56 billion, and engram can be moved off the GPU;
- gpt-oss-120b “10-20 tok/s”, while with proper expert offloading it is 20-35;
- NVFP4 files on the V100 and 4080 give only software unpacking; the hardware path exists on Blackwell, so I take GGUF requantizations.

## Expectations

These are estimates based on vendor data, community reports and my calculation. I have no measurements on the V100. All figures are for Qwen4-35B-A3B unless stated otherwise.

| Configuration | Decode, tok/s | Basis |
|---|---|---|
| RTX 4080, IQ4_XS, experts in RAM | 30-70 (measured: 55-57) | calculation; about 90 and above only with an expert cache (`--moe-cache-mib`, Unsloth builds) |
| V100 alone, Q4_K_XL, experts in RAM, with MTP | about 40-50 | in the [report I found](https://batchone.dev/blog/qwen4-35b-a3b-v100/), 51 tok/s on code generation at 32K on a host with Xeon and DDR4 |
| 4080 and V100, layer split, Q4/Q5, without MTP | 70-80 | the cards work sequentially, speeds do not add up, the harmonic mean of the bandwidths is taken |
| 4080 and V100 with MTP depth 1 | 100-120 | MTP gives roughly 1.2-1.4 times |
| Inkling 2 Mini on a single V100 (Q3) | about 40-60 | about 0.63 of the speed of a regular MoE because of the loop |
| gpt-oss-120b with offloading | 20-35 | batch tasks only |

The measurement on the 4080 gave 55-57 tok/s already on IQ4, and I recalculated the expectations from it. A layer split on the same IQ4 will give about 65-85 tok/s, that is, plus 15-50%. From the V100 I expect capacity first of all:

1. quality: UD-Q5_K_M fully in VRAM instead of IQ4;
2. context beyond 32K;
3. Inkling in Q4 instead of Q3;
4. a second model in parallel while the 4080 serves the main one (multi-agent scenarios);
5. about 3 GB of VRAM on the 4080 taken by the desktop.

The service life of the V100 is set by software support: R580 with security updates until October 2028, PyTorch frozen at 2.14.1/cu126, CUDA 13 needs [volta-forever](https://github.com/nbald/volta-forever). So I treat it as a card for expanding inference capacity on llama.cpp and do not plan new tools on it. Qwen4-35B-A3B and the quant ecosystem around it have existed for a week and change quickly: an expert cache, MTP fixes and faster kernels for Volta can shift the numbers within weeks, so I will repeat the measurements after major llama.cpp releases. If the rig outgrows the V100, the next step is one modern 24-32 GB card (a used 3090 for $700-900): it will combine both roles at higher speed. There is no need for that now.

When the card arrives and everything is tested, I will publish the results.

## Sources

- [Qwen4-35B-A3B model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) and [Unsloth guide to Qwen4](https://unsloth.ai/docs/models/qwen4)
- [Inkling 2 Mini card](https://huggingface.co/thinkingmachines/Inkling-2-Mini) and [Unsloth guide to Inkling 2 Mini](https://unsloth.ai/docs/models/inkling-2-mini)
- [llama.cpp multi-GPU documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/multi-gpu.md)
- llama.cpp issues: [27366](https://github.com/ggml-org/llama.cpp/issues/27366), [27428](https://github.com/ggml-org/llama.cpp/issues/27428), [28416](https://github.com/ggml-org/llama.cpp/issues/28416), [31555](https://github.com/ggml-org/llama.cpp/issues/31555), [32245](https://github.com/ggml-org/llama.cpp/issues/32245), [32718](https://github.com/ggml-org/llama.cpp/issues/32718), [32810](https://github.com/ggml-org/llama.cpp/issues/32810), [33673](https://github.com/ggml-org/llama.cpp/issues/33673), [33776](https://github.com/ggml-org/llama.cpp/issues/33776)
- llama.cpp discussions: [#33899](https://github.com/ggml-org/llama.cpp/discussions/33899) and [#15396](https://github.com/ggml-org/llama.cpp/discussions/15396)
- llama.cpp PRs: [#32694](https://github.com/ggml-org/llama.cpp/pull/32694) and [#33626](https://github.com/ggml-org/llama.cpp/pull/33626)
- NVIDIA: [CUDA 13.0 release notes](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-toolkit-release-notes/index.html) and [list of chips supported by driver 580.178.04](https://download.nvidia.com/XFree86/Linux-x86_64/580.178.04/README/supportedchips.html)
- Community projects: [llama.cpp-v100](https://github.com/1115714829/llama.cpp-v100), [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp) (documentation [pascal-volta.md](https://github.com/ikawrakow/ik_llama.cpp/blob/main/docs/pascal-volta.md)) and [volta-forever](https://github.com/nbald/volta-forever)
- [Community report on Qwen4-35B-A3B on a V100 16 GB](https://batchone.dev/blog/qwen4-35b-a3b-v100/)
