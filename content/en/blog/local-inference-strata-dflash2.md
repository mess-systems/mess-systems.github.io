---
title: "Qwen4-35B-A3B with DFlash2 on an RTX 4080 16 GB: Strata measurements up to 250K context"
date: 2026-12-18T20:00:00+03:00
weight: 26
description: "A technical note: running Qwen4-35B-A3B in the JetBrains Strata fork with DFlash2 speculative decoding on a consumer RTX 4080 16 GB. Prefill and decode speed, TTFT, needle-in-a-haystack up to ~250K tokens, and a practical check in OpenCode."
---

## What I tested

I ran Qwen4-35B-A3B on a single consumer RTX 4080 16 GB graphics card through the JetBrains Strata fork with DFlash2 speculative decoding. I measured the speed on short tasks and on long context up to ~250K tokens, and checked finding a fact in a long text (needle-in-a-haystack).

## Test setup

- GPU: NVIDIA GeForce RTX 4080 16 GB (driver 620.85.02, CUDA 13.5). The desktop was active during the measurements; about 12.7 GiB of VRAM was free before the launch.
- CPU: AMD Ryzen 9 9950X (16 cores / 32 threads).
- System RAM: 62 GiB.
- OS: CachyOS Linux (kernel 7.3.9); [Bun](https://bun.sh) 1.4.5 was used for the OpenCode check.

## Stack

- Engine: the [Strata](https://github.com/JetBrains-Hardware/Strata) fork from JetBrains, release [junie-0385cd90c](https://github.com/JetBrains-Hardware/Strata/releases/tag/junie-0385cd90c).
- Model: [Qwen4-35B-A3B in GGUF from Unsloth](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), quant `UD-Q3_K_XL` (2 shards).
- Speculative decoding: [Qwen4-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2); the launcher downloads it automatically.
- Preset: `--tier 12gb --no-vision`.

Background from JetBrains: [article on Qwen4-35B in Junie Local](https://blog.jetbrains.com/junie/2026/12/qwen4-35b-junie-local/), [post “Junie Local: smarter, faster”](https://junie.jetbrains.com/blog/junie-local-smarter-faster/), [Junie Local page](https://junie.jetbrains.com/local).

## Launch

```bash
./run-strata.sh <path-to-UD-Q3_K_XL-dir> --dflash2 --no-vision --tier 12gb
```

The command starts an OpenAI-compatible API `/v1/chat/completions` on port `19238`.

## What `--tier 12gb` includes

| Parameter | Value | Meaning |
|---|---|---|
| `--max-context` | 311296 | native 262 144 tokens without YaRN plus ~49K for the answer |
| `--kv` | int8 | 1056 bytes per token across the 13 attention layers of the hybrid architecture, ~4 GiB of pinned RAM for the full 311K context |
| `--kv-resident` | 16384 | the latest 16K tokens of the KV cache in VRAM, the rest in pinned RAM |
| `--resident-experts` | on | the same split for the MoE experts |

## Short context (cold runs)

| Task | Input -> output, tok | Prefill, tok/s | Decode, tok/s | TTFT, s | DFlash2 acceptance |
|---|---|---|---|---|---|
| ISO 8601 parser | 68 -> 2989 | 125.4 | 257.6 | 0.56 | 0.67 |
| Coding | 94 -> 2048 | 371.5 | 237.7 | 0.22 | 0.62 |
| Prose | 74 -> 2048 | 339.3 | 185.5 | 0.19 | 0.45 |
| Long context 18K | 17922 -> 111 | 6365.3 | 206.7 | 2.84 | 0.53 |

- ISO 8601 parser: all test cases passed.
- Coding: on a repeat with a 4096-token limit, reasoning took 3089 tokens, and decode stayed around 240 tok/s.
- Prose: on a repeat up to 2790 tokens, decode was 196 tok/s, acceptance 0.47.
- 18K: needle-in-a-haystack, the needle was found exactly.

## Long context (needle-in-a-haystack)

| Context | Tokens | Prefill, tok/s | TTFT, s | Decode, tok/s | Acceptance | Peak VRAM, MiB | Fact search |
|---|---|---|---|---|---|---|---|
| 64K (cold) | 65528 | 6294.7 | 10.45 | 150.8 | 0.60 | 15563 | exact |
| 128K | 111405 + 19659 cached | 5793.3 | 19.29 | 237.0 | 0.74 | 15632 | exact |
| ~250K | 242478 + 19659 cached | 5169.7 | 47.00 | 188.5 | 0.58 | 15721 | exact |

At ~250K, the VRAM headroom was about 272 MiB, the process RSS was 25.2 GiB, and about 32 GiB of RAM was free.

## What the numbers show

- Decode on all runs ranged from 150.8 to 257.6 tok/s.
- DFlash2 acceptance is higher on code (0.62-0.67) and lower on prose (0.45-0.47).
- Prefill on long context ranged from 5169.7 to 6365.3 tok/s; TTFT at ~250K was 47 s.
- Peak VRAM on all long runs stayed within the 16 GB card, and the needle was found exactly at 18K, 64K, 128K and ~250K.

## Practical check in OpenCode

I connected the local Strata server (`Qwen4-35B-A3B` `UD-Q3_K_XL` + `DFlash2`, `--tier 12gb` on an RTX 4080 16 GB) to [OpenCode](https://opencode.ai) with the parameters `context: 262144`, `output: 16384`, `tool_call: true`, `reasoning: true`.

In one session with two requests, the model first put together a system summary using parallel shell commands, and then created, launched and checked from scratch a machine-monitoring web app on [Bun](https://bun.sh) 1.4.5 with no external dependencies. The step of building, launching and checking the app took 1 min 39 s at 253.2 tok/s (it feels like, at this generation speed, less than a minute passes; everything works very quickly and cleanly).

OpenCode session metrics:

- generation speed on the Build step: 253.2 tok/s;
- context size by the end of the session: 43.4K tokens (17% of the 256K limit);
- prefix cache hit: 99.5%.

What worked on the first attempt:

- a Bun `server.ts` server with 1 s caching of metric collection, timeouts and a fallback for external utilities (`nvidia-smi`, `docker`), and a path traversal check (`/../server.ts` returned 404);
- a frontend in plain HTML/CSS/JS (`index.html` 4.6 KB, `style.css`, `app.js`), 8 cards (CPU, GPU, Memory, Storage, Network, Docker, System, Top processes), polling `/api/system` every 2 seconds with DOM updates that do not redraw the bars;
- the service came up on port 3000 and passed the `/api/health`, `/api/system` and static-file checks with HTTP 200.

In the agent loop with tool calls, the combination worked quickly and stably, as a working local option for everyday tasks in OpenCode.

## Impressions and respect to the JetBrains team

Special thanks to the folks at JetBrains for [Strata](https://github.com/JetBrains-Hardware/Strata) and their work on [Junie Local](https://junie.jetbrains.com/local). It is very interesting to follow what they are doing now (details on their blog: [article on Qwen4-35B in Junie Local](https://blog.jetbrains.com/junie/2026/12/qwen4-35b-junie-local/) and [post “Junie Local: smarter, faster”](https://junie.jetbrains.com/blog/junie-local-smarter-faster/)) and how fast local models are starting to run on an ordinary desktop graphics card.

In parallel, I am testing their LLM [Mellum 2.1 Thinking](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF) (`Q4_K_M`) on Kotlin projects. In OpenCode, on a task with Kotlin/Native and WebAssembly, the model finished in 1 min 8 s at 143.9 tok/s (context 78.2K, cache hit 99.8%), and the result is also very decent. Bravo to the team; I will keep testing.

## Links

- [Strata](https://github.com/JetBrains-Hardware/Strata) and the [junie-0385cd90c](https://github.com/JetBrains-Hardware/Strata/releases/tag/junie-0385cd90c) release
- [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)
- [incoai/Qwen4-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2)
- [JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF)
- [Qwen4-35B in Junie Local (JetBrains blog)](https://blog.jetbrains.com/junie/2026/12/qwen4-35b-junie-local/)
- [Junie Local: smarter, faster](https://junie.jetbrains.com/blog/junie-local-smarter-faster/)
- [Junie Local](https://junie.jetbrains.com/local)
- [OpenCode](https://opencode.ai)
- [Bun](https://bun.sh)
