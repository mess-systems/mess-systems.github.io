---
title: "COBIT 7 与可行系统模型：我在一条脚注里发现了什么"
date: 2026-12-26T16:18:00+03:00
weight: 36
draft: false
description: "在学习 COBIT 7 时，我在原则章节里看到一条脚注，指向 2018 年 HICSS 的一篇论文。该论文用斯塔福德·比尔的可行系统模型拆解了一家真实公司的 IT 治理体系。本文简要介绍 COBIT 7，并梳理 Acerta 案例研究。"
---

我正在学习 ISACA 于 [2026 年 11 月 19 日发布](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform)的新版 [COBIT 7](https://www.isaca.org/resources/cobit)。在治理体系原则那一章中，第六条原则带有一条脚注，指向 [Huygh 与 De Haes 在 HICSS-51（2018）发表的论文](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf)，内容是将[斯塔福德·比尔](https://en.wikipedia.org/wiki/Stafford_Beer)的[可行系统模型（VSM）](https://en.wikipedia.org/wiki/Viable_system_model)应用于 IT 治理。

下面先简短介绍 COBIT 7，再梳理这篇论文中的 Acerta 案例。

## 什么是 COBIT 7

{{< glossary_tooltip text="COBIT" term_id="cobit" >}} 7 是 ISACA 面向{{< glossary_tooltip text="企业信息与技术治理（EGIT）" term_id="egit" >}}的总框架。它与 {{< glossary_tooltip text="DTEF" term_id="dtef" >}}（[Digital Trust Ecosystem Framework](https://www.isaca.org/digital-trust)）互补，包含五份核心出版物：引言与方法论、{{< glossary_tooltip text="治理与管理目标" term_id="governance-and-management-objectives" >}}目录、*Design Guide*、*Implementation Guide*，以及全新的{{< glossary_tooltip text="治理体系" term_id="governance-system" >}}绩效管理与评估指南。

书的开头先说明了 COBIT 不是什么：它不是 IT 环境的完整描述，不是业务流程框架，也不是技术标准。它不替公司做决定——不选战略、架构或预算，而是定义一组组件，说明需要做哪些决策、怎么做以及由谁负责。

### 治理与管理分离

COBIT 的基础划分在{{< glossary_tooltip text="治理（governance）" term_id="governance" >}}与{{< glossary_tooltip text="管理（management）" term_id="management" >}}之间：

- **治理**（**EDM** 域，5 项目标）：董事会或治理机构评估利益相关方需求，通过优先级与决策设定方向，并跟踪达成情况。
- **管理**（4 个域，35 项目标）：执行管理层在既定方向内规划、建设、运行并监控各项活动。四个域分别是：**APO**（14 项——战略、架构、风险、安全、数据）、**BAI**（11 项——项目群、需求、变更、项目）、**DSS**（6 项——运维、事件、连续性、控制程序）和 **MEA**（4 项——监控、内部控制、合规、鉴证）。

共计 40 项目标。数量与名称相比 COBIT 2019 没有变化，但目标内部细节、流程活动以及按角色表述的组织结构都做了更新。

构建治理体系所用的七类{{< glossary_tooltip text="治理体系组件" term_id="governance-system-components" >}}是：

1. 流程；
2. 组织结构；
3. 信息；
4. 人员、技能与能力；
5. 原则、政策与程序；
6. 文化、伦理与行为；
7. 服务、基础设施与应用。

### 原则

第 3 章给出了两组 {{< glossary_tooltip text="COBIT 原则" term_id="cobit-principles" >}}。第一组是治理体系的六项原则：

1. 创造利益相关方价值（平衡收益、风险与资源）；
2. 整体方法（七类组件协同工作）；
3. 动态治理体系（*dynamic governance system*）：只要战略、技术或环境中的任一因素发生变化，就要重新审视它对体系的影响；书中明确指出，动态视角会带来 *"viable and future-proof EGIT system"*；
4. 治理与管理分离；
5. 通过设计因素按企业需求定制；
6. 端到端治理体系（*end-to-end governance system*）：应覆盖整个企业，而不仅是 IT 部门，即 *"all technology and information processing the enterprise puts in place to achieve its goals, regardless of where the processing is located in the enterprise"*。指向 Huygh 与 De Haes 论文的脚注就挂在这句话上。

第二组是框架本身的三项原则：基于概念模型（保证一致性并支持自动化）、开放与灵活（便于加入新的重点领域）、与主要标准对齐。

### 设计因素与目标级联

为了避免以相同优先级铺开全部 40 项目标，COBIT 使用{{< glossary_tooltip text="设计因素（design factors）" term_id="design-factors" >}}和{{< glossary_tooltip text="目标级联（goals cascade）" term_id="goals-cascade" >}}（利益相关方驱动因素 → 企业目标 → 对齐目标 → 治理与管理目标）。

COBIT 7 现在有 13 个设计因素——[ISACA 新闻稿](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform)特别点出了新增的两项：*Organizational Health Context* 与 *Information/Data Management Strategies*。其余 11 项是：企业战略、企业目标、I&T 风险画像（增加了 AI 场景）、I&T 相关问题、安全威胁态势、合规要求、I&T 角色、外包与采购模式、IT 实施方法（考虑 AI 与云）、技术采纳战略以及企业规模。

COBIT 2019 系列已有的{{< glossary_tooltip text="重点领域（focus areas）" term_id="focus-areas" >}}（中小企业、信息安全、I&T 风险、DevOps）仍然适用，因为 40 项核心目标结构保持不变。

### COBIT 7 的改进

第 3.4 节 *“COBIT 7 Improvements”* 列出了四个方向：

- **灵活性与开放性**——通过设计因素与开放架构支持新增重点领域。
- **时效性与相关性**——对齐最新标准、法规、AI 风险与云开发实践。
- **规范性应用（*prescriptive application*）**——该框架兼具描述性与规范性：针对企业定制后的模型实例，可直接作为搭建治理体系的处方。
- **I&T 绩效管理**——评估模型已融入概念模型，支持三个层级：董事会层评估、目标高层评估以及组件能力详细评估。

此外，[ISACA 公告](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform)还提到：*Design Guide* 的工作流从四步简化为三步，组织结构改为按角色而非按任务描述，设计因素评分也区分了当前状况与前瞻视角。

## 那条脚注：Huygh 与 De Haes（HICSS-51，2018）

脚注指向 *“Using the Viable System Model to Study IT Governance Dynamics: Evidence from a Single Case Study”*（安特卫普大学的 Tim Huygh 与 Steven De Haes；[PDF](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf)，[ScholarSpace 条目](https://hdl.handle.net/10125/50501)）。在 COBIT 7 的致谢部分，Steven De Haes 被列为该书的 *Expert Reviewers* 之一。

作者采用{{< glossary_tooltip text="管理控制论" term_id="management-cybernetics" >}}与斯塔福德·比尔的{{< glossary_tooltip text="可行系统模型（VSM）" term_id="viable-system-model" >}}，并引用康南特—阿什比的{{< glossary_tooltip text="良好调节器定理" term_id="good-regulator-theorem" >}}（[详情](https://en.wikipedia.org/wiki/Good_regulator)）：要控制一个复杂系统，必须拥有包含其全部关键方面的模型。分析依托四个 VSM 概念：

- **{{< glossary_tooltip text="viability（可行性）" term_id="viability" >}}**——在环境变化与复杂性下持续实现目标的能力；
- **{{< glossary_tooltip text="requisite variety" term_id="requisite-variety" >}}**（[必要多样性](https://en.wikipedia.org/wiki/Variety_(cybernetics))）——阿什比定律：控制要素的多样性必须不低于被控对象；
- **{{< glossary_tooltip text="recursion（递归）" term_id="recursion" >}}**——任何可行系统都包含更小的可行系统，同时自身也嵌入更大的可行系统；
- **{{< glossary_tooltip text="transduction（转导）" term_id="transduction" >}}**——在系统各部分间传递信息时，将其转换为接收方能理解的语言并保留所需多样性。

### Acerta 案例

作者在比利时 HR 服务商 **Acerta**（薪资、社保、育儿津贴与行政流程处理）上检验了 VSM。研究时该公司在 38 个办公点拥有超过 1300 名员工，2015 年营收略超 1.6 亿欧元，IT 预算为 4900 万欧元（约 70% 用于 *run the business*，30% 用于 *change the business*；约占公司总支出的 30%）。

作者访谈了四个角色：CIO（四次会谈）、IT 治理经理、薪资服务业务域董事总经理（IT 项目预算最大），以及内部服务域的企业架构师。

Acerta 的实践刚好对应到 VSM 的五个子系统、审计通道与沟通回路，并且同时体现在**两个递归层级**：公司级（`recursion 0`）与业务域级（`recursion -1`）。

| VSM 要素 | 公司级（`recursion 0`） | 业务域级（`recursion -1`） |
| --- | --- | --- |
| **{{< glossary_tooltip text="S1" term_id="vsm-system-1" >}}**（运行） | 各业务域的 Activity Steering Committee（ASC），负责管理本域 IT 资产 | Project Steering Committees（PSC）与 Maintenance Steering Committees（MSC） |
| **{{< glossary_tooltip text="S2" term_id="vsm-system-2" >}}**（协调） | Enterprise Architecture Forum（EAF）：协调跨域 IT 资产并支持变更管理 | 发布管理（release management）：协调从 *change* 到 *run* 的过渡 |
| **{{< glossary_tooltip text="S3" term_id="vsm-system-3" >}}**（控制与协同） | 强制性法律与公司要求（例如经由风险委员会落地的 IT 安全要求） | ASC：将业务域 IT 预算分配给投资、项目、功能维护与 *break & fix* |
| **{{< glossary_tooltip text="S3*" term_id="vsm-system-3-star" >}}**（绕过本地管理层的独立审计） | 外部 IT 审计与 IT 危机演练 | — |
| **{{< glossary_tooltip text="S4" term_id="vsm-system-4" >}}**（情报与环境扫描） | EAF 追踪新兴技术及其在 Acerta 的潜在应用 | 由业务域架构师主持的域委员会：讨论新应用机会 |
| **{{< glossary_tooltip text="S5" term_id="vsm-system-5" >}}**（身份与政策） | 董事会层监督：CIO 年度 IT 战略汇报、月度报告中的 IT 指标（*transduction*），以及为重大战略项目（*new wages engine*）专门设立的监督委员会 | 业务域董事总经理：将 Acerta 的总体战略与价值观转化为本域要求 |
| **{{< glossary_tooltip text="S3–S4 稳态器" term_id="s3-s4-homeostat" >}}**（现在与未来的平衡） | EAF 与执行委员会在董事会监督下进行战略规划与长期 IT 预算制定 | 由业务域董事总经理负责的组合管理与项目优先级排序 |

论文还单独描述了**{{< glossary_tooltip text="苦乐通道（algedonic channel）" term_id="algedonic-channel" >}}**——绕过常规过滤层、把警报直接送到顶层的快速通道。在 Acerta 它有两种运行方式：项目偏离正轨时，PSC 会上报执行委员会乃至董事会；运维出现 *very high* 级别事件时，事件管理系统会自动给全体执行委员会发邮件。

### 动态变化，而非僵化图示

论文的重点在于动态性——体系如何随环境复杂度调整自身多样性：

- 大型项目 *new wages engine* 启动时，董事会专门设立了监督委员会。CIO 对作者说，该项目结束后该委员会有 99% 的可能不再保留，但未来再出现同量级项目时还会重新组建。
- 会议频率随复杂度调整：进入重大战略变革期后，EAF 从每两周一次改为每周一次；项目管线更重时，域委员会开会也更频繁。
- 参会人员按议题动态调整：域委员会会针对具体技术议题邀请专业架构师参会。
- 商业论证（business case）的详略程度取决于投资规模与类型——合规类强制项目的论证材料会更简化。

作者得出结论：Acerta 的实践与 VSM 的结构和逻辑高度吻合，因此 VSM 可以作为一种 *blueprint*——以规范性（prescriptive）方式说明任何 IT 治理体系应包含哪些功能、它们如何关联以及会产生何种动态。COBIT 7 第 3.4 节也恰好用了同一个词：*prescriptive*。

作者也坦率指出了研究局限：这只是一个描述性单案例，且专门挑选了一家高度依赖 IT、近期在治理上大量投入的企业。论文撰写时引用的参考框架还是 COBIT 5（2012 年）。若要推广结论，仍需纵向研究（如 *action research*）、极端案例抽样，以及面向中小企业或跨组织场景的 *design science* 研究。

## 为什么这条脚注对我很重要

我对可行系统非常感兴趣。我常重读比尔的书，并在其中看到与当今公司变革相似的地方。可行系统模型也是这个博客诞生的原因之一：从它出发，我接触到了[拉塞尔·阿克夫（Russell Ackoff）](https://en.wikipedia.org/wiki/Russell_L._Ackoff)的著作，mess.systems 由此生长出来。

## 链接

- [ISACA — COBIT](https://www.isaca.org/resources/cobit)
- [ISACA — COBIT 7 发布新闻稿（2026 年 11 月 19 日）](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform)
- [ISACA — Digital Trust Ecosystem Framework (DTEF)](https://www.isaca.org/digital-trust)
- [Huygh, T., De Haes, S. — Using the Viable System Model to Study IT Governance Dynamics（HICSS-51, 2018, PDF）](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf)
- [Huygh, T., De Haes, S. — ScholarSpace 条目（hdl:10125/50501）](https://hdl.handle.net/10125/50501)
- [Viable system model（Wikipedia）](https://en.wikipedia.org/wiki/Viable_system_model)
- [Stafford Beer（Wikipedia）](https://en.wikipedia.org/wiki/Stafford_Beer)
- [Russell L. Ackoff（Wikipedia）](https://en.wikipedia.org/wiki/Russell_L._Ackoff)
- [Good regulator theorem — Conant & Ashby（Wikipedia）](https://en.wikipedia.org/wiki/Good_regulator)
- [Variety in cybernetics（Wikipedia）](https://en.wikipedia.org/wiki/Variety_(cybernetics))
- [mess.systems 术语表](/zh/glossary/)
