---
title: "Mess Harness 作为 Enterprise Homelab 的运维者：试点计划"
date: 2026-12-26T13:57:00+03:00
weight: 35
description: "试点计划：让 Mess Harness 借助技能成为 Enterprise Homelab 的运维者。Forgejo 中的私有技能仓库，使用 Ed25519 签名，密钥存放在 OpenBao；mess-skills serve 位于 agentgateway 之后；插件来自内部 npm 仓库 NORA；linked-workspace 中的 homelab 模型；以 Read Only 模式运行的值班 Automation task；以及 Langfuse 中的追踪记录，作为日后评估模型的数据集。"
---

在完成 [Mess Harness、签名技能与 WeKnora 的端到端整合](https://mess.systems/zh/blog/mess-harness-skills-weknora-stack-2026/)之后，我决定让 [Mess Harness](https://github.com/mess-systems/mess-harness) 尝试更严肃的事情：把它变成我的 Enterprise Homelab 的运维者。想法很简单。homelab 中的例行检查和变更用技能来描述，技能作为可执行的 runbook 存放在 git 中，智能体按步骤执行它们，而人保留对智能体被允许做什么的控制。智能体所做的一切都会写入 [Langfuse](https://github.com/langfuse/langfuse)，这些追踪记录之后可以变成数据集，用来在真实的 homelab 任务上评估模型。

目标有两个：在不失去控制的前提下自动化 homelab 的例行工作，之后再把经验分享给 homelab 社区。下面是试点计划、已经完成的第一步、已经遇到的问题，以及尚未决定的事项。这是一份计划，不是结果报告。

![试点架构：Forgejo 中的私有 homelab-skills 仓库、带检查和签名的 CI、发布版本、mess-skills serve、agentgateway、Mess Harness、OpenCode 和 Codex 客户端、来自 NORA 的插件、linked-workspace 和 Langfuse](/images/blog/mess-harness-homelab-operator-plan-2026/01-pilot-architecture-light.png "来自 Forgejo 中私有 homelab-skills 仓库的技能经过 CI，用 OpenBao 中的密钥签名，再通过 mess-skills serve 和 agentgateway 提供给客户端。mess-skills-dsh 插件从 NORA 安装，linked-workspace 通过 stdio 连接到 Mess Harness，追踪记录通过 OTLP 发送到 Langfuse。")

## 试点由哪些部分组成

试点中三个部分各有一个角色：

- **技能**是 git 中可执行的 runbook。技能描述要检查什么或如何进行变更，并走和代码一样的流程：PR、检查、评审、签名发布。
- **Automation tasks** 是值班员。按计划运行的任务启动检查技能并汇总结果。
- **Langfuse** 是试点的记忆。每次会话的追踪记录保存智能体做了什么，之后成为评估模型的数据集。

[Mess Harness](https://github.com/mess-systems/mess-harness) 是 [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)（DSH）的分支。在上一篇笔记中，它已经有了 Linux 客户端、签名技能目录插件以及到 Langfuse 的追踪，所以试点几乎不需要从零开始。

## 两个层级的技能

homelab 的技能将存放在两个地方。

第一层是 self-hosted [Forgejo](https://forgejo.org/) 中的私有仓库 `homelab-skills`。技能格式和生命周期取自 [skills-registry](https://github.com/mess-systems/skills-registry)，我在笔记[《skills-registry：公司中智能体技能的生命周期》](https://mess.systems/zh/blog/skills-registry-lifecycle-2026/)中写过它：

```text
PR
 → mess-skills validate
 → gitleaks + 扫描器（NVIDIA SkillSpector、Cisco skill-scanner），报告模式
 → 按 CODEOWNERS 评审
 → 标签 <ns>/<skill>/v<semver>
 → build
 → sign（Ed25519，密钥在 OpenBao 中；keyless Sigstore 以后再说）
 → 按 trust.json 进行 verify
```

Ed25519 签名使用存放在 [OpenBao](https://github.com/openbao/openbao) 中的密钥。通过 [Sigstore](https://github.com/sigstore/sigstore) 进行的 keyless 签名留到以后。[gitleaks](https://github.com/gitleaks/gitleaks)、[NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) 和 [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) 在开始阶段以报告模式运行：它们记录发现的问题，但不阻止发布。

提供技能的是自己的 `mess-skills serve`：一个只读的 MCP 服务器，遵循 Skills 扩展（[SEP-2640](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2640)），提供 `skills/list`、`skills/get` 以及针对 `skill://` URI 的 `resources/read` 方法。它位于 [agentgateway](https://github.com/agentgateway/agentgateway) 之后，后者校验 JWT 并应用 `mcpAuthorization`。客户端 Mess Harness、[OpenCode](https://github.com/anomalyco/opencode) 和 [Codex](https://github.com/openai/codex) 通过 MCP 读取目录。

对于网关，文章[《MCP tasks and skills through agentgateway: routing and authorization》](https://agentgateway.dev/blog/2026-12-04-agentgateway-mcp-tasks-skills/)中的细节在这里很重要：

- agentgateway 从 `v1.8.0` 开始支持 MCP Skills；
- `skills/list` 把所有目标服务器上的技能汇总成一个列表；
- 如果目标服务器不止一个，URI 会被改写成 `skill://<target>/<path>` 的形式，以便下一个请求发到正确的服务器；
- 针对技能的 `mcpAuthorization` 规则必须通过 `mcp.resource.target` 字段考虑目标服务器：在检查中，`mcp.resource.name` 包含的是服务器自身的 URI，而不是客户端看到的 `skill://<target>/...`；
- 如果只有技能的服务器和带工具的服务器并排放置，没有工具的服务器可能对 `tools/list` 返回“method not found”错误，而在默认的 `failureMode: failClosed` 下，整个列表都会失败。这时需要 `failureMode: failOpen`。这个模式有代价：它也会隐藏真正不可用的服务器。

第二层是公开的 [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry)。只有去除了内部信息的技能会放到那里：地址和主机名被替换成 `${HOMELAB_*}` 这样的变量，具体的值留在 homelab 中。

## 通过 NORA 安装插件

homelab 中的智能体插件通过内部 npm 仓库 [NORA](https://github.com/getnora-io/nora) 安装。NORA 让已发布的版本保持不可变，并且能够管理所提供的包：allowlist、blocklist、新版本隔离、内部命名空间。对于智能体插件来说这很方便：客户端安装的是经过内部仓库的内容，而不是外部的任意包。

这一点已经完成：`@mess-systems/mess-skills-dsh@0.1.0-homelab.2` 发布在 NORA 中，Mess Harness 从那里安装插件。过程中有一个教训：DSH 按包名注册插件，所以用之前的标识符发布的第一个构建不适用，于是包改名为 `@mess-systems/mess-skills-dsh`。不可变性也有另一面：已发布的版本不能被覆盖（仓库返回 409），所以版本号出错会在仓库里永远留下一个多余的包。由此得出规则：版本号由 CI 设置，而不是由人手动填写。NORA 的 API 签发的普通令牌只按角色限制（read、write 或 admin），不绑定到具体的包。通过 OIDC 可以按命名空间限制（`namespace_scope`），但 homelab 中目前还没有使用 OIDC。

如果插件将来进入 upstream，这个名称需要与 skills-registry 中公开的 `integrations/dsh/package.json` 协调一致。

## linked-workspace 作为 homelab 模型

第三部分是 [linked-workspace](https://github.com/mess-systems/linked-workspace) 中 homelab 自身的模型。`mess-arch ingest` 命令配合 `compose` 和 `k8s` 适配器，从 Compose 文件和 [k3s](https://github.com/k3s-io/k3s) 清单中收集状态，生成存放在 git 中的 `.archjson` 模型：

```bash
mess-arch ingest --adapter compose --input compose.yaml --out proposal.json
mess-arch ingest --adapter k8s --input manifests.yaml --out proposal.json
mess-arch mcp --workspace <目录>
```

`mess-arch mcp` 通过 stdio 启动 linked-workspace 的 MCP 服务器，Mess Harness 把它当作本地 MCP 服务器连接。智能体不会自己改写模型：ingest 和智能体的操作会生成提案，由人来接受，而 `impact_analysis` 工具会显示变更会影响到什么。

在此之上，计划做一个技能，把整个场景串起来：收集状态、制定变更计划、审批、实施、更新模型。

## 值班：Read Only 模式的 Automation task

值班是这样安排的。`dsh --profile web` 作为 systemd 用户 unit 在后台运行。每天 08:00，一个 Automation task 在 Read Only 模式的会话中运行 `homelab-health-digest` 技能。该技能检查：

- 证书有效期；
- 磁盘剩余空间；
- 文件系统错误；
- k3s 状态；
- OpenBao 状态；
- 网关和 Langfuse 的健康状况；
- 备份的新鲜度。

输出是一份汇总，其中每项检查标记为 OK、WARN 或 FAIL，以及一份行动清单。

选择 Read Only 是有意为之。Automation task 不会获得单独的权限：它继承所在会话的权限预设，而 DSH 有三个预设：`read-only`、`workspace-write` 和 `danger-full-access`。在 Read Only 模式下，写入尝试会被直接拒绝，所以早晨的检查无法改变任何东西。在 Linux 上，DSH 的沙箱使用 bubblewrap，如果没有 bubblewrap，则使用 Landlock。

有一个对值班很重要的限制：计划任务只有在 Host 运行时才会执行。因此需要在 systemd 下后台运行 `dsh --profile web`：为此不必一直开着桌面客户端的窗口，但 Host 进程本身必须在运行。

## 第二个技能：agentgateway-add-model

第一个技能只读取。第二个技能 `agentgateway-add-model` 会向网关配置中添加模型，因此会写入。对它的规则不同：变更只进入单独的分支，并且在人确认之后才应用。

## Langfuse：从追踪记录到数据集

Mess Harness 通过 OTLP 写入 Langfuse 的追踪记录已经可用，形式是 `Mess Harness → Turn → Chat completion` 的树，如[上一篇笔记](https://mess.systems/zh/blog/mess-harness-skills-weknora-stack-2026/)所述。下一步是给追踪记录加上标签：workspace、技能和任务类型。之后可以按这些标签整理数据集，在真实的 homelab 任务上评估模型，而不是在合成示例上。

## 第一次贡献：NORA 中的 Referrers API

在研究把签名的技能发布版本存放在哪里时，我发现了一个不只影响我的缺口。homelab 中运行的是 NORA 1.4.4，那里的 Docker/OCI 是关闭的，因为镜像放在 Harbor 中，所以实际上我还没有测试过 NORA 的 OCI。但它的[文档](https://getnora.dev/registries/docker/)和 [`COMPAT.md`](https://github.com/getnora-io/nora/blob/main/COMPAT.md) 明确写着 OCI 1.1 Referrers API 尚未实现。通过 Referrers API，[cosign](https://github.com/sigstore/cosign) 和 [notation](https://github.com/notaryproject/notation) 把签名、SBOM 和证明（attestation）附加到制品上，而 [ORAS](https://github.com/oras-project/oras) 和其他客户端可以找到它们。当仓库不支持这个 API 时，规范为客户端提供了一条备用路径：客户端自己维护一个 `sha256-<digest>` 标签，其中列出附件。在 NORA 1.4.15 上的本地检查表明这条路径可行：ORAS 在默认模式下能找到附件，cosign 能签名制品并验证签名。不起作用的是别的方面。需要 Referrers API 本身的客户端会收到错误，而直接写入、带有 `subject` 且没有更新标签的清单，其他客户端看不到。

当前 NORA `main` 代码中已经有的：清单按原样存储，所以 `subject` 字段会保留，垃圾回收也不会删除通过 `subject` 引用已存储清单的制品（[#1079](https://github.com/getnora-io/nora/pull/1079)）。缺少的是：路由 `GET /v2/<name>/referrers/<digest>`，以及上传清单的响应中的 `OCI-Subject` 头。跟踪器中没有关于 Referrers API 的单独 issue 或 PR，而在[路线图](https://github.com/getnora-io/nora/blob/main/ROADMAP.md)中，旁边列着从 upstream 下载时验证 cosign 签名。

计划如下：

1. 在本地复现这个缺口：在不同的客户端模式下，对 NORA 运行 `oras attach`、`cosign sign` 和 `oras discover`。这一步已经完成，结果如上所述。
2. 开一个 design issue：已提交，[#1424](https://github.com/getnora-io/nora/issues/1424)。[CONTRIBUTING](https://github.com/getnora-io/nora/blob/main/CONTRIBUTING.md) 要求在 PR 之前先讨论大型功能。一个单独需要讨论的问题：启用 API 时，如何纳入客户端已经通过备用标签写入的附件。
3. 第一个 PR：hosted 仓库的 Referrers API、`artifactType` 过滤、`OCI-Subject` 头，以及针对 cosign 和 ORAS 的测试。
4. 第二个 PR：pull-through 仓库的 referrers，前提是弄清楚如何区分完整的响应和不完整的缓存，同时不破坏 upstream 不可用时的现有行为。备用标签仍然由客户端负责。
5. 之后单独进行：skills-registry 中的 `oci://` 来源，让 `mess-skills serve` 能从任何 OCI 仓库读取签名技能：NORA、Harbor 或 GHCR。

## 工作顺序

| 步骤 | 做什么 | 状态 |
|---|---|---|
| 1 | 私有 `homelab-skills` 仓库和 agentgateway 之后的 `mess-skills serve`，通过 [Ansible](https://github.com/ansible/ansible) 部署 | 已交给 coding 智能体 |
| 2 | 第一个技能 `homelab-health-digest` 和值班 Automation task | 已交给 coding 智能体 |
| 3 | linked-workspace 作为 homelab 模型 | 计划中 |
| 4 | 技能 `agentgateway-add-model` | 计划中 |
| 5 | Langfuse 中的 workspace、技能和任务类型标签 | 计划中 |
| 6 | 第一个去除内部信息的技能进入公开目录 | 计划中 |
| 7 | NORA 中的 Referrers API：先 design issue，再 PR | 已提交 design issue（[#1424](https://github.com/getnora-io/nora/issues/1424)） |

第 1 步和第 2 步已交给 coding 智能体自主完成，并附带规则：只从 git 部署，密钥只存放在 OpenBao 中，不用 destroy 命令删除任何东西，最后开一个 PR。

## 已经遇到的问题

在 Mess Harness 接入 homelab 的过程中，发现了几处不兼容：

- 严格的 OpenAI 兼容提供商，例如 Mistral 5，会拒绝消息历史中的 `store` 和 `reasoning_content` 字段，而数组形式的 `content` 需要规范化为字符串。这三种情况的分析见[上一篇笔记](https://mess.systems/zh/blog/mess-harness-skills-weknora-stack-2026/)；
- reasoning 模型会把较小的 `max_tokens` 花在隐藏的推理上，并返回空回答。把上限设为 `16384` 有帮助；
- 对于使用自有 PKI 证书的内部 HTTPS 服务，Linux 客户端需要系统的 CA 证书包；
- OpenCode 连接远程 MCP 服务器时，如果服务器不使用 OAuth，需要设置 `oauth: false`。

## 尚未决定的事项

- 把签名的技能发布版本作为 OCI 制品存放在哪里：NORA 还是 [Harbor](https://github.com/goharbor/harbor)。根据 [NORA 文档](https://getnora.dev/registries/docker/)（截至 2026 年 12 月），它支持 OCI Distribution，但没有实现 OCI 1.1 Referrers API，而 cosign 和 notation 正是通过这个 API 把签名和 SBOM 附加到制品上；不过签名仍然可以通过客户端侧的备用标签找到。`mess-skills serve` 目前也不能从 OCI 仓库读取发布版本。
- 何时从 OpenBao 中的 Ed25519 密钥转向 keyless 签名。
- 何时把扫描器从报告模式切换到阻止模式。
- 如何检查内部地址的泄露。`mess-skills` 内置的扫描器能发现密钥和凭据，但发现不了内部 IP 地址，而公开目录中去除内部信息的技能需要这样的检查。

前两步已经在 coding 智能体那里进行中。当私有仓库、网关之后的 `mess-skills serve` 和早晨的 `homelab-health-digest` 运行起来之后，会有一篇单独的记录。

## 来源和项目

- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness)
- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)
- [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry)
- [mess-systems/linked-workspace](https://github.com/mess-systems/linked-workspace)
- [agentgateway/agentgateway](https://github.com/agentgateway/agentgateway), [MCP tasks and skills through agentgateway: routing and authorization](https://agentgateway.dev/blog/2026-12-04-agentgateway-mcp-tasks-skills/)
- [SEP-2640: Skills Extension](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2640), [modelcontextprotocol/ext-skills](https://github.com/modelcontextprotocol/ext-skills)
- [langfuse/langfuse](https://github.com/langfuse/langfuse)
- [openbao/openbao](https://github.com/openbao/openbao)
- [Forgejo](https://forgejo.org/)
- [sigstore/sigstore](https://github.com/sigstore/sigstore)
- [gitleaks/gitleaks](https://github.com/gitleaks/gitleaks)
- [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector)
- [cisco-ai-defense/skill-scanner](https://github.com/cisco-ai-defense/skill-scanner)
- [getnora-io/nora](https://github.com/getnora-io/nora)
- [goharbor/harbor](https://github.com/goharbor/harbor)
- [anomalyco/opencode](https://github.com/anomalyco/opencode)
- [openai/codex](https://github.com/openai/codex)
- [k3s-io/k3s](https://github.com/k3s-io/k3s)
- [ansible/ansible](https://github.com/ansible/ansible)
- [Mess Harness 在 Linux 上、签名技能与 WeKnora：一天内完成的端到端整合](https://mess.systems/zh/blog/mess-harness-skills-weknora-stack-2026/)
- [skills-registry：公司中智能体技能的生命周期](https://mess.systems/zh/blog/skills-registry-lifecycle-2026/)
