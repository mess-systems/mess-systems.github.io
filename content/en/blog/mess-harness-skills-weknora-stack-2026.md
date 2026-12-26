---
title: "Mess Harness on Linux, signed skills and WeKnora: an end-to-end setup in one day"
date: 2026-12-26T02:15:00+03:00
weight: 34
description: "A practical technical note: the Mess Harness Linux client based on DeepSeek Harness 0.4.0-alpha.1, the signed skills-registry catalog inside the client through a DSH plugin, tracing to Langfuse, differences between OpenAI-compatible API dialects on the example of Mistral 5, and a live WeKnora pilot with local Total-Recall-8B 4096d embeddings on a V100: pgvector versus Qdrant and the token limit for reasoning models in RAG."
---

I decided to put together and run live, in one day, a single end-to-end setup for agent development and a knowledge base: the Linux client [Mess Harness](https://github.com/mess-systems/mess-harness), the signed skills catalog [skills-registry](https://github.com/mess-systems/skills-registry) right inside that client, the [agentgateway](https://github.com/agentgateway/agentgateway) gateway in front of cloud models, tracing to [Langfuse](https://github.com/langfuse/langfuse), and the knowledge base [Tencent/WeKnora](https://github.com/Tencent/WeKnora) on local [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B) embeddings. Almost all the parts already existed separately; I wanted to see how they work together and write down where the setup stumbles.

Below are how the setup is built, what had to be fixed in the client and the plugin, and three technical findings of the day. The client code went into [PR #17](https://github.com/mess-systems/mess-harness/pull/17), and the plugin and the CLI search command into [PR #18](https://github.com/mess-systems/skills-registry/pull/18). I wrote earlier about the embedder on the V100 in the note [“V100 16 GB: the SenseNova-Decision-4B router and the Total-Recall-8B embedder on one card”](https://mess.systems/ru/blog/v100-router-embedder-2026/) (in Russian), about the skills registry itself in [“skills-registry: the lifecycle of agent skills in a company”](https://mess.systems/blog/skills-registry-lifecycle-2026/), and about WeKnora in [“Corporate memory of people and agents: WeKnora, Onyx and access rights through OpenFGA”](https://mess.systems/ru/blog/weknora-vs-onyx-company-brain-2026/) (in Russian).

![End-to-end architecture of the setup: Mess Harness on Linux with the skills-registry DSH plugin, agentgateway, the cloud LLMs DeepSeek V4 and Mistral 5, WeKnora on Qdrant with Total-Recall-8B, and Langfuse](/images/blog/mess-harness-skills-weknora-stack-2026/01-harness-stack-architecture-light.png "Mess Harness with the skills-registry DSH plugin calls models through agentgateway. The cloud LLMs and WeKnora sit behind the gateway, and Mess Harness traces go to Langfuse over OTLP.")

## The Mess Harness Linux client

[Mess Harness](https://github.com/mess-systems/mess-harness) is a fork of [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) in the mess.systems style. As a first step I synced the fork with upstream: [master at commit `e018ed8b99`](https://github.com/deepseek-ai/deepseek-harness/commit/e018ed8b99eca2bef24dcd5299146e4e9ab002c4), version `0.4.0-alpha.1`. The merge kept the three things that distinguish the fork from upstream: mess.systems branding, API-key sign-in as the main action on the start screen (signing in with a DeepSeek account remains the second option), and telemetry that is off by default and turned on only explicitly.

In `0.4.0-alpha.1` upstream itself builds an Electron desktop application for Linux x64, so no separate shell was needed. The build `pnpm run package:desktop:linux` produces `linux-unpacked` and an AppImage. For the application menu entry I chose `linux-unpacked`: the AppImage ran into FUSE. The script `apps/desktop/scripts/install-linux-local.sh` copies the unpacked application and installs a user `.desktop` file, and the launcher `launch-linux.sh` starts it. The client was checked live on Wayland and X11: the shell picks Wayland if it is available, otherwise X11, and an explicit `--ozone-platform` takes priority.

One more detail for internal HTTPS services: the launcher puts the system CA bundle into `NODE_EXTRA_CA_CERTS` and `SSL_CERT_FILE` if these variables are not set. It looks for the first available of `/etc/ssl/certs/ca-certificates.crt`, `/etc/pki/tls/certs/ca-bundle.crt` and `/etc/ssl/cert.pem`.

### Tracing to Langfuse

For end-to-end observability, Mess Harness passes the headers `x-session-id` and `x-user-id` to the gateway when a custom base URL is set. The user identifier is taken from `MESS_HARNESS_USER_ID`, or from `LANGFUSE_USER_ID` if that is not set. These headers work without tracing as well.

Trace export itself is turned on separately, through `MESS_HARNESS_TRACING=1` and the Langfuse keys in the environment. The application sends OTLP to `/api/public/otel/v1/traces` and works in fail-open mode: under overload, a stop or a transport error, spans may be lost, but the agent's work is not interrupted. Langfuse receives trees `Mess Harness → Turn → Chat completion` and merged `Sessions`. Spans include token usage and previews of visible messages, tool arguments and tool results up to 2048 characters, filtered by credential markers. The filter cannot recognize every secret, so export should be turned on only for sessions whose content can be sent to this Langfuse project.

## The signed skills catalog inside Mess Harness

The second part is the [skills-registry](https://github.com/mess-systems/skills-registry) skills catalog inside the client. [Release v0.2.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.2.0) added the local installer `mess-skills`: the commands `add`, `install`, `list` and `remove`, the store `.mess-skills/store/`, a link or a copy in `.agents/skills/`, and a deterministic `skills-lock.json`. Every installation verifies the release signature against `trust.json` and SHA-256, and rejects revoked, yanked and unsigned releases.

### Why not SkillHub as is

A ready-made option already exists for a DeepSeek Harness plugin: [Tencent/skillhub](https://github.com/Tencent/skillhub), the `dsh-plugin` directory, MIT license. I looked at its code and decided not to take it as is, for three reasons:

- the plugin requests information about a skill's signature, but does not verify it cryptographically during installation, and if the signature request fails, it simply continues without it;
- skills are unpacked from `zip`, while skills-registry releases `tar+gzip`;
- when installing plugins from git, if pnpm blocks the `prepare` script, the code writes `dangerouslyAllowAllBuilds: true` into the profile and retries the installation.

For a catalog where the main point is to check who signed a skill and whether it has been revoked, the first two points are decisive.

### A thin DSH plugin on top of the CLI

So option A was chosen: a thin DSH plugin in [`skills-registry/integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh). The plugin itself does not verify or unpack anything. It calls `mess-skills ... --json` through `execFile` with a fixed list of arguments and `shell: false`, with a timeout and an output limit. Signature checks, `trust.json` and `skills-lock.json` stay in the CLI.

What went into [PR #18](https://github.com/mess-systems/skills-registry/pull/18):

- the CLI got a `search --json` command: the `v0.2.0` binary did not have search yet, so for now the plugin is meant for a CLI built from this repository;
- the agent gets 4 chat tools: `mess_skills_search`, `mess_skills_add`, `mess_skills_list` and `mess_skills_remove`, and changes require confirmation;
- a skills catalog appeared in the sidebar, and the plugin settings moved to the `settings.section` slot, which replaced the earlier `settings.plugin.item` in DSH 0.4;
- the skills catalog used to check whether the agent sees an installed skill is read in the scope of the agent preset: in DSH 0.4 skills are tied to a preset.

Tool arguments cannot set the executable, the registry, the trust policy or the installation scope. According to [PR #18](https://github.com/mess-systems/skills-registry/pull/18), 151 tests, `check:all` and the thresholds passed.

### Live run

In a live Electron window on Wayland and X11, the signed skill `platform/review-requirements@1.2.0` was found in the catalog and installed, and then the lock file entry was checked. Separately, the skill `editorial/research-visuals@1.0.0` from the same release was run on [`deepseek-v4-flash`](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash): the agent made 3 charts in HTML, SVG and 2x PNG, the generation speed was `301 tok/s`, and the cache hit rate was `98%`.

### v0.2.0 pilot in a sandbox

Separately, `v0.2.0` was run in a sandbox. The `mess-skills-linux-x64` binary was checked against `SHA256SUMS.txt`, and a local demo registry was built with `./demo.sh`. The full cycle went through cleanly: `add`, then `list`, then deleting `.agents/` and `.mess-skills/`, then `install` from `skills-lock.json`, then `remove` and `add` again.

All 5 negative integrity and revocation tests were rejected with exit code `2`:

| Check | Result |
|---|---|
| tampered archive | rejected, code `2` |
| tampered signature | rejected, code `2` |
| no `trust.json` | rejected, code `2` |
| wrong key | rejected, code `2` |
| installing a skill with status `revoked` | rejected, code `2` |

The pilot also showed four rough edges worth fixing:

1. A local `--registry` is written to `skills-lock.json` as an absolute path, so the lock file cannot be moved between machines. A team repository needs an HTTPS or Git address of the registry, or an override through config or an environment variable.
2. By default an absolute symbolic link is created from `.agents/skills/` to `.mess-skills/store/`, and it breaks when the directory is moved. The workaround is `--copy`, but switching to a relative link would be better.
3. The installer does not update `.gitignore` and does not warn that `.mess-skills/` and `.agents/skills/` remain untracked next to `skills-lock.json`.
4. The binary has no `--version` flag, and the subcommands have no separate `--help`.

## When “OpenAI-compatible” means different dialects

Mess Harness is connected to cloud models through [agentgateway](https://github.com/agentgateway/agentgateway). Three incompatibilities were caught live on [Mistral 5](https://mistral.ai/news/mistral-5/), even though the API is considered OpenAI-compatible:

1. `422` on the `store` field, which only OpenAI has.
2. Arrays of objects in `delta.content` and `message.content` instead of a string. They broke streaming with the error `text-delta text must be a string` and produced `[object Object]` in titles.
3. On the second turn of a conversation, `422 extra_forbidden` because of the DeepSeek field `messages[].reasoning_content` in the history.

In Mess Harness this is fixed in the `packages/llm/llm-pi-ai` adapter. The `store` field is removed from requests to custom Chat Completions endpoints. If `content` arrives as an array, the text parts are joined into a string, and parts of type `thinking` and `reasoning` go into `reasoning_content`, so structured reasoning is separated from the visible text and from titles. The `reasoning_content` field in the history of assistant responses is removed for strict providers and kept for DeepSeek and models that require it; for Mistral models it is always removed. According to the description of [PR #17](https://github.com/mess-systems/mess-harness/pull/17), all 10 upstream build stages, typecheck, 455 tests and git hooks passed.

The fixes were made on the client side, but one client will not cover everyone. In the long run it makes sense to keep normalization of provider dialects at the [agentgateway](https://github.com/agentgateway/agentgateway) level as well: then any client behind the gateway will get the same behavior.

![Three findings of the day: pgvector halfvec above 4000d versus Qdrant 4096d HNSW, the max_completion_tokens limit of Mistral 5 Flash in RAG, and normalization of OpenAI-compatible API dialects](/images/blog/mess-harness-skills-weknora-stack-2026/02-rag-and-api-findings-light.png "Three findings of the day: pgvector skips HNSW for halfvec above 4000d and answers in 110–307 ms, Qdrant with 4096d HNSW in 76–117 ms; Mistral 5 Flash with max_completion_tokens 2048 cuts off the answer, with 16384 gives a clean EN↔RU answer; the fields store, content[] and reasoning_content are normalized in Mess Harness.")

## WeKnora on local 4096d embeddings

The third part is a live pilot of the [Tencent/WeKnora](https://github.com/Tencent/WeKnora) knowledge base. The stack: WeKnora, [ParadeDB](https://github.com/paradedb/paradedb), [Qdrant](https://github.com/qdrant/qdrant), [Redis](https://github.com/redis/redis) and docreader, plus the local [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B) in the [Q4_K_M](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF) quant on [llama.cpp](https://github.com/ggml-org/llama.cpp). The embedder produces 4096-dimensional vectors and takes about 6.5–6.6 GiB of video memory on the V100. The whole stack takes about 4.4 GiB of RAM and about 6.5–6.6 GiB of VRAM. Cloud models for answers are connected through [agentgateway](https://github.com/agentgateway/agentgateway): `deepseek-v4-pro`, `deepseek-v4-flash`, `deepseek-v4-flash-vision-exp`, `mistral/mistral-5-flash` and `mistral/mistral-medium-latest`.

### pgvector and Qdrant at 4096d

[pgvector](https://github.com/pgvector/pgvector) accepts 4096 dimensions in the `halfvec` type and does not fail. But an HNSW index for `halfvec` is built only up to 4000 dimensions, so for 4096d the index is silently skipped, the log keeps `No HNSW index for 4096-dim embeddings`, and search falls back to a sequential scan. Hybrid search in this mode took `110–307 ms`.

After switching WeKnora to `--profile qdrant`, 4096d vectors are indexed with native HNSW, and hybrid search latency dropped to `76–117 ms`.

| Vector store | Index for 4096d | Hybrid search |
|---|---|---:|
| pgvector, `halfvec` | HNSW skipped, sequential scan | `110–307 ms` |
| Qdrant, `--profile qdrant` | native HNSW | `76–117 ms` |

### Reasoning models in RAG

In [Mistral 5 Flash](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview), hidden reasoning and the visible answer share one `max_completion_tokens`. With the default limit of `2048`, reasoning used up the whole budget, and the answer was cut off before the first word. After raising the limit to `16384`, cross-language EN↔RU RAG over documents worked cleanly, with links to sources.

### Search without prefixes

In the previous note about Total-Recall-8B I wrote that the prefixes `query: ` and `passage: ` are required: without them, one of 10 pairs flipped. WeKnora, through generic OpenAI-compatible embeddings, sends raw text without these prefixes. Even so, hybrid and vector search still consistently pulled English, Russian and cross-language EN↔RU documents into the top 3. On this set of documents the missing prefixes did not get in the way, but the conclusion of the earlier check still holds: with prefixes, the separation between the correct fragment and a hard incorrect one was better.

## What came out of it

In one day the whole setup started working: the Mess Harness Linux client on Wayland and X11, signed skills from skills-registry inside the client, cloud models through agentgateway, traces in Langfuse, and WeKnora on local 4096d embeddings. For 4096d in WeKnora, Qdrant fits, not pgvector with `halfvec`. For reasoning models in RAG, the `max_completion_tokens` limit needs to be set with room for hidden reasoning. Differences between OpenAI-compatible API dialects are covered in the client for now, and the four rough edges of the `v0.2.0` installer are written down as work to do.

## Sources and projects

- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness), [PR #17](https://github.com/mess-systems/mess-harness/pull/17)
- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness), [`0.4.0-alpha.1`, commit `e018ed8b99`](https://github.com/deepseek-ai/deepseek-harness/commit/e018ed8b99eca2bef24dcd5299146e4e9ab002c4)
- [mess-systems/brand](https://github.com/mess-systems/brand)
- [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry), [release v0.2.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.2.0), [PR #18](https://github.com/mess-systems/skills-registry/pull/18), [`integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh)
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
