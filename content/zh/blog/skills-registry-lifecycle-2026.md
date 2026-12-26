---
title: "skills-registry：公司中智能体技能的生命周期"
date: 2026-12-25T03:00:00+03:00
weight: 29
description: "mess-systems/skills-registry 的工作方式：创建、评审、扫描、签名、发布、通过市场和 agentgateway 之后的 MCP Skills 分发、审计、所有者转移和撤销。公司如何采用 v0.1.0 版本、部署技能仓库并接入客户端。"
---

**导语：** 我希望另一家公司能够拿来 [skills-registry](https://github.com/mess-systems/skills-registry)，在自己那里部署，并通过它管理 [Agent Skills](https://agentskills.io/specification) 的整个生命周期：从提出技能到撤销技能。生命周期本身在仓库中已经能通过 `./demo.sh` 完整跑通，但还没有现成的交付物：没有可以固定的发布版本，CI 示例也停在发布市场之前。现在 [v0.1.0 版本](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0)已经发布，带有现成的 `mess-skills` 二进制文件；同时有了公司技能仓库的起始模板，以及能把发布一直推进到市场的 CI 示例。下面介绍它的结构、命令，以及公司需要自己接入的部分。

## 为什么需要单独的仓库

技能是一个包含 `SKILL.md` 的文件夹，通常还带有脚本。它由员工电脑上的助手执行，因此公司会遇到三个实际问题：谁批准了这个技能，谁能获得它，以及能多快把它撤下。

像 [skills.sh](https://skills.sh/) 这样的公开目录便于找到别人的技能。[Tessl](https://tessl.io/blog/skills-are-software-and-they-need-a-lifecycle-introducing-skills-on-tessl/) 单独讨论了把技能当作软件包的生命周期：构建、评估、分发。[OWASP Agentic Skills Top 10](https://owasp.org/www-project-agentic-skills-top-10/) 列出了恶意技能和供应链被攻破的风险。[skills-registry](https://github.com/mess-systems/skills-registry) 解决的是内部这一侧：技能存放在公司的 Git 中，像代码一样经过评审，以签名的不可变版本发布，并通过客户端市场或 MCP 到达使用者。

这个项目不取代 Claude Code 和 VS Code 的市场，而是从一个经过验证的来源填充它们。代码许可证是 Apache-2.0。当前版本是 [v0.1.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0)，用 TypeScript 和 [Bun](https://bun.sh) 实现。CLI 叫 `mess-skills` 而不是 `skills-registry`，以免与别人同名的软件包冲突。

## 生命周期

| 阶段 | 公司做什么 | 命令和文件 |
|---|---|---|
| 创建 | 技能位于 `skills/<namespace>/<skill>/SKILL.md`，通过 issue 表单提出 | [“Propose a skill”表单](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/.github/ISSUE_TEMPLATE/propose-skill.yml)，`skills-policy.yaml` |
| 评审 | Pull request，按 namespace 的 CODEOWNERS，独立批准 | `mess-skills report`，`approvedBy` |
| 扫描 | 检查规范、密钥和风险；外部扫描器目前只生成报告 | `mess-skills validate`，[gitleaks](https://github.com/gitleaks/gitleaks)，[NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector)，[Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) |
| 签名 | 对 release spec 签名 | `mess-skills keygen`，`sign --key`，`sign --keyless`，`verify --trust trust.json` |
| 发布 | 不可变版本、索引、目录 | `mess-skills build`，`tag-check`，`gen`，`catalog` |
| 分发 | 按组的市场和 MCP Skills | `gen`；[agentgateway](https://agentgateway.dev/) v1.8+ 之后的 `mess-skills serve` |
| 审计 | 决策日志和请求日志 | `registry/governance.jsonl`，`log-rebuild`，`audit.jsonl` |
| 所有者变更和撤销 | 所有者转移、pin、deprecate、revoke、yank | `ownerTransfer`，`pin`，`revoke`，`yank` |

### 1. 创建

技能以普通的 [Agent Skills](https://agentskills.io/specification) 形式存储：目录 `skills/<namespace>/<skill>/`，其中必须有 `SKILL.md`。在示例仓库中，技能有 `name`、`description`、许可证和 `metadata.version`，旁边还可以有 `scripts/` 和 `references/`。

所有者不是在 `SKILL.md` 中指定，而是在策略中指定。[`skills-policy.yaml`](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/skills-policy.yaml) 描述了组及其 `idpGroup`、namespace 的所有者、技能的受众、状态和 `approvedBy`。可以通过 issue 表单提出技能：简短名称、助手应该做什么、受众和风险标志（脚本、网络、密钥）。评审者把提案转成 pull request。

### 2. 评审和扫描

变更通过 pull request 进行。在示例 [CODEOWNERS](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/CODEOWNERS) 中，namespace 的所有者查看自己的技能，平台团队查看策略。

`mess-skills report` 生成 pull request 报告：哪些技能有变更、谁应该批准、`approvedBy` 中记录了什么，以及有哪些发现。可以通过 `--scan-report` 把外部扫描器的 JSON 附加到报告中。在示例 workflow 中，每个 pull request 都会调用 `report`。

对于没有 `approvedBy` 的 active 或 deprecated 技能，`build` 会拒绝发布。发布的作者不能是唯一的批准者：需要独立的批准。

`mess-skills validate` 检查 Agent Skills 规则，把技能与策略对照，查找密钥，并把技能归入风险类别：`instruction-only`、`shell-execution`、`network-access`、`credential-access`。

示例 CI 另外以报告模式运行 gitleaks 和两个外部扫描器：带 `--no-llm` 的 NVIDIA SkillSpector 2.14.0，以及不带 LLM 选项的 Cisco skill-scanner 2.3.3。JSON 和 SARIF 报告放入 `skill-scanner-reports` 构件，摘要进入 job summary。发现的问题不会让 job 失败。[Snyk Agent Scan](https://github.com/snyk/agent-scan) 没有接入这些 workflow。

### 3. 签名

被签名的是 `spec.json`，即发布规范的规范化 JSON。模式有：

- 自有 ECDSA P-256 密钥，签名 `spec.json.sig` 用 `cosign verify-blob` 验证；
- 自有 Ed25519 密钥；
- keyless [Sigstore](https://www.sigstore.dev/)：Fulcio 和 Rekor，在 GitHub Actions 中需要 `id-token: write`。


`trust.json` 列出受信任的公钥和 keyless 身份。`gen`、`catalog` 和 `serve` 只采用签名通过该策略的发布版本。

有一个值得事先了解的限制：keyless 签名已经实现，但在仓库的测试中，没有 OIDC 令牌时这个场景会被跳过。对于 Forgejo，示例使用自有密钥：公共 Fulcio 是否接受 Forgejo Actions 的 OIDC 令牌，文档中没有给出结论。

与这套方案不同，[NVIDIA](https://docs.nvidia.com/skills/signing-agent-skills) 通过 OpenSSF Model Signing（OMS）对整个技能目录签名，文件为 `skill.oms.sig`。skills-registry 签名的是发布规范，其中记录了归档和文件的 SHA-256，而不是把 OMS 签名放进技能文件夹。

### 4. 发布

`mess-skills build` 写入确定性的 `skill.tar.gz`、`release.json`、`spec.json`，并更新 `registry/index.json`。不能用不同的内容再次发布同一版本：命令会拒绝，并要求提升 `metadata.version`。

`index.json` 中有 `latest` 和 `latestBeta`。预发布版本进入 beta。要回退 `latest`，在策略中为该技能设置 `pin` 和 `reason`；下一次 build 会把 `latest` 指向该版本，并写入 `pin` 事件。

`mess-skills tag-check` 检查形如 `<namespace>/<skill>/v<semver>` 的标签。如果 ref 看起来像技能标签并且包含 `/`，`build` 会核对这样的标签。GitHub Actions、Forgejo Actions 和 GitLab CI 的 CI 示例正是在这样的标签（`*/*/v*`）上启动发布，用 `tag-check` 检查标签，GitHub Actions 示例还会用 `git verify-tag` 验证标签签名。

`mess-skills gen` 为每个可见性组生成一个市场：Claude Code 用的 `.claude-plugin/marketplace.json`，以及 VS Code 和 GitHub Copilot 用的 `.github/plugin/marketplace.json` 加 Agent Plugins 1.0 的 `plugin.json`。`mess-skills catalog` 生成静态目录，带有面向管理者和面向工程师的标签页、过滤器和决策日志。

### 5. 分发

本地渠道是生成的市场。每个市场的 README 中已经有安装命令：

- Claude Code：`/plugin marketplace add <仓库 URL>`，然后 `/plugin install <plugin>@<marketplace>`；
- 带 GitHub Copilot 的 VS Code：把仓库添加到 `chat.plugins.marketplaces`；
- GitHub Copilot CLI：`copilot plugin marketplace add <仓库 URL>`。

`gen` 还会在旁边生成管理用模板：Claude Code 的 `extraKnownMarketplaces` 和 `strictKnownMarketplaces`，以及 VS Code 的 `chat.plugins.marketplaces`。厂商的客户端不验证 skills-registry 的签名，因此只有 CI 机器人应该向市场仓库写入内容。

原型中没有单独的设备同步智能体：`docs/usage.md` 的限制部分明确写着 device sync 不在原型范围内。对于封闭网络，有另一种机制：`mess-skills export <namespace/skill>@<version> --out release.tar.gz` 和 `mess-skills import release.tar.gz`。Import 会核对归档的 digest 和规范的 digest，并拒绝接受版本号相同但内容不同的版本。签名则由后续的 `verify`、`gen` 和 `serve` 步骤检查。

网络渠道是 MCP Skills，即 [SEP-2640](https://modelcontextprotocol.io/seps/2640-skills-extension) 扩展。`mess-skills serve` 提供 `skills/list`、`skills/get` 和 `resources/read`，使用 URI `skill://<namespace>/<skill>/...`，并带有 digest 和发布版本的 `_meta`。没有 JWKS 服务器不会启动；它验证 JWT，在每个请求上核对组，验证签名，并在不重启的情况下重新读取撤销和 `yanked` 状态。

它前面放置 [agentgateway](https://agentgateway.dev/) v1.8.1。现成的套件在 [`examples/agentgateway/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/agentgateway)：`agentgateway.yaml` 和 `compose.yaml`，其中使用公开镜像 `ghcr.io/mess-systems/skills-registry:v0.1.0`。网关验证令牌，通过基于 `jwt.groups`、`mcp.resource.target` 和 `mcp.resource.name` 的 CEL `mcpAuthorization` 规则限制访问，并通过 `backendAuth.passthrough` 转发同一个 Bearer。网关不验证技能签名：这由 `mess-skills serve` 完成。`mess-skills serve` 对 `tools/list` 和 `prompts/list` 返回空列表，因此在与工具服务器共用的路由上，默认的 `failureMode: failClosed` 也能正常工作。

根据[扩展实现列表](https://github.com/modelcontextprotocol/ext-skills/blob/main/docs/implementations.md)，Claude Code（从 v2.1.331 起）、VS Code / GitHub Copilot 和 OpenCode 以 beta 状态支持 Skills over MCP。`docs/usage.md` 中也把 Claude Code 和 VS Code 的支持称为 beta。如何在 Claude Code、VS Code / GitHub Copilot 和 OpenCode 中填写 agentgateway 的 URL，见 [`docs/clients.md`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/docs/clients.md)。可以用 `mess-skills probe` 命令检查服务器。

在需求覆盖情况中，Cursor 和 Codex 的市场标记为尚未完成。

### 6. 审计

关于发布、签名、pin、撤销、yank、export 和 import 的决策写入 `registry/governance.jsonl`，并显示在目录中。`mess-skills log-rebuild --repo . --registry registry --write` 从 git 历史重建这个日志。

对 MCP 服务器的请求写入 `audit.jsonl`：谁来访问、有哪些组、哪个方法、哪个 URI、digest，以及 allow 或 deny 的决定。在 `demo.sh` 运行之后，可以看到被允许的读取，以及因受众、撤销和缺少令牌而被拒绝的请求。

经过网关的请求追踪在 `agentgateway.yaml` 中通过 `frontendPolicies.tracing` 块配置到 OTel Collector，之后可以发送到 Langfuse。skills-registry 本身不发送 OTLP。

### 7. 所有者转移、撤销和 yank

技能的所有者由上一个发布版本确定。只有通过策略中显式的 `ownerTransfer` 块才能更改它：`from`、`to`、`reason`，以及至少两个不同的 `approvedBy`。

状态有：`active`、`deprecated`（仍然分发，但已标记）、`archived`、`revoked`、`yanked`。

- `mess-skills revoke <namespace/skill> --reason "..."` 通过策略撤下整个技能。
- `mess-skills revoke <namespace/skill> --version <v> --reason "..."` 撤下一个版本。
- `mess-skills yank <namespace/skill>@<version> --reason "..."` 把版本标记为 yanked：它不再分发，但保留用于审计。

已撤销或 yanked 的版本不会回到 live 状态。MCP 服务器无需重启就能感知 `index.json` 的变化。市场在下一次 `gen` 时更新，也就是下一次 CI 运行时，而不是在同一秒。

## 如何在自己那里部署

交付物由 [v0.1.0 版本](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0)固定。其中有二进制文件 `mess-skills-linux-x64` 和 `mess-skills-linux-arm64`，以及文件 `SHA256SUMS.txt`。安装脚本会下载二进制文件并核对校验和。

1. 在本地、不联网的情况下查看整个流程：

```sh
git clone https://github.com/mess-systems/skills-registry.git
cd skills-registry
git checkout v0.1.0
bun install
./demo.sh
bun test
```

在 `v0.1.0` 上，`./demo.sh` 完整通过，`bun test` 的结果是 132 pass、2 skip、0 fail。跳过的是 `cosign verify-blob` 检查和 keyless Sigstore：它们需要 `cosign` 和 OIDC 令牌。

2. 取公司技能仓库的起始模板 [`examples/company-starter/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/company-starter)：示例技能 `example/hello`、`skills-policy.yaml`、`trust.json` 和 workflow。带有多个 namespace、CODEOWNERS 和提案表单的更完整示例在 [`examples/skills-repo/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/skills-repo)。

```sh
cp -a examples/company-starter/. /path/to/company-skills/
cd /path/to/company-skills
curl -fsSL -o /tmp/install-mess-skills.sh https://raw.githubusercontent.com/mess-systems/skills-registry/v0.1.0/scripts/install-mess-skills.sh
bash /tmp/install-mess-skills.sh "$HOME/.local/bin"
export PATH="$HOME/.local/bin:$PATH"
mess-skills validate
mess-skills keygen --out keys
mess-skills build --repository https://github.com/example-org/company-skills --commit "$(git rev-parse HEAD 2>/dev/null || echo local)"
mess-skills sign --key keys/signing-key.pem
mess-skills verify --trust trust.json
mess-skills gen --trust trust.json --git-base https://github.com/example-org
mess-skills catalog --trust trust.json
mess-skills report --repo . --registry registry
```

我用发布版本中的二进制文件跑了这一串命令：技能 `example/hello@1.0.0` 通过了检查，发布版本完成签名和验证，并生成了市场和目录。

3. 把 workflow 放进技能仓库：

- GitHub Actions，起始模板：[`examples/company-starter/.github/workflows/skills-ci.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/company-starter/.github/workflows/skills-ci.yml)；
- GitHub Actions，完整示例：[`examples/skills-repo/.github/workflows/skills-release.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.github/workflows/skills-release.yml)，keyless 签名；
- Forgejo Actions：[`examples/skills-repo/.forgejo/workflows/skills-release.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.forgejo/workflows/skills-release.yml)，用 secret 中的自有密钥签名；
- GitLab CI：[`examples/skills-repo/.gitlab-ci.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.gitlab-ci.yml)，用自有密钥签名，目录通过 GitLab Pages 发布。

所有示例都从发布版本安装 `mess-skills` v0.1.0 并核对 `SHA256SUMS.txt`。在 pull request 上，它们运行 `validate`、`report` 和报告模式的扫描器。在标签 `<namespace>/<skill>/v<semver>` 上，它们执行 `tag-check`、`build`、`sign`、`verify`、`gen` 和 `catalog`，然后 [`scripts/publish-generated.sh`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/scripts/publish-generated.sh) 提交 `registry/`，并把每个市场推送到各自的仓库。GitHub Actions 示例把目录发布到 GitHub Pages，GitLab CI 把它放入 GitLab Pages 构件，Forgejo Actions 把它推送到 `CATALOG_GIT_URL` 指定的仓库。为此，公司需要创建市场仓库、设置 `MARKETPLACE_TOKEN` 密钥，并启用 Pages 或设置 `CATALOG_GIT_URL`。

4. 接入自己的 identity provider。MCP 需要 issuer、audience、JWKS 和组的 claim。网关示例面向 Keycloak，但 compose 本身不会启动 Keycloak。

5. 从 [`examples/agentgateway/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/agentgateway) 启动网关之后的 MCP 服务器：把 `registry/` 和 `trust.json` 放进 `examples/agentgateway/data/`，替换 `agentgateway.yaml` 中的占位符，设置 OIDC 变量，然后运行 `docker compose up`。`compose.yaml` 中指定了公开镜像 `ghcr.io/mess-systems/skills-registry:v0.1.0`，所以不需要本地构建（如有需要，也可以用仓库根目录中的 [`Dockerfile`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/Dockerfile) 重新构建镜像）：

```sh
docker pull ghcr.io/mess-systems/skills-registry:v0.1.0
cd examples/agentgateway
docker compose up
```

6. 检查访问并接入客户端：

```sh
mess-skills probe --url http://localhost:3000/skills/mcp --token "$TOKEN"
```

Claude Code、VS Code / GitHub Copilot 和 OpenCode 针对 `/skills/mcp` 和共用 `/mcp` 的设置，以及连接市场的命令，都汇总在 [`docs/clients.md`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/docs/clients.md) 中。

之后，公司把客户端设置分发给使用者，并决定是否根据扫描器的发现阻止 pull request。目前扫描器不会这样做。

## 另一家公司能得到什么

公司得到固定的 v0.1.0 版本和技能的整个生命周期：提案、带 pull request 报告的评审、检查和扫描、不可变发布、用自有密钥或 keyless Sigstore 签名、Claude Code 和 VS Code / GitHub Copilot 的市场、目录、agentgateway 之后的 MCP 服务器、审计、所有者转移、撤销和 yank。起始模板 [`examples/company-starter/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/company-starter) 以及 GitHub、Forgejo 和 GitLab 的 CI 示例，无需额外编写 workflow 就能把发布推进到市场。

公司这一侧仍需准备自己的市场仓库、给 CI 机器人的密钥、identity provider，以及如何处理扫描器发现的决定。
