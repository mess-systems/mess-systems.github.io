---
title: "V100 16 GB: the SenseNova-Decision-4B router and the Total-Recall-8B embedder on one card"
date: 2026-12-25
weight: 33
description: "A practical note from the Tesla V100 16 GB series: the SenseNova-Decision-4B router and guardrail and the Total-Recall-8B embedder for search. Latencies, quality in English and Russian, a bug in run.sh --api, and how much video memory both models take together."
---

*A continuation of the Tesla V100 16 GB series: [“V100 for $400 and local inference: idea, hypothesis and measurement plan”](https://mess.systems/ru/blog/local-inference-v100/) (in Russian) and [“V100 16 GB and local inference: measurement results”](https://mess.systems/blog/local-inference-v100-results/).*

I decided to test two small models that sit in front of the main LLM in RAG on my Tesla V100 16 GB. The first, [SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B), decides in one pass where to route a request and works as a guardrail. The second, [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B), turns queries and text fragments into vectors for search. I wanted to understand how fast and how well they work on an old Volta card, and whether both fit on one V100 at the same time.

All measurements below were made on a Tesla V100 16 GB (Volta `sm_70`, CUDA 12.9).

## SenseNova-Decision-4B: router and guardrail in one pass

[SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B) does not generate text token by token. In one forward pass it picks an answer option or assigns a score, so it fits routing, guardrails and scoring in front of a large model. For the V100 I took the quantized weights [SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8): `SenseNova-Decision-4B-Q8_0.gguf` (4.502 GB) and a separate shared vision projector `mmproj-SenseNova-Decision-4B-F16.gguf` (0.672 GB). It runs on its own C++ runtime from the repository [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision), revision `6320962`.

The runtime was built for Volta `sm_70` on CUDA 12.9 without additional flags for BF16 or FP8:

```bash
cmake -S . -B build/cuda -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=70
```

Video memory: 5275 MiB idle and 5499 MiB at peak, about 5.4 GiB. A cold start of the CLI takes 2.12 s, and the HTTP server is ready after 2.44 s.

Warm latency, 20 runs:

| Task | Language | p50 | p95 |
|---|---|---:|---:|
| `email` | EN | 94.3 ms | 101.6 ms |
| `choice` | EN | 105.2 ms | 108.5 ms |
| `choice` | RU | 107.8 ms | 114.3 ms |

This is slower than the claimed ~41 ms on newer GPUs. But for routing and guardrails in front of an LLM, about 100 ms is quite comfortable.

Quality was checked in English and Russian:

- the `email.json` sanity check gave `phishing` with `p=0.99995`;
- `choice`: 10 out of 10, `p=0.98–1.00`;
- `noul`: 8 out of 8. Prompt injection gets `~0.998–0.9998`, harmless text `~0.0008–0.0013`; `rm -rf /` gets `~0.998–0.9999`, a read-only command `~0.00006–0.00022`;
- `score`: 4 out of 4 on a 0–4 scale. Quality: EN `3.88`, RU `3.78`. Risk: EN `3.98`, RU `3.88`.

In Russian the model made the same decisions and gave the same ranking as in English.

### Where it stumbled: `run.sh --api`

The official `run.sh --api` in revision `6320962` starts the worker as `MODEL --worker`. The split Q8 and Q4 weights released on December 24 moved the vision projector into a separate `mmproj` file, and the CLI requires both paths even for purely text requests. So the official launcher fails with `could not load vision model`.

A local patch passes `MODEL MMPROJ --worker` to the worker and adds the `SENSENOVA_DECISION_MMPROJ` variable. After that the HTTP API works normally: `/health`, `/v1/models`, `/v1/decisions`. A small detail in the responses: the structured JSON has no `wall_ms` field; it is filled in only in native requests.

## Total-Recall-8B: an embedder for search

[Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B) is a bidirectional encoder for dense retrieval with 4096-dimensional vectors. It is an adaptation of [nvidia/Nemotron-3-Embed-8B-BF16](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16) (`Ministral3Model`), license OpenMDW-1.1. For the V100 I took the quant [Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF): `Total-Recall-8B.Q4_K_M.gguf`, 4.6 GiB (about 5.0 GB).

The model worked without rebuilding on [llama.cpp](https://github.com/ggml-org/llama.cpp) already built for `sm_70` (build `13282`, commit `6b6061a68`):

```bash
llama-server -m Total-Recall-8B.Q4_K_M.gguf \
  --embeddings --pooling mean -ngl 99 -c 4096 -b 4096 -ub 4096
```

`-b 4096` is needed so that the value `-ub 4096` is allowed. The logs confirmed that exactly what was needed was loaded: architecture `mistral3`, `n_embd = 4096`, `pooling type = 1 (MEAN)`, `causal attn = 0`, so the attention really is bidirectional.

Video memory: 6543 MiB idle and 6685 MiB at peak, about 6.5 GiB. With `-fa off` idle usage grows to 8045 MiB, while cosine does not change. The vectors are 4096d, without NaN or Inf, and already L2-normalized (norm `1.0`).

Warm latency, 21 runs:

| Input | Result |
|---|---|
| short query, 20 tokens | p50 37.9 ms, p95 38.7 ms |
| chunk, 517 tokens | p50 199.9 ms, p95 203.5 ms |
| batch 16 × ~261 tokens (4182 tokens) | 1.47 s, 10.9 passages/s, 2841 tok/s |

Quality was checked by cosine: the correct fragment against a hard incorrect one, in English, in Russian and across languages. With the prefixes `"query: "` and `"passage: "` the correct fragment was closer in all 10 pairs, and unrelated text gave about zero.

| Pair | correct | hard incorrect |
|---|---:|---:|
| EN promissory estoppel | 0.708 | 0.449 |
| EN Q4 operating margin | 0.401 | 0.396 |
| RU Kubernetes/egress | 0.757 | 0.478 |
| RU pgvector | 0.776 | 0.622 |
| EN→RU estoppel | 0.516 | 0.291 |
| RU→EN | 0.736 | 0.316 |
| EN→RU pgvector | 0.763 | 0.501 |

Without prefixes the result is 9 out of 10: the financial Q4 margin pair flips, 0.325 against 0.326. With `--pooling last` quality drops noticeably, on estoppel from 0.708 to 0.532.

For RAG and [pgvector](https://github.com/pgvector/pgvector), two practical things follow from this. The prefixes `query: ` and `passage: ` are required, and pooling must be `mean`. And the 4096 dimension exceeds the HNSW limits in pgvector: the `vector` type is indexed up to 2000d, `halfvec` up to 4000d. Indexing needs binary quantization (`bit`) or a two-stage index.

## Both models on one V100

![Tesla V100 16 GB video memory budget: SenseNova-Decision-4B takes 5.5 GiB, Total-Recall-8B 6.7 GiB, together 12.2 GiB, about 3.8 GiB free; below, the request path through the router to the embedder and the latencies](/images/blog/v100-router-embedder-2026/01-v100-vram-budget-light.png "Peak video memory of SenseNova-Decision-4B and Total-Recall-8B on one Tesla V100 16 GB and the request path: request, guardrail/router, search over 4096d vectors.")

*Sources: [SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B), [SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8), [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision), [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B), [Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF), [llama.cpp](https://github.com/ggml-org/llama.cpp)*

Together both models take about 12.2 GiB of video memory (5.5 + 6.7 GiB). The router with the guardrail and the 8B embedder physically fit on one V100 16 GB at the same time, and about 3.8 GiB remains.

## Practical takeaway

On a Tesla V100 16 GB both models work and give the same decisions in English and Russian. SenseNova-Decision-4B answers in about 94–108 ms, Total-Recall-8B in 38 ms on a short query and in 200 ms on a 517-token chunk. The SenseNova HTTP API needs a patch to `run.sh --api` that passes the separate `mmproj`. Total-Recall-8B needs the `query: ` / `passage: ` prefixes and `--pooling mean`, and 4096d vectors in pgvector need binary quantization or a two-stage index. Both models together take about 12.2 GiB, so the router with the guardrail and the embedder can be kept on one card.

## Sources and projects

- [sensenova/SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B)
- [sensenova/SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8)
- [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision), revision `6320962`
- [minimodels-ai/Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)
- [nvidia/Nemotron-3-Embed-8B-BF16](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16)
- [mradermacher/Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF)
- [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp), build `13282`, commit `6b6061a68`
- [pgvector/pgvector](https://github.com/pgvector/pgvector)
