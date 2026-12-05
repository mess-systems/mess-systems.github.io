---
title: "How many tokens a UI DSL really saves: checking the \"up to 67%\" claim"
date: 2026-12-05T13:00:00+03:00
weight: 11
description: "The OpenUI README claims up to 67% fewer tokens than JSON. We recomputed their measurement, changed the baseline and got 12.5%. Method, tables, limits and a script anyone can rerun."
---

**Lead:** The README of the OpenUI project says that OpenUI Lang uses up to 67% fewer tokens than JSON. In the mess.systems lab we reproduced their measurement on their own files: the numbers for OpenUI Lang and json-render matched their table to the token. Then we changed the comparison baseline, and the saving turned into 12.5%. Below are the method, the tables, the limits and the script anyone can use to recompute everything.

## One figure in the README and three comparison baselines

OpenUI is a generative UI framework: the model describes an interface in lines of a special language, and the runtime builds a screen from them out of a predefined catalog of components. The language is called OpenUI Lang. A line looks like this: `title = TextContent("Contact Us", "large-heavy")`. Next to this language the README states a figure: up to 67% fewer tokens than JSON.

Where it comes from is explained in the repository's `benchmarks/README.md`. They take seven interface scenarios: a simple table, a chart, a contact form, a dashboard, a pricing page, a settings panel and a product card. The model `gpt-5.2` at temperature 0 generates OpenUI Lang once for each prompt. Then the vendor's parser converts the resulting tree into three other formats: YAML, a JSON Patch stream for json-render (Vercel Labs) and Thesys's own JSON, C1. All four formats describe the same interface. Tokens are counted with the `gpt-5` encoding.

In the vendor's summary table, the sum over the seven scenarios is: OpenUI Lang 4,800 tokens, YAML 9,122, json-render 10,180, C1 JSON 9,948. The maximum of 67.1% belongs to one scenario, the contact form, and to one rival, json-render. The other cells of the table are smaller.

Hence the question of our check: what to compare against. The size of the saving depends on how the JSON being compared with is written.

## Method: two tokenizers, three datasets, ready-made files

We counted only the length of finished texts. No model was called and the reliability of generation was not evaluated.

**Tokenizers.** `o200k_base` from `tiktoken`: this is the encoding OpenUI uses for `gpt-5`. And the Qwen2.5 BPE (the `tokenizer.json` file from Hugging Face) as a stand-in for local models.

**Data.**

- A. Seven samples from the OpenUI repository (`benchmarks/samples`), four formats per scenario.
- B. 36 pairs "A2UI Express (`.a2ui`) and the official A2UI v1.0 example (JSON)" from the A2UI repository, matched by file name.
- C. One metric card (title, value, trend), written by us by hand in five formats.

**Baselines for JSON.** JSON with indentation, as it lies in the repositories. And the same JSON minified by our script: spaces and line breaks removed, the component tree unchanged.

Commits of the checked clones: openui `1d0c9f5`, a2ui `aaf3b14`. The measurement was made on 5 December 2026.

## A: against indented JSON the saving is 50%, against minified JSON 12.5%

Total over the seven scenarios, in tokens:

| Format | `o200k_base` | Qwen2.5 | OpenUI Lang is shorter by (`o200k` / Qwen) |
|---|---|---|---|
| OpenUI Lang | 4,800 | 5,154 | |
| YAML (json-render) | 9,129 | 9,780 | 47.4% / 47.3% |
| json-render JSONL (RFC 6902 patches) | 10,180 | 10,567 | 52.8% / 51.2% |
| C1 JSON with indentation, as in the repository | 9,650 | 10,001 | 50.3% / 48.5% |
| C1 JSON, minified by us | 5,487 | 5,759 | **12.5% / 10.5%** |

Comparison with the vendor's table: the numbers for OpenUI Lang (4,800) and json-render (10,180) matched to the token. YAML differs by 7 tokens (9,129 for us, 9,122 for them). C1 JSON is 9,650 for us and 9,948 for them, and we do not know the reason for the gap.

Where the difference between 50% and 12.5% comes from. Indented JSON contains many spaces and line breaks, while a model usually outputs JSON without them. Minification removes only that: values and keys stay in place. Right after it, the line-based DSL saves 12.5% on `o200k_base` and 10.5% on the Qwen tokenizer. For the dashboard scenario our script shows that OpenUI Lang is even longer than minified JSON on both tokenizers (1,226 against 1,207 and 1,424 against 1,382). Per-scenario data for all scenarios is in `results.txt`.

Two more remarks on the original measurement. All samples are OpenUI Lang converted to the other formats by the vendor's parser. The JSON a model would write by itself has not been measured by anyone. And the latency "4.9 s against 14.2 s" in the vendor's README is a recomputation of the contact form's tokens at 60 tokens per second; there is no time measurement behind it.

## B: A2UI has the same kind of compact format, and it is 44-47% shorter

A2UI is an open protocol in which the agent describes an interface as data in JSON. The project has a proposal, A2UI Express: a line-based DSL that is almost one to one like OpenUI Lang. Here is a metric card in Express:

```
root = Card(col)
col = Column([title, value, trend])
title = Text("Monthly Revenue", "caption")
value = Text("$48,294")
trend = Text("+12.5% from last month", "body")
```

On the 36 official examples:

| Format (36 pairs) | `o200k_base` | Qwen2.5 |
|---|---|---|
| A2UI Express (DSL) | 9,550 | 10,056 |
| A2UI JSON v1.0, all messages, minified | 17,848 | 17,919 |
| A2UI JSON v1.0, with indentation, as in the repository | 31,420 | 31,971 |

Express is shorter than minified JSON by 46.5% (`o200k_base`) and 43.9% (Qwen), and shorter than indented JSON by 69.6% and 68.5%. The comparison is close in content: an Express file includes the data model, while the JSON carries more service wrapping (`createSurface` and data messages).

The conclusion of this section is short. The saving comes from the technique itself, a compact line-based notation of the tree without repeated keys and brackets. It is available to any project. A2UI Express is still a proposal, though: its code is switched on by the environment variable `A2UI_EXPRESS_ENABLED`, and it is not part of the stable part of the protocol.

## C: for the first widgets, the shortest option is a tool call

The same metric card in five notations:

| Format | `o200k_base` | Qwen2.5 |
|---|---|---|
| Tool call with fixed arguments (CopilotKit and AI SDK style) | 31 | 36 |
| A2UI Express | 48 | 53 |
| OpenUI Lang | 51 | 56 |
| A2UI JSON v1.0 | 103 | 108 |
| json-render, JSON specification | 120 | 123 |

The components and libraries in these five notations differ, and we do not guarantee equal expressiveness. So the table illustrates orders of magnitude and proves nothing. The order is this: two line-based DSLs give almost the same size and are half the size of the JSON variants, and the shortest variant is obtained when the component is already written and the model only fills in its arguments.

## What follows from the measurement

1. The claim "up to 67%" is true if read as "against indented JSON or against JSON Patch, in the best scenario". Against minified JSON of the same tree the saving is about 10-13%.
2. The token advantage belongs to the technique. A2UI Express gives the same order as OpenUI Lang, so you cannot choose between projects by length in tokens.
3. For the first widgets, the simplest option is a tool call with arguments. The model chooses from components you have already written and produces 31 tokens.
4. The format for flexible screens is worth choosing by the reliability of the structure on the target local model: correct references, omissions, closed brackets. We did not measure it. The proposed criterion for the check: at least 95% structurally valid answers with one repair.
5. The format is worth hiding behind the interface "parser, tree, renderer"; then replacing it does not require rewriting the application.

## Limits of the measurement

- The length of finished files was measured. Models were not called, so reliability of generation, speed and the quality of screens remain unknown.
- The OpenUI samples were generated by one model (`gpt-5.2`, temperature 0) in OpenUI Lang and converted to the other formats by the vendor's parser. We do not know whether JSON that a model wrote by itself would be longer or shorter.
- The Qwen2.5 tokenizer stands in for local models. We did not run a real local model.
- The comparison of A2UI Express with A2UI JSON was made on 36 examples from the A2UI repository. Express remains a proposal.
- The card in section C was written by hand, and components of different libraries do not match one to one.
- The gap in the total for C1 JSON (9,650 for us, 9,948 for the vendor) could not be explained.
- The vendor's reliability benchmark (structural validity 80.2% for json-render against 96.5% for OpenUI Lang, blank screens in A2UI in 35 of 1,104 runs) was assembled by the OpenUI developers themselves. We found no independent check. Among the models, Qwen turned out the weakest in it.

## How to reproduce

The script `bench_tokens.py`, the card samples `card/`, `requirements.txt` and the results of our run `results.txt` are in the [blueprints repository](https://github.com/mess-systems/blueprints/tree/main/generative-ui/measurements), next to the blueprint [generative-ui](https://github.com/mess-systems/blueprints/tree/main/generative-ui).

```
git clone https://github.com/thesysdev/openui
git clone https://github.com/a2ui-project/a2ui
git -C openui checkout 1d0c9f5
git -C a2ui checkout aaf3b14
# save tokenizer.json of Qwen/Qwen2.5-7B-Instruct from Hugging Face as qwen_tok.json
pip install -r requirements.txt
python bench_tokens.py --openui ./openui --a2ui ./a2ui --qwen-tokenizer ./qwen_tok.json --card ./card
```

The script prints three blocks for each tokenizer: A (seven scenarios, per scenario and in total), B (36 A2UI pairs), C (the card). If the Qwen file is missing, the run on `o200k_base` still goes through. If the checked-out commit differs, the script warns you: the numbers in the article refer to the commits above.
