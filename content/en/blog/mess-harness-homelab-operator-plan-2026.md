---
title: "Mess Harness as the operator of an Enterprise Homelab: a pilot plan"
date: 2026-12-26T13:57:00+03:00
weight: 35
description: "A pilot plan: Mess Harness as the operator of an Enterprise Homelab, driven by skills. A private skills registry in Forgejo with Ed25519 signing and the key in OpenBao, mess-skills serve behind agentgateway, a plugin from the internal NORA npm registry, a homelab model in linked-workspace, an on-duty Automation task in Read Only mode, and traces in Langfuse as future datasets for evaluating models."
---

After the [end-to-end setup of Mess Harness, signed skills and WeKnora](https://mess.systems/blog/mess-harness-skills-weknora-stack-2026/), I decided to try [Mess Harness](https://github.com/mess-systems/mess-harness) on something more serious: turning it into the operator of my Enterprise Homelab. The idea is simple. Routine checks and changes in the homelab are described as skills, the skills live in git as executable runbooks, the agent runs them step by step, and a person keeps control over what the agent is allowed to do. Everything the agent does is recorded in [Langfuse](https://github.com/langfuse/langfuse), and these traces can later be turned into datasets for evaluating models on real homelab tasks.

The goal is twofold: automate homelab routine without losing control, and later share the experience with the homelab community. Below are the pilot plan, the first steps already taken, the pitfalls already hit, and what is still undecided. This is a plan, not a report of results.

![Pilot architecture: private homelab-skills registry in Forgejo, CI with checks and signing, releases, mess-skills serve, agentgateway, Mess Harness, OpenCode and Codex clients, plugin from NORA, linked-workspace and Langfuse](/images/blog/mess-harness-homelab-operator-plan-2026/01-pilot-architecture-light.png "Skills from the private homelab-skills registry in Forgejo go through CI, are signed with a key from OpenBao and are served through mess-skills serve and agentgateway to clients. The mess-skills-dsh plugin is installed from NORA, linked-workspace is connected to Mess Harness over stdio, and traces go to Langfuse over OTLP.")

## What the pilot consists of

The pilot gives three parts three roles:

- **Skills** are executable runbooks in git. A skill describes what to check or how to make a change, and it follows the same path as code: PR, checks, review, signed release.
- **Automation tasks** are the on-duty check. A scheduled task runs a check skill and collects a summary.
- **Langfuse** is the memory of the pilot. The traces of each session keep what the agent did, and later become datasets for evaluating models.

[Mess Harness](https://github.com/mess-systems/mess-harness) is a fork of [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) (DSH). In the previous note it already got a Linux client, a plugin for a signed skills catalog and tracing to Langfuse, so the pilot hardly needs to start from scratch.

## Skills at two levels

Homelab skills will live in two places.

The first level is the private repository `homelab-skills` in self-hosted [Forgejo](https://forgejo.org/). The skill format and lifecycle are taken from [skills-registry](https://github.com/mess-systems/skills-registry), which I wrote about in the note [“skills-registry: the lifecycle of agent skills in a company”](https://mess.systems/blog/skills-registry-lifecycle-2026/):

```text
PR
 → mess-skills validate
 → gitleaks + scanners (NVIDIA SkillSpector, Cisco skill-scanner), report mode
 → review by CODEOWNERS
 → tag <ns>/<skill>/v<semver>
 → build
 → sign (Ed25519, key in OpenBao; keyless Sigstore later)
 → verify against trust.json
```

The Ed25519 signature is made with a key stored in [OpenBao](https://github.com/openbao/openbao). Keyless signing through [Sigstore](https://github.com/sigstore/sigstore) is left for later. At the start, [gitleaks](https://github.com/gitleaks/gitleaks), [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) and [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) run in report mode: they write down findings but do not block a release.

Skills are served by its own `mess-skills serve`: a read-only MCP server for the Skills extension ([SEP-2640](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2640)), with the methods `skills/list`, `skills/get` and `resources/read` for `skill://` URIs. It sits behind [agentgateway](https://github.com/agentgateway/agentgateway), which verifies the JWT and applies `mcpAuthorization`. The clients, Mess Harness, [OpenCode](https://github.com/anomalyco/opencode) and [Codex](https://github.com/openai/codex), read the catalog over MCP.

For the gateway, the details from the article [“MCP tasks and skills through agentgateway: routing and authorization”](https://agentgateway.dev/blog/2026-12-04-agentgateway-mcp-tasks-skills/) matter here:

- agentgateway supports MCP Skills starting with `v1.8.0`;
- `skills/list` collects skills from all target servers into one list;
- if there is more than one target server, URIs are rewritten as `skill://<target>/<path>` so that the next request goes to the right server;
- an `mcpAuthorization` rule for a skill must take the target server into account through the `mcp.resource.target` field: in the check, `mcp.resource.name` contains the URI of the server itself, not the `skill://<target>/...` that the client sees;
- if skill-only servers and servers with tools sit side by side, a server without tools may answer `tools/list` with a “method not found” error, and with the default `failureMode: failClosed` the whole list fails. Then `failureMode: failOpen` is needed. This mode has a cost: it also hides a server that is genuinely unavailable.

The second level is the public [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry). Only anonymized skills will go there: addresses and hostnames are moved into variables like `${HOMELAB_*}`, and the actual values stay in the homelab.

## Plugins through NORA

Agent plugins in the homelab are installed through the internal npm registry [NORA](https://github.com/getnora-io/nora). NORA keeps published versions immutable and can curate what it serves: allowlist, blocklist, quarantine of new versions, internal namespaces. For agent plugins this is convenient: the client installs what has passed through the internal registry, not an arbitrary package from outside.

This is already done: `@mess-systems/mess-skills-dsh@0.1.0-homelab.2` is published to NORA, and Mess Harness installs the plugin from there. Along the way there was a lesson: DSH registers a plugin by package name, so the first build, published under the previous identifier, did not work, and the package got the name `@mess-systems/mess-skills-dsh`. Immutability has a downside: a published version cannot be overwritten (the registry answers 409), so a mistake in the version number leaves an extra package in the registry forever. Hence the rule: the version number is set by CI, not by a person by hand. Ordinary NORA tokens issued by its API are limited only by role (read, write or admin), without binding to a package. Namespace scoping exists through OIDC (`namespace_scope`), but OIDC is not used in the homelab yet.

If the plugin ever goes upstream, this name needs to be aligned with the public `integrations/dsh/package.json` in skills-registry.

## linked-workspace as the homelab model

The third part is a model of the homelab itself in [linked-workspace](https://github.com/mess-systems/linked-workspace). The `mess-arch ingest` command with the `compose` and `k8s` adapters collects state from Compose files and [k3s](https://github.com/k3s-io/k3s) manifests into an `.archjson` model stored in git:

```bash
mess-arch ingest --adapter compose --input compose.yaml --out proposal.json
mess-arch ingest --adapter k8s --input manifests.yaml --out proposal.json
mess-arch mcp --workspace <directory>
```

`mess-arch mcp` starts the linked-workspace MCP server over stdio, and Mess Harness connects to it as a local MCP server. The agent does not rewrite the model itself: ingest and agent actions create proposals that a person accepts, and the `impact_analysis` tool shows what a change will affect.

On top of this, a skill is planned that puts the whole scenario together: collect the state, plan the change, get approval, apply it, update the model.

## On duty: an Automation task in Read Only

The on-duty check works like this. `dsh --profile web` runs in the background as a user systemd unit. Every day at 08:00 an Automation task in a session with Read Only mode runs the `homelab-health-digest` skill. The skill checks:

- certificate expiry dates;
- free disk space;
- file system errors;
- k3s state;
- OpenBao status;
- gateway and Langfuse health;
- backup freshness.

The output is a summary where each check is marked OK, WARN or FAIL, and a list of actions.

Read Only was chosen deliberately. An Automation task does not get separate permissions: it inherits the permission preset of the session it runs in, and DSH has three presets: `read-only`, `workspace-write` and `danger-full-access`. In Read Only a write attempt is simply rejected, so the morning check cannot change anything. On Linux the DSH sandbox uses bubblewrap, and if it is missing, Landlock.

There is a limitation that matters for the on-duty check: scheduled tasks run only while the Host is running. That is why the background `dsh --profile web` under systemd is needed: the desktop client window does not have to stay open for this, but the Host process itself must be running.

## Second skill: agentgateway-add-model

The first skill only reads. The second, `agentgateway-add-model`, adds a model to the gateway configuration and therefore writes. For it the rule is different: the change goes only into a separate branch, and it is applied after a person confirms it.

## Langfuse: from traces to datasets

Mess Harness traces in Langfuse over OTLP already work, as a tree `Mess Harness → Turn → Chat completion`, as described in the [previous note](https://mess.systems/blog/mess-harness-skills-weknora-stack-2026/). The next step is to add tags to the traces: workspace, skill and task type. These tags can later be used to assemble datasets and evaluate models on real homelab tasks rather than on synthetic examples.

## First contribution: Referrers API in NORA

While figuring out where to store signed skill releases, I found a gap that gets in the way of more than just me. The homelab runs NORA 1.4.4, and Docker/OCI is disabled there because images live in Harbor, so in practice I have not tested OCI in NORA yet. But its [documentation](https://getnora.dev/registries/docker/) and [`COMPAT.md`](https://github.com/getnora-io/nora/blob/main/COMPAT.md) say directly that the OCI 1.1 Referrers API is not implemented. Through the Referrers API, [cosign](https://github.com/sigstore/cosign) and [notation](https://github.com/notaryproject/notation) attach signatures, SBOMs and attestations to an artifact, and [ORAS](https://github.com/oras-project/oras) and other clients find them. When a registry does not support the API, the specification offers clients a fallback: they themselves maintain a `sha256-<digest>` tag with the list of attachments. A local check on NORA 1.4.15 showed that this path works: ORAS in its default mode finds an attachment, and cosign signs an artifact and verifies the signature. What does not work is something else. A client that needs the Referrers API itself gets an error, and a manifest with `subject` written directly without updating the tag is not seen by other clients.

What already exists in the current NORA code on `main`: manifests are stored as they are, so the `subject` field is kept, and garbage collection does not delete artifacts that reference a stored manifest through `subject` ([#1079](https://github.com/getnora-io/nora/pull/1079)). What is missing: the route `GET /v2/<name>/referrers/<digest>` and the `OCI-Subject` header in the response to a manifest upload. There is no separate issue or PR about the Referrers API in the tracker, and in the [roadmap](https://github.com/getnora-io/nora/blob/main/ROADMAP.md) next to it is verification of cosign signatures when pulling from upstream.

The plan is:

1. Reproduce the gap locally: `oras attach`, `cosign sign` and `oras discover` against NORA in different client modes. This is already done, and the result is described above.
2. Open a design issue: opened, [#1424](https://github.com/getnora-io/nora/issues/1424). [CONTRIBUTING](https://github.com/getnora-io/nora/blob/main/CONTRIBUTING.md) asks to discuss large features before a PR. A separate question for discussion: how, when the API is enabled, to pick up attachments that clients have already written through the fallback tag.
3. First PR: Referrers API for hosted repositories, the `artifactType` filter, the `OCI-Subject` header and tests with cosign and ORAS.
4. Second PR: referrers for pull-through repositories, once it is clear how to tell a complete response from an incomplete cache without breaking the current behavior when the upstream is unavailable. The fallback tag remains the clients' responsibility.
5. Later and separately: an `oci://` source in skills-registry, so that `mess-skills serve` takes signed skills from any OCI registry: NORA, Harbor or GHCR.

## Order of work

| Step | What we do | State |
|---|---|---|
| 1 | Private `homelab-skills` registry and `mess-skills serve` behind agentgateway, deployment via [Ansible](https://github.com/ansible/ansible) | handed to a coding agent |
| 2 | First skill `homelab-health-digest` and the on-duty Automation task | handed to a coding agent |
| 3 | linked-workspace as the homelab model | planned |
| 4 | Skill `agentgateway-add-model` | planned |
| 5 | Workspace, skill and task type tags in Langfuse | planned |
| 6 | First anonymized skill in the public catalog | planned |
| 7 | Referrers API in NORA: design issue, then PR | design issue opened ([#1424](https://github.com/getnora-io/nora/issues/1424)) |

Steps 1 and 2 were handed to a coding agent for autonomous work with rules: deploy only from git, store secrets only in OpenBao, delete nothing with destroy commands, and at the end open one PR.

## Pitfalls already hit

While Mess Harness was being connected to the homelab, several incompatibilities turned up:

- strict OpenAI-compatible providers, for example Mistral 5, reject the `store` and `reasoning_content` fields in message history, and `content` given as an array needs to be normalized to a string. An analysis of these three cases is in the [previous note](https://mess.systems/blog/mess-harness-skills-weknora-stack-2026/);
- reasoning models spend a small `max_tokens` on hidden reasoning and return an empty answer. A limit of `16384` helps;
- the Linux client needs the system CA bundle for internal HTTPS services with certificates from its own PKI;
- OpenCode, when connecting to a remote MCP server, requires `oauth: false` if the server does not use OAuth.

## What is still undecided

- Where to store signed skill releases as OCI artifacts: in NORA or in [Harbor](https://github.com/goharbor/harbor). According to the [NORA documentation](https://getnora.dev/registries/docker/) (as of December 2026), it supports OCI Distribution but does not implement the OCI 1.1 Referrers API, through which cosign and notation attach signatures and SBOMs to an artifact; signatures are still found through the client-side fallback tag. `mess-skills serve` also cannot read releases from an OCI registry yet.
- When to move to keyless signing instead of the Ed25519 key in OpenBao.
- When to switch the scanners from report mode to blocking mode.
- How to check for leaks of internal addresses. The built-in `mess-skills` scanner catches secrets and keys, but not internal IP addresses, and anonymized skills in the public catalog need such a check.

The first two steps are already in progress with a coding agent. When the private registry, `mess-skills serve` behind the gateway and the morning `homelab-health-digest` work, there will be a separate post about it.

## Sources and projects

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
- [Mess Harness on Linux, signed skills and WeKnora: an end-to-end setup in one day](https://mess.systems/blog/mess-harness-skills-weknora-stack-2026/)
- [skills-registry: the lifecycle of agent skills in a company](https://mess.systems/blog/skills-registry-lifecycle-2026/)
