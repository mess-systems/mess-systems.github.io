---
title: "界面 DSL 到底能省多少 token：核查“最多 67%”的说法"
date: 2026-12-05T13:00:00+03:00
weight: 11
description: "OpenUI 的 README 声称比 JSON 最多少 67% 的 token。我们重算了他们的测量，换了比较基线，得到 12.5%。方法、表格、局限，以及任何人都能重跑的脚本。"
---

**导语：** OpenUI 项目的 README 写道：OpenUI Lang 比 JSON 最多少用 67% 的 token。我们在 mess.systems lab 用他们自己的文件复现了这次测量：OpenUI Lang 和 json-render 的数字与他们的表格精确到每个 token 都一致。随后我们更换了比较基线，节省幅度变成了 12.5%。下面是方法、表格、局限，以及任何人都可以用来自己重算的脚本。

## README 里的一个数字和三种比较基线

OpenUI 是一个 generative UI 框架：模型用一种专用语言的若干行来描述界面，运行时再根据预先定义的组件目录把这些行拼成屏幕。这种语言叫 OpenUI Lang。一行长这样：`title = TextContent("Contact Us", "large-heavy")`。README 在这种语言旁边给出了一个数字：比 JSON 最多少 67% 的 token。

它的来源在仓库的 `benchmarks/README.md` 里有说明。他们取七个界面场景：简单表格、图表、联系表单、仪表盘、价格页、设置面板和商品卡片。模型 `gpt-5.2` 在温度 0 下，对每个提示词生成一次 OpenUI Lang。然后厂商的解析器把得到的树转换成另外三种格式：YAML、面向 json-render（Vercel Labs）的 JSON Patch 流，以及 Thesys 自己的 JSON，即 C1。四种格式描述的是同一个界面。token 用 `gpt-5` 的编码统计。

在厂商的汇总表里，七个场景合计为：OpenUI Lang 4 800 个 token，YAML 9 122，json-render 10 180，C1 JSON 9 948。最大的 67.1% 对应一个场景，即联系表单，以及一个对手，即 json-render。表里其他格子的数字更小。

于是我们核查的问题是：拿什么来比较。节省幅度的大小取决于被比较的 JSON 是怎么写的。

## 方法：两个分词器，三组数据，现成的文件

我们只统计成品文本的长度。没有调用任何模型，也没有评估生成的可靠性。

**分词器。** `tiktoken` 中的 `o200k_base`：这是 OpenUI 对 `gpt-5` 使用的编码。以及 Qwen2.5 的 BPE（来自 Hugging Face 的 `tokenizer.json` 文件），作为本地模型的代表。

**数据。**

- A. 来自 OpenUI 仓库的七个样例（`benchmarks/samples`），每个场景四种格式。
- B. 来自 A2UI 仓库的 36 对“A2UI Express（`.a2ui`）与官方 A2UI v1.0 示例（JSON）”，按文件名配对。
- C. 一张指标卡片（标题、数值、趋势），由我们手写成五种格式。

**JSON 的基线。** 带缩进的 JSON，即它在仓库里的样子。以及由我们的脚本压缩后的同一份 JSON：去掉空格和换行，组件树保持不变。

被检查的克隆的提交：openui `1d0c9f5`，a2ui `aaf3b14`。测量完成于 2026 年 12 月 5 日。

## A：对带缩进的 JSON 节省 50%，对压缩的 JSON 节省 12.5%

七个场景合计，单位为 token：

| 格式 | `o200k_base` | Qwen2.5 | OpenUI Lang 更短的幅度（`o200k` / Qwen） |
|---|---|---|---|
| OpenUI Lang | 4 800 | 5 154 | |
| YAML（json-render） | 9 129 | 9 780 | 47.4% / 47.3% |
| json-render JSONL（RFC 6902 补丁） | 10 180 | 10 567 | 52.8% / 51.2% |
| C1 JSON，带缩进，即仓库里的样子 | 9 650 | 10 001 | 50.3% / 48.5% |
| C1 JSON，由我们压缩 | 5 487 | 5 759 | **12.5% / 10.5%** |

与厂商表格的核对：OpenUI Lang（4 800）和 json-render（10 180）的数字精确到 token 一致。YAML 相差 7 个 token（我们是 9 129，他们是 9 122）。C1 JSON 我们是 9 650，他们是 9 948，我们不知道差异的原因。

50% 和 12.5% 之间的差别从哪里来。带缩进的 JSON 含有大量空格和换行，而模型通常输出的 JSON 没有这些。压缩只去掉这些，值和键都保留。紧接着，行式 DSL 在 `o200k_base` 上节省 12.5%，在 Qwen 分词器上节省 10.5%。对于 dashboard 场景，我们的脚本显示 OpenUI Lang 在两个分词器上甚至比压缩的 JSON 更长（1 226 对 1 207，以及 1 424 对 1 382）。所有场景的逐场景数据在 `results.txt` 里。

对原始测量还有两点说明。所有样例都是 OpenUI Lang 经厂商的解析器转换成其他格式的结果。模型自己会写出的 JSON，没有人测量过。另外，厂商 README 里“4.9 秒对 14.2 秒”的延迟，是把联系表单的 token 数按每秒 60 个 token 换算出来的，背后没有时间测量。

## B：A2UI 有同样紧凑的格式，它短 44% 到 47%

A2UI 是一个开放协议，智能体在其中用 JSON 数据来描述界面。该项目有一个提案 A2UI Express：行式 DSL，几乎与 OpenUI Lang 一一对应。下面是 Express 写的一张指标卡片：

```
root = Card(col)
col = Column([title, value, trend])
title = Text("Monthly Revenue", "caption")
value = Text("$48,294")
trend = Text("+12.5% from last month", "body")
```

在 36 个官方示例上：

| 格式（36 对） | `o200k_base` | Qwen2.5 |
|---|---|---|
| A2UI Express（DSL） | 9 550 | 10 056 |
| A2UI JSON v1.0，全部消息，压缩 | 17 848 | 17 919 |
| A2UI JSON v1.0，带缩进，即仓库里的样子 | 31 420 | 31 971 |

Express 比压缩的 JSON 短 46.5%（`o200k_base`）和 43.9%（Qwen），比带缩进的 JSON 短 69.6% 和 68.5%。两者在内容上接近：Express 文件包含数据模型，而 JSON 带有更多辅助包装（`createSurface` 和数据消息）。

本节的结论很短。节省来自手法本身：对树的紧凑行式记法，没有重复的键和括号。任何项目都可以用这种手法。不过 A2UI Express 目前还只是提案：它的代码由环境变量 `A2UI_EXPRESS_ENABLED` 开启，不属于协议的稳定部分。

## C：对最初的小部件，最短的是工具调用

同一张指标卡片的五种记法：

| 格式 | `o200k_base` | Qwen2.5 |
|---|---|---|
| 带固定参数的工具调用（CopilotKit 和 AI SDK 的风格） | 31 | 36 |
| A2UI Express | 48 | 53 |
| OpenUI Lang | 51 | 56 |
| A2UI JSON v1.0 | 103 | 108 |
| json-render，JSON 规范 | 120 | 123 |

这五种记法中的组件和库各不相同，我们不保证表达力相等。所以这张表只说明数量级，证明不了什么。数量级是这样的：两种行式 DSL 的大小几乎相同，只有 JSON 方案的一半，而最短的方案出现在组件已经写好、模型只填写它的参数的时候。

## 测量得出什么

1. “最多 67%”这个说法，如果读作“相对带缩进的 JSON 或相对 JSON Patch，在最好的场景下”，是成立的。相对同一棵树的压缩 JSON，节省约为 10% 到 13%。
2. token 上的优势属于这种手法。A2UI Express 与 OpenUI Lang 处于同一量级，所以不能凭 token 长度在项目之间做选择。
3. 对最初的小部件，最简单的是带参数的工具调用。模型从你已经写好的组件中选择，输出 31 个 token。
4. 灵活界面的格式，值得按结构在目标本地模型上的可靠性来选：引用是否正确、有无遗漏、括号是否闭合。我们没有测量。建议用于核查的标准：一次修复后至少 95% 的回答结构有效。
5. 格式值得藏在“解析器、树、渲染器”接口后面，这样替换它就不必重写应用。

## 测量的局限

- 测量的是成品文件的长度。没有调用模型，所以生成的可靠性、速度和界面质量仍然未知。
- OpenUI 的样例由一个模型（`gpt-5.2`，温度 0）生成 OpenUI Lang，再由厂商的解析器转成其他格式。模型自己写出的 JSON 会更长还是更短，我们不知道。
- Qwen2.5 分词器作为本地模型的代表。我们没有运行真实的本地模型。
- A2UI Express 与 A2UI JSON 的比较，是在 A2UI 仓库的 36 个示例上做的。Express 仍是提案。
- C 节中的卡片是手写的，不同库的组件并不一一对应。
- C1 JSON 合计数的差异（我们 9 650，厂商 9 948）无法解释。
- 厂商关于可靠性的基准（结构有效率 json-render 为 80.2%，OpenUI Lang 为 96.5%，A2UI 在 1 104 次运行中有 35 次空白屏幕）由 OpenUI 的开发者自己搭建。我们没有找到独立核查。在各模型中，Qwen 在其中最弱。

## 如何复现

脚本 `bench_tokens.py`、卡片样例 `card/`、`requirements.txt` 和我们这次运行的结果 `results.txt`，位于 [blueprints 仓库](https://github.com/mess-systems/blueprints/tree/main/generative-ui/measurements)，与参考架构 [generative-ui](https://github.com/mess-systems/blueprints/tree/main/generative-ui) 放在一起。

```
git clone https://github.com/thesysdev/openui
git clone https://github.com/a2ui-project/a2ui
git -C openui checkout 1d0c9f5
git -C a2ui checkout aaf3b14
# 把 Hugging Face 上 Qwen/Qwen2.5-7B-Instruct 的 tokenizer.json 保存为 qwen_tok.json
pip install -r requirements.txt
python bench_tokens.py --openui ./openui --a2ui ./a2ui --qwen-tokenizer ./qwen_tok.json --card ./card
```

脚本对每个分词器打印三个块：A（七个场景，分场景和合计）、B（36 对 A2UI）、C（卡片）。如果没有 Qwen 文件，`o200k_base` 上的运行仍会通过。如果检出的提交不同，脚本会给出警告：文章中的数字对应上面的提交。
