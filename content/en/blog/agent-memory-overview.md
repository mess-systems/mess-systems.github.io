---
title: "Memory of AI agents: where I start figuring it out"
date: 2026-12-15T23:00:00+03:00
weight: 24
description: "An overview note: what is called the memory of AI agents, what place it takes in a company, what research says, which approaches and notable representatives exist, and two examples, cocomem from CocoIndex and Hy-Memory-30B-A3B."
---

**Lead:** I decided to study more closely how to manage the memory of AI agents and what place it takes in a company. Below is my first overview: what is called agent memory, which levels exist from a session to a company, what research says, which implementation approaches exist and who among the notable players claims what. At the end there are two recent examples, cocomem from CocoIndex and Hy-Memory-30B-A3B from Tencent.

## Why I took up agent memory

Coding agents write their work to disk: every request, answer, tool call and its result. The authors of cocomem write that on the machine where they built it, this is about 1300 sessions and 2.2 GB, and that a new session does not load these transcripts automatically ([cocomem announcement post](https://cocoindex.io/blogs/cocomem/)). Compaction, that is, compressing a long session into a summary, can also leave only a retelling of past turns.

I became interested in how to store this history, who decides what in it matters, and how to arrange this for a whole company, where there are many agents and they work for different people. The topic is large, so I start with an overview: sort out the concepts, look at the research and compare approaches on two recent projects.

## What is called agent memory

A model's context window is limited, and between sessions it is reset. Agent memory usually means everything that carries knowledge from past experience into future work. In the article [“The components of agent memory”](https://www.anthropic.com/research/components-of-agent-memory) (06.11.2026), Anthropic defines agent memory as knowledge that an agent gains from experience, including interaction with people and assigned tasks, and keeps between sessions in the form of context that can be read later. In the article [“The bitter lesson for agent memory”](https://hatchery.build/blog/the-bitter-lesson-for-agent-memory) (Hatchery, 02.12.2026), Arjun Kumar describes a memory system through three processes: encoding experience, consolidating it and retrieving it.

The survey [“Memory in the Age of AI Agents”](https://arxiv.org/abs/2512.13564) (December 2025) proposes looking at memory from three sides:

- **forms:** token-level (text in external storage), parametric (knowledge in the model's weights) and latent (hidden states);
- **functions:** factual memory (facts), experiential memory (experience) and working memory (the working memory of the current task);
- **dynamics:** how memory is formed, changes and is retrieved.

An earlier survey, [“From Human Memory to AI Memory”](https://arxiv.org/abs/2504.15965) (April 2025), maps the memory of AI systems to the categories of human memory and lays out the works along three dimensions: object, form and time.

The memory types that appear most often in tool documentation are convenient to put into a table. The names are taken from the [LangMem conceptual guide](https://langchain-ai.github.io/langmem/concepts/conceptual_guide/).

| Type | What it stores | Example for an agent |
|---|---|---|
| Working | what is needed right now in the current task | the contents of the context window, the summary after compaction |
| Episodic | past experience as a whole: the situation, the course of action, the result | a record of how the build was fixed last time |
| Semantic | facts and knowledge | user preferences, how the project is organized |
| Procedural | how to act | rules in [AGENTS.md](https://agents.md/) and [Agent Skills](https://agentskills.io/) |

The AGENTS.md site describes it as a “README for agents”: a separate, predictable place with instructions for coding agents, used by more than 60 thousand open-source projects. Agent Skills describe a skill as a folder with a `SKILL.md` file that holds instructions on how to perform a specific task and, if needed, scripts and templates. The documentation directly calls this procedural knowledge packaged into portable, version-controlled folders that the agent loads as needed. For me, this is exactly the procedural memory of a project: it lives in git, a person reads it, and changes go through review.

## What place memory takes in a company

Here I am still reasoning as a reader who is figuring things out. I find it convenient to look at agent memory by levels: each has its own lifetime, its own authors and its own readers.

| Level | What usually lives there | Who writes | Who reads |
|---|---|---|---|
| Session | conversation turns, tool calls, the summary after compaction | the agent and the environment it runs in | the same agent, sometimes a person during an investigation |
| Project | AGENTS.md, skills, architecture decisions, session history for the repository | people through git and review, agents on assignment | agents working in this project, and new members |
| Employee | preferences, habitual working style, repeated instructions | the person and their agents | this person's agents |
| Company | decisions, their reasons, agreements, proven components | people who confirm decisions | employees and agents of the company within access rights |

Company-level memory is often spoken of as a company brain. For now I understand this as a shared memory of decisions, their reasons and agreements, where every record has a source and access to records is limited by rights. Confirmed decisions live in git, and a pull request serves as the confirmation, while a fact extracted by a model remains a draft until a person checks it. Cognee describes a similar scenario: in the project's README it is called [“Build a Company Brain”](https://github.com/topoteretes/cognee), bringing documentation, correspondence, tickets, code and agent work into a shared memory, so that a decision is linked to the discussion and the implementation behind it.

A separate question is who writes memory. It can be written by the agent itself during work, by a background process between sessions, or by a person. Anthropic describes background analysis of past logs as dreaming: when idle, the agent reviews transcripts, corrects errors in its notes and assembles new representations from them, for example a wiki with links between pages. Kumar divides memory systems into open-loop and closed-loop: the former write and insert memory by predefined rules, the latter let the agent search and edit memory itself with tools.

For a company, access rights, the provenance of every record and the question of what to do with outdated decisions are added to this. Zep and Graphiti, for example, keep a validity window for every fact: when it became true and when it was replaced ([Graphiti README](https://github.com/getzep/graphiti)).

### Access rights to shared memory

When memory is shared across a company, it gets a question that the memory of one person does not have: who can read what from it. Ready-made systems differ in how finely they can divide access. There are three levels:

| Access level | What it restricts | Examples |
|---|---|---|
| Space and knowledge base | the whole knowledge base is visible to one audience | [WeKnora](https://github.com/Tencent/WeKnora), Onyx in the Community edition |
| Dataset | a set of data inside the memory system, read/write/delete/share rights for users, tenants and roles | [Cognee](https://github.com/topoteretes/cognee) in multi-user mode |
| Document or tree node | an individual document or page, including by rights from the source system | Onyx Enterprise with permission sync from the source, the relationship model in [OpenFGA](https://github.com/openfga/openfga) |

Without filtering by rights before search, corporate memory has two outcomes. Either it leaks: the agent searches under a shared service account and can quote to an employee a document that employee is not allowed to see. Or it has to be reduced to the rule “one knowledge base, one audience”, that is, splitting knowledge across bases by hand and duplicating what several teams need. For rights to reach the document, the access decision is moved to a separate layer, for example OpenFGA, and the list of allowed documents is passed to search in advance (pre-filtering), while the agent answering a person searches in the intersection of its own rights and that person's rights. A detailed review of WeKnora and Onyx, the permission model of Feishu (Lark) Wiki v2 and an OpenFGA schema are in the note [“Corporate memory of people and agents: WeKnora, Onyx and access rights through OpenFGA”](/blog/weknora-vs-onyx-company-brain-2026/).

### Wiki as a form of corporate memory

Summaries and wikis that the agent assembles when idle are mentioned above. [Tencent/WeKnora](https://github.com/Tencent/WeKnora) shows what this looks like in a ready-made open-source product: over one knowledge base work hybrid RAG, an agent and a Wiki mode that itself generates linked Markdown pages of entities and concepts with links to the source fragments. The pages have versions that show who edited them (pipeline, agent, person or rollback), and rollback to a previous version. Such a Wiki is closer to the semantic memory of a company than to a session log: both a person and an agent read it. Permissions in WeKnora, however, are set at the knowledge base level, not at the level of an individual page (see the [review](/blog/weknora-vs-onyx-company-brain-2026/)).

## What research says

**MemGPT** ([paper](https://arxiv.org/abs/2310.08560), October 2023) proposed virtual context management modeled on the memory hierarchy in operating systems: data moves between fast memory in the context and slow external memory. Letta grew out of this project.

**Sleep-time compute** ([paper](https://arxiv.org/abs/2504.13171), April 2025) proposes that the model “think” about the context in advance, when idle, before the question arrives. According to the authors, this can reduce compute during the answer by about 5 times at the same accuracy. The authors also write that the benefit of this approach correlates well with how predictable the future question is. Kumar cites this work and retells its conclusion as follows: preparing memory in advance helps most when questions are predictable, and when they are hard to predict, it is better to spend compute at answer time.

**Anthropic**, in the article mentioned above, shows that newer models are better at choosing what to write to memory. In the example with the game Pokémon Red, the old model wrote 413 memory files in 225 folders, while the new one got by with nine files and got further. Another conclusion of Anthropic: strong models benefit more from being given the freedom to decide themselves what matters than from predefined rigid rules for writing.

**Hatchery** tested the opposite approach: keep the raw event log and give the agent SQLite FTS5 full-text search and SQL over it. The main result of the article: “Allowing an agent to run SQL queries and search over its own event log beats or matches specialised memory systems in all major memory benchmarks and scales with model intelligence”. The authors' explanation: extraction at write time loses information because it tries to guess future questions, while search over the log defers compression until the moment of the question (“defers compression until query time”). On Continual Learning Bench, adding a wiki assembled by background dreaming helped weak and medium models and gave no gain for the strongest ones. All of these are results of the Hatchery authors themselves.

At the same time, Hatchery writes that searching the log on every request can be impractical, for example where response latency matters. So the article proposes building memory as a hierarchy of derived representations on top of an immutable log:

- **L0 (Hot Cache):** ready materialized views, access in zero steps, size depends on access frequency;
- **L1 (Index):** pointers into the event log, access in one step;
- **L2 (Event Log):** the lossless log, the source of truth.

The authors promise to describe an implementation of this scheme in the next article.

**Benchmarks.** [LongMemEval](https://arxiv.org/abs/2410.10813) (October 2024) tests five long-term memory abilities of chat assistants: information extraction, multi-session reasoning, temporal reasoning, knowledge updates and abstaining when the history has no answer. 500 questions in total. [BEAM](https://arxiv.org/abs/2510.27246) (October 2025) builds long coherent dialogues of up to 10 million tokens and contains 100 dialogues and 2000 verified questions. [LongMemEval-V2](https://arxiv.org/abs/2605.12493) (May 2026) tests how an agent absorbs experience of working in a specific environment: 451 questions and histories of up to 500 trajectories. In all three, the history consists of dialogues or web agent trajectories. These benchmarks have no test on the real history of coding sessions, and the authors of cocomem write that they designed such a test but have not run it yet.

## What implementation options exist

If I gather the approaches I came across, several groups emerge.

1. **Rule files in the repository.** AGENTS.md, CLAUDE.md, skills. This is procedural memory, maintained by people, and it goes through review.
2. **Memory blocks in the context.** The agent itself edits small blocks of text that always sit in the system prompt. This is how Letta works.
3. **Fact extraction at write time.** The model analyzes every turn and saves separate facts to a vector store, then top-k matches are inserted on request. This is how Mem0 works, and Kumar classifies it as open-loop.
4. **Knowledge graph with time.** Facts become relations between entities, and every relation has a validity period and a link to the source data. This is how Graphiti and Cognee work.
5. **Summaries and wikis assembled when idle.** Codex, according to Hatchery's description, turns past sessions in the background into markdown files with links to the raw transcripts. Anthropic describes a similar process as dreaming.
6. **Raw log plus search.** Nothing is extracted in advance; the agent searches the log itself through FTS and SQL. Hatchery and cocomem tested this path.

For me, the main difference between the groups is when the decision about what matters is made. With fact extraction it is made at the moment of writing, and some details are lost before the question is known. With search over the log the decision is deferred until the moment of the question, but the agent spends more tokens reading the history.

## Who claims leadership in agent memory

Below are the most notable representatives I found. I quote claims about quality and leadership as the companies themselves formulate them.

**Letta (formerly MemGPT).** A platform for stateful agents, Apache-2.0 ([repository](https://github.com/letta-ai/letta), the current code is now in [letta-ai/letta-code](https://github.com/letta-ai/letta-code)). Memory is organized into blocks: strings that the agent edits with memory tools. Blocks attached to an agent are pinned in the system prompt, and one block can be attached to several agents ([documentation](https://docs.letta.com/v1-sdk/concepts/stateful-agents)). All messages are stored, so old messages remain available even after compaction. It stands out in that the agent manages its own memory, an idea from the MemGPT paper.

**Mem0.** “The Memory Layer for AI Agents”, Apache-2.0 ([repository](https://github.com/mem0ai/mem0)). It extracts separate facts from conversations and stores memory at the user, session and agent levels. There is a library, a self-hosted server and a cloud platform. In April 2026, Mem0 introduced a new algorithm: single-pass extraction, append-only, without rewriting, and search across meaning, BM25 keywords and entities at once. According to Mem0, the new algorithm scores 94.4 on LongMemEval and 64.1 on BEAM 1M. It is also stated there that the figures refer to the managed platform with proprietary optimizations that are not in the open-source SDK.

**Zep and Graphiti.** Graphiti, Apache-2.0, is a framework for building temporal context graphs: facts store what is true now and what was true before, and are traceable to the source episodes ([repository](https://github.com/getzep/graphiti)). Zep calls itself an enterprise context layer for agents, with governed access to company knowledge ([website](https://www.getzep.com/)). At the same time, the Graphiti README explicitly writes that neither Graphiti nor Zep is positioned as an agent memory product: Graphiti builds graphs, and Zep combines, governs and delivers company context. The [Zep paper](https://arxiv.org/abs/2501.13956) (January 2025) claims 94.8% versus 93.4% for MemGPT on the DMR benchmark.

**MemOS.** A “Memory Operating System” from MemTensor, Apache-2.0 ([repository](https://github.com/MemTensor/MemOS)). Memory is stored as a graph that can be browsed and edited. Several knowledge bases are managed as composite memory cubes with isolation and sharing between users, projects and agents. The [paper](https://arxiv.org/abs/2507.03724) describes MemCube as a unit that stores memory content together with metadata, such as provenance and versions.

**Cognee.** An open-source memory platform for agents, Apache-2.0 ([repository](https://github.com/topoteretes/cognee)). It turns documents, code and conversations into a self-hosted knowledge graph. The API consists of four operations: `remember`, `recall`, `forget` and `improve`. It separately highlights the company brain scenario.

**LangMem.** A LangChain library, MIT ([repository](https://github.com/langchain-ai/langmem)). It gives the agent tools to write and search memory during a conversation, and a background manager that extracts, consolidates and updates knowledge. It is built into LangGraph storage. It is interesting for its clear classification into semantic, episodic and procedural memory.

**Built-in memory at large providers.** These are proprietary features for users; they have no license.

- **OpenAI, ChatGPT.** Memory works in two ways: “saved memories”, which the user asked to remember, and “chat history”, inferences from past chats. The user can turn off each part and use Temporary Chat ([announcement and updates](https://openai.com/index/memory-and-new-controls-for-chatgpt/)).
- **Anthropic, Claude.** Memory stores working context and preferences, a separate memory is created for each project, the user sees and edits the memory summary, and there is incognito chat ([announcement](https://claude.com/resources/articles/memory), 11.09.2025).
- **Google, Gemini.** The app can draw on past chats and remember details and preferences; Temporary Chats are not saved and are not used for personalization ([announcement](https://blog.google/products-and-platforms/products/gemini/temporary-chats-privacy-controls/), 13.08.2025).

| Representative | Approach | License | What stands out |
|---|---|---|---|
| Letta (MemGPT) | memory blocks in the context, the agent edits them itself, all messages stored | Apache-2.0 | self-editing memory, shared blocks for several agents |
| Mem0 | fact extraction at write time, vector, keyword and entity search | Apache-2.0 | user, session, agent levels; library, server, cloud |
| Zep / Graphiti | temporal context graph with fact validity windows | Graphiti: Apache-2.0; Zep: commercial service | history of fact changes and links to source episodes |
| MemOS | memory graph, memory cubes | Apache-2.0 | isolation and sharing between users, projects and agents |
| Cognee | knowledge graph from documents, code and conversations | Apache-2.0 | company brain scenario |
| LangMem | extraction and consolidation, hot path and background | MIT | LangGraph integration, classification of memory types |
| ChatGPT, Claude, Gemini | built-in memory of the apps | proprietary | user control over memory |
| cocomem | raw log plus FTS5 and SQL | Apache-2.0 | no model, local, history of coding agents |
| Hy-Memory-30B-A3B | a model that writes memory inside frameworks | Apache-2.0 | a separate model for the write path |

## Example 1: cocomem from CocoIndex

[cocomem](https://github.com/cocoindex-io/cocomem) was released on 14.12.2026, as described in the [announcement post](https://cocoindex.io/blogs/cocomem/). The license is Apache-2.0. It indexes the session history of coding agents into a local SQLite database with an FTS5 full-text index. A background process keeps the index up to date while sessions are running. No model is used, and there are no embeddings. The README opens with the phrase “The log is the memory”.

The authors explicitly write that the idea comes from the Hatchery article. Their reasoning is as follows: everything a specialized memory system stores is derived from the same sessions, and some of it is discarded in the process. When the model is strong enough, it can derive what is needed from the raw sessions itself.

How it works:

- logs are parsed into events with a type: `prompt`, `answer`, `tool_call`, `tool_result` and others;
- the agent searches through the CLI (`search`, `read`, `sessions`, `brief`, `query`) or through an MCP server;
- every result has an address of the form `<session>:<seq>`, so the conversation around the found place can be opened;
- for Claude Code, a skill and two hooks are added: a short summary of recent work at session start and a pointer to past turns after compaction.

The authors show how cocomem implements the layers from the Hatchery article: coding agents already write the log (L2), cocomem adds an index (L1) and a small summary of ready answers (L0).

On the composition of the log, the authors give a curious figure: in a sample of 150 Claude Code files, what the user and the agent said takes 2.8% of the bytes, and the rest is tool calls and results, thinking blocks and service records of the agent environment. About half of the messages with the user role are also written by the agent environment.

**Results.** In the authors' tests, Claude Code with cocomem answered 56.3 of 60 LongMemEval V1-S questions correctly, versus 12.0 without it (Sonnet 5.5). A growth of 2.4 to 4.7 times. At the same time, the agent with cocomem spends more tokens because it reads the history. The histories in these tests were dialogues, and all runs were on Claude Code.

**The user's words continue to apply.** The cocomem instructions formulate three principles: what the user wrote earlier in this project may continue to apply; before answering, it is worth checking what the user said earlier on this topic; the text of agents and tools should be treated as a record. Since every result is marked with a type, the agent can tell the user's words from tool output. The authors write that this reduces the risk that old text controls a new session, but does not remove it completely. This principle seems to me an important detail for protection against prompt injection through one's own history.

**Limitations the authors write about.** The index stores history only as far back as the agent keeps its logs. The text of tool calls and results is truncated to 4000 characters, other text to 16,000. Known secret formats are replaced with `[redacted]`.

### How cocomem handled the history of my coding agents

I ran cocomem 0.1.5 on the history of my coding agents. The index included the history of Codex and OpenCode: 120 sessions and 4,648 events. The first build took 69 seconds.

For the check I took 12 questions about past work. These are questions of the same kind that come up for me when working with coding agents: which error occurred and how it was fixed, which command helped, where a file is saved, what we decided earlier and why, which sessions changed a specific file. Two questions were a negative control: the history has no answer to them. Such a set differs from LongMemEval and BEAM, where the history consists of dialogues.

| Result | Questions |
|---|---:|
| Correct, including both negative controls with an empty result | 10 |
| Partial | 2 |
| Incorrect | 0 |

The error and its fix, the command that helped, the place where a file was saved, exact identifiers, earlier decisions and sessions that touched a file were found well. A partial answer came up in two cases. First: a Russian question was asked in a different word form than in the history. Second: the question concerned unfinished work that has no resolution in the history.

Limitations of version 0.1.5 that showed up in this check:

- **Russian language.** The full-text index uses the `unicode61` tokenizer without stemming, so search goes by the exact word form. For Russian history, searching by the word stem with `*` or by Latin script helps: names of tools, commands, files.
- **Secrets.** Known secret formats are hidden. In a check on synthetic data, tokens of the form `hf_`, `hvs.`, JWTs and passwords in URLs were not hidden. On my history, a token of a custom format pasted into a prompt also remained in the index unmasked. So the index should be treated as a store of secrets.
- **Source selection.** `init -y` immediately indexes all sources it finds; the set can be restricted only after the first build.
- **Log formats.** Each coding agent stores history in its own way. According to the README, Claude Code, Codex, Gemini CLI, opencode, Cursor and Antigravity are supported. OpenCode 2.x sessions written to the new tables are not indexed in this version.
- **Background process.** Any cocomem command, including `daemon status`, starts the stopped background process again.

## Example 2: Hy-Memory-30B-A3B from Tencent

[Hy-Memory-30B-A3B](https://huggingface.co/tencent/Hy-Memory-30B-A3B) from Tencent Hunyuan represents the other pole. The license is Apache-2.0. The model card calls it a compact long-term memory writing model (about 3 billion active parameters) that performs the write path inside external memory frameworks. It replaces the general-purpose LLM inside Mem0, MemOS and Hy-Memory and decides which information to keep, how precisely to represent it and how new evidence should update the memory bank. Search and answering remain with the framework and the answering model.

Training went in two stages: Memory On-Policy Distillation and Attributed Memory Reinforcement Learning ([technical report](https://arxiv.org/abs/2610.22196), 15.10.2026). According to the authors, on fixed 20% subsamples of the benchmarks the model took first place in all four frameworks, including EverMemOS, which did not participate in training, with an average of 55.49 versus 54.62 for Claude Opus 5. This is an evaluation of the quality of writing to the memory bank.

The model is built on the {{< glossary_tooltip text="MoE" term_id="mixture-of-experts" >}} architecture, and the card lists English and Chinese. How it writes memory in Russian, I do not know yet. There are [GGUF versions](https://huggingface.co/tencent/Hy-Memory-30B-A3B-GGUF) for llama.cpp. Alongside it, Tencent develops the [Hy Memory](https://github.com/Tencent-Hunyuan/Hy-Memory) framework and the MemHub app, which collects the history of Claude Code, Cursor, Codex, OpenCode and Qwen Code into one local directory.

If the two examples are put side by side, this is the picture:

| | cocomem | Hy-Memory-30B-A3B |
|---|---|---|
| What it is | a local index of coding agent history | a memory writing model |
| When it is decided what matters | at the moment of the question | at the moment of writing |
| Is a model needed | no | yes, it is the model itself |
| What is stored | raw events with a type and an address | extracted and merged records in the framework's memory bank |

I would like to check whether these approaches can be combined. The raw log remains the source of truth, and on top of it an optional layer of extracted decisions: the writing model goes through new sessions, writes down decisions, user instructions and pitfalls found, and every record keeps a link to the source place in the log and a date. Then the summary can be read quickly, and a detail can be found in the log if needed. A similar idea exists in Hatchery in the form of an L0 cache with links to the events it was derived from. How this works in practice is still to be checked.

## What I try next

The first check of cocomem on the history of Codex and OpenCode gave 10 correct answers out of 12 and two partial ones. Next I am interested in expanding my set of questions and seeing how search over the log answers questions about decisions that later changed. I would also like to understand how the event log of agents relates to traces in Langfuse and how procedural memory in AGENTS.md and skills coexists with the memory the agent finds itself. When there are results, I will publish them.
