---
title: "skills-registry: the lifecycle of agent skills in a company"
date: 2026-12-25T03:00:00+03:00
weight: 29
description: "How mess-systems/skills-registry works: creation, review, scanning, signing, release, delivery through marketplaces and MCP Skills behind agentgateway, audit, owner transfer and revocation. How a company takes release v0.1.0, deploys the skills registry and connects clients."
---

**Lead:** I wanted another company to be able to take [skills-registry](https://github.com/mess-systems/skills-registry), deploy it on its own and run the whole lifecycle of [Agent Skills](https://agentskills.io/specification) through it: from proposing a skill to revoking it. The lifecycle itself already ran end to end in the repository in `./demo.sh`, but there was no ready distribution: there was no release to pin, and the CI examples stopped before publishing the marketplaces. Now [release v0.1.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0) is out with ready-made `mess-skills` binaries, and there is a starter for a company skills repository and CI examples that carry a release all the way to the marketplaces. Below are how it works, the commands, and what the company connects itself.

## Why a separate registry

A skill is a folder with `SKILL.md` and, often, a script. It is executed by an assistant on an employee's computer, so a company faces three practical questions: who approved this skill, who can get it, and how quickly it can be removed.

Public catalogs such as [skills.sh](https://skills.sh/) are convenient for finding someone else's skill. [Tessl](https://tessl.io/blog/skills-are-software-and-they-need-a-lifecycle-introducing-skills-on-tessl/) separately talks about the lifecycle of skills as packages: build, evaluation, distribution. [OWASP Agentic Skills Top 10](https://owasp.org/www-project-agentic-skills-top-10/) lists the risks of malicious skills and supply chain compromise. [skills-registry](https://github.com/mess-systems/skills-registry) covers the internal side: skills live in the company's Git, go through review like code, are released as a signed immutable version and reach people through client marketplaces or through MCP.

The project does not replace the Claude Code and VS Code marketplaces. It fills them from one verified source. The code license is Apache-2.0. The current release is [v0.1.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0), implemented in TypeScript and [Bun](https://bun.sh). The CLI is called `mess-skills`, not `skills-registry`, to avoid clashing with other people's packages of that name.

## Lifecycle

| Stage | What the company does | Commands and files |
|---|---|---|
| Creation | A skill in `skills/<namespace>/<skill>/SKILL.md`, a proposal through an issue form | [“Propose a skill” form](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/.github/ISSUE_TEMPLATE/propose-skill.yml), `skills-policy.yaml` |
| Review | Pull request, CODEOWNERS by namespace, independent approval | `mess-skills report`, `approvedBy` |
| Scanning | Specification, secret and risk checks; external scanners are report-only for now | `mess-skills validate`, [gitleaks](https://github.com/gitleaks/gitleaks), [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector), [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) |
| Signing | Signing the release spec | `mess-skills keygen`, `sign --key`, `sign --keyless`, `verify --trust trust.json` |
| Release | Immutable version, index, catalog | `mess-skills build`, `tag-check`, `gen`, `catalog` |
| Delivery | Marketplaces by group and MCP Skills | `gen`; `mess-skills serve` behind [agentgateway](https://agentgateway.dev/) v1.8+ |
| Audit | Decision log and request log | `registry/governance.jsonl`, `log-rebuild`, `audit.jsonl` |
| Owner change and revocation | Owner transfer, pin, deprecate, revoke, yank | `ownerTransfer`, `pin`, `revoke`, `yank` |

### 1. Creation

A skill is stored as an ordinary [Agent Skill](https://agentskills.io/specification): a directory `skills/<namespace>/<skill>/` with a required `SKILL.md`. In the example repository a skill has `name`, `description`, a license and `metadata.version`, and `scripts/` and `references/` may sit next to it.

The owner is set not inside `SKILL.md` but in the policy. [`skills-policy.yaml`](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/skills-policy.yaml) describes groups and their `idpGroup`, namespace owners, skill audiences, status and `approvedBy`. A skill can be proposed with an issue form: a short name, what the assistant should do, the audience and risk indicators (scripts, network, secrets). A reviewer turns the proposal into a pull request.

### 2. Review and scanning

Changes go through a pull request. In the example [CODEOWNERS](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/CODEOWNERS), namespace owners review their own skills, and the platform team reviews the policy.

`mess-skills report` builds a pull request report: which skills change, who must approve, what is recorded in `approvedBy` and what findings there are. External scanner JSON can be attached to the report with `--scan-report`. In the example workflows, `report` is called on every pull request.

`build` rejects a release of an active or deprecated skill without `approvedBy`. The release author cannot be the only approver: an independent approval is required.

`mess-skills validate` checks the Agent Skills rules, checks the skill against the policy, looks for secrets and assigns the skill to a risk class: `instruction-only`, `shell-execution`, `network-access`, `credential-access`.

The example CI additionally runs gitleaks and two external scanners in report mode: NVIDIA SkillSpector 2.14.0 with `--no-llm` and Cisco skill-scanner 2.3.3 without LLM options. The JSON and SARIF reports go into the `skill-scanner-reports` artifact, and a summary goes into the job summary. Findings do not fail the job. [Snyk Agent Scan](https://github.com/snyk/agent-scan) is not connected to these workflows.

### 3. Signing

What is signed is `spec.json`, the canonical JSON of the release specification. Modes:

- own ECDSA P-256 key, the `spec.json.sig` signature is verified with `cosign verify-blob`;
- own Ed25519 key;
- keyless [Sigstore](https://www.sigstore.dev/): Fulcio and Rekor, in GitHub Actions with `id-token: write`.


`trust.json` lists trusted public keys and keyless identities. `gen`, `catalog` and `serve` take only releases whose signature passes this policy.

A limitation worth knowing in advance: keyless signing is implemented, but in the repository tests this scenario is skipped without an OIDC token. For Forgejo the example uses its own key: whether public Fulcio accepts OIDC tokens from Forgejo Actions is left open in the documentation.

Separately from this scheme, [NVIDIA](https://docs.nvidia.com/skills/signing-agent-skills) signs the whole skill directory through OpenSSF Model Signing (OMS), with a `skill.oms.sig` file. skills-registry signs the release specification, which records the SHA-256 of the archive and of the files, rather than putting an OMS signature inside the skill folder.

### 4. Release

`mess-skills build` writes a deterministic `skill.tar.gz`, `release.json`, `spec.json` and updates `registry/index.json`. The same version cannot be released again with different content: the command refuses and asks to bump `metadata.version`.

`index.json` has `latest` and `latestBeta`. Pre-releases go to beta. To roll `latest` back, `pin` and `reason` are set for the skill in the policy; the next build points `latest` at that version and writes a `pin` event.

`mess-skills tag-check` checks a tag of the form `<namespace>/<skill>/v<semver>`. `build` checks such a tag if the ref looks like a skill tag and contains `/`. The CI examples for GitHub Actions, Forgejo Actions and GitLab CI start a release exactly on such tags (`*/*/v*`), check the tag with `tag-check`, and the GitHub Actions example additionally verifies the tag signature with `git verify-tag`.

`mess-skills gen` builds one marketplace per visibility group: `.claude-plugin/marketplace.json` for Claude Code, and `.github/plugin/marketplace.json` plus an Agent Plugins 1.0 `plugin.json` for VS Code and GitHub Copilot. `mess-skills catalog` builds a static catalog with tabs for managers and for engineers, filters and the decision log.

### 5. Delivery

The local channel is the generated marketplaces. The README of each marketplace already has the installation commands:

- Claude Code: `/plugin marketplace add <repository URL>`, then `/plugin install <plugin>@<marketplace>`;
- VS Code with GitHub Copilot: the repository is added to `chat.plugins.marketplaces`;
- GitHub Copilot CLI: `copilot plugin marketplace add <repository URL>`.

Next to them, `gen` puts administrative templates: `extraKnownMarketplaces` and `strictKnownMarketplaces` for Claude Code and `chat.plugins.marketplaces` for VS Code. Vendor clients do not verify the skills-registry signature, so only the CI bot should write to the marketplace repository.

The prototype has no separate sync agent on the device: the limitations in `docs/usage.md` say directly that device sync is not part of the prototype. For a closed network there is another mechanism: `mess-skills export <namespace/skill>@<version> --out release.tar.gz` and `mess-skills import release.tar.gz`. Import checks the archive digest and the specification digest and refuses to accept a different version with the same number. The signature is then checked by the following steps `verify`, `gen` and `serve`.

The network channel is MCP Skills, the [SEP-2640](https://modelcontextprotocol.io/seps/2640-skills-extension) extension. `mess-skills serve` serves `skills/list`, `skills/get` and `resources/read` with the URI `skill://<namespace>/<skill>/...`, the digest and the release `_meta`. The server does not start without a JWKS, verifies the JWT, checks groups on every request, verifies the signature and rereads revocation and `yanked` without a restart.

[agentgateway](https://agentgateway.dev/) v1.8.1 is placed in front of it. A ready-made kit is in [`examples/agentgateway/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/agentgateway): `agentgateway.yaml` and `compose.yaml` with the public image `ghcr.io/mess-systems/skills-registry:v0.1.0`. The gateway verifies the token, restricts access with CEL `mcpAuthorization` rules on `jwt.groups`, `mcp.resource.target` and `mcp.resource.name`, and passes the same Bearer through with `backendAuth.passthrough`. The gateway does not verify the skill signature: `mess-skills serve` does that. `mess-skills serve` answers `tools/list` and `prompts/list` with empty lists, so on a shared route with tool servers the default `failureMode: failClosed` works as well.

According to the [list of extension implementations](https://github.com/modelcontextprotocol/ext-skills/blob/main/docs/implementations.md), Skills over MCP in beta status is available in Claude Code (since v2.1.331), VS Code / GitHub Copilot and OpenCode. `docs/usage.md` also calls Claude Code and VS Code support beta. How to set the agentgateway URL in Claude Code, VS Code / GitHub Copilot and OpenCode is described in [`docs/clients.md`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/docs/clients.md). The server can be checked with the `mess-skills probe` command.

Marketplaces for Cursor and Codex are marked as not done yet in the requirements coverage.

### 6. Audit

Decisions about release, signing, pin, revocation, yank, export and import are written to `registry/governance.jsonl` and shown in the catalog. `mess-skills log-rebuild --repo . --registry registry --write` rebuilds this log from git history.

Requests to the MCP server are written to `audit.jsonl`: who came, which groups, which method, which URI, the digest and the allow or deny decision. In `demo.sh`, after a run, both allowed reads and denials by audience, revocation and missing token are visible.

Request traces through the gateway are configured in `agentgateway.yaml` with the `frontendPolicies.tracing` block pointing to an OTel Collector, and from there they can be sent to Langfuse. skills-registry itself does not send OTLP.

### 7. Owner transfer, revocation and yank

The skill owner is fixed by the previous release. It can be changed only with an explicit `ownerTransfer` block in the policy: `from`, `to`, `reason` and at least two different `approvedBy`.

Statuses: `active`, `deprecated` (still delivered, but marked), `archived`, `revoked`, `yanked`.

- `mess-skills revoke <namespace/skill> --reason "..."` withdraws the whole skill through the policy.
- `mess-skills revoke <namespace/skill> --version <v> --reason "..."` withdraws one version.
- `mess-skills yank <namespace/skill>@<version> --reason "..."` marks a version as yanked: it leaves delivery but remains for audit.

A revoked or yanked version does not return to live. The MCP server picks up a change to `index.json` without a restart. Marketplaces are updated by the next `gen`, that is, by the next CI run, not in the same second.

## How to deploy it yourself

The distribution is pinned by [release v0.1.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0). It contains the binaries `mess-skills-linux-x64` and `mess-skills-linux-arm64` and the file `SHA256SUMS.txt`. The install script downloads the binary and checks the checksum.

1. See the whole flow locally, without the network:

```sh
git clone https://github.com/mess-systems/skills-registry.git
cd skills-registry
git checkout v0.1.0
bun install
./demo.sh
bun test
```

On `v0.1.0`, `./demo.sh` runs through completely, and `bun test` gives 132 pass, 2 skip and 0 fail. The skips are the `cosign verify-blob` check and keyless Sigstore: they need `cosign` and an OIDC token.

2. Take the company skills repository starter [`examples/company-starter/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/company-starter): the example skill `example/hello`, `skills-policy.yaml`, `trust.json` and a workflow. A fuller sample with several namespaces, CODEOWNERS and a proposal form is in [`examples/skills-repo/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/skills-repo).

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

I ran this sequence on the binary from the release: the skill `example/hello@1.0.0` passed validation, the release was signed and verified, and a marketplace and a catalog were built.

3. Put a workflow into the skills repository:

- GitHub Actions, starter: [`examples/company-starter/.github/workflows/skills-ci.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/company-starter/.github/workflows/skills-ci.yml);
- GitHub Actions, full example: [`examples/skills-repo/.github/workflows/skills-release.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.github/workflows/skills-release.yml), keyless signing;
- Forgejo Actions: [`examples/skills-repo/.forgejo/workflows/skills-release.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.forgejo/workflows/skills-release.yml), signing with its own key from a secret;
- GitLab CI: [`examples/skills-repo/.gitlab-ci.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.gitlab-ci.yml), signing with its own key, the catalog is published through GitLab Pages.

All examples install `mess-skills` v0.1.0 from the release and check `SHA256SUMS.txt`. On a pull request they run `validate`, `report` and the scanners in report mode. On a tag `<namespace>/<skill>/v<semver>` they run `tag-check`, `build`, `sign`, `verify`, `gen` and `catalog`, then [`scripts/publish-generated.sh`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/scripts/publish-generated.sh) commits `registry/` and pushes each marketplace to its own repository. The GitHub Actions examples publish the catalog on GitHub Pages, GitLab CI puts it into a GitLab Pages artifact, and Forgejo Actions pushes it to the repository from `CATALOG_GIT_URL`. For this the company creates the marketplace repositories, sets the `MARKETPLACE_TOKEN` secret and enables Pages or sets `CATALOG_GIT_URL`.

4. Connect its own identity provider. MCP needs an issuer, an audience, a JWKS and a groups claim. The gateway example is designed for Keycloak, but Keycloak itself is not started in compose.

5. Start the MCP server behind the gateway from [`examples/agentgateway/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/agentgateway): put `registry/` and `trust.json` into `examples/agentgateway/data/`, replace the placeholder in `agentgateway.yaml`, set the OIDC variables and run `docker compose up`. `compose.yaml` specifies the public image `ghcr.io/mess-systems/skills-registry:v0.1.0`, so a local build is not needed (if desired, the image can also be rebuilt from the [`Dockerfile`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/Dockerfile) in the repository root):

```sh
docker pull ghcr.io/mess-systems/skills-registry:v0.1.0
cd examples/agentgateway
docker compose up
```

6. Check access and connect clients:

```sh
mess-skills probe --url http://localhost:3000/skills/mcp --token "$TOKEN"
```

The Claude Code, VS Code / GitHub Copilot and OpenCode settings for `/skills/mcp` and the shared `/mcp`, as well as the marketplace connection commands, are collected in [`docs/clients.md`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/docs/clients.md).

After that the company distributes client settings to people and decides whether to block pull requests on scanner findings. Right now the scanners do not do that.

## What another company gets

The company gets the pinned version v0.1.0 and the whole skill lifecycle: proposal, review with a pull request report, validation and scanning, immutable release, signing with its own key or keyless Sigstore, marketplaces for Claude Code and VS Code / GitHub Copilot, a catalog, an MCP server behind agentgateway, audit, owner transfer, revocation and yank. The starter [`examples/company-starter/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/company-starter) and the CI examples for GitHub, Forgejo and GitLab carry a release to the marketplaces without writing additional workflow.

On the company's side remain its own marketplace repositories, a secret for the CI bot, an identity provider and the decision of what to do with scanner findings.
