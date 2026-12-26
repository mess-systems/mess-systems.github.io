---
title: "Corporate memory of people and agents: WeKnora, Onyx and access rights through OpenFGA"
date: 2026-12-25T16:30:00+03:00
weight: 31
description: "A comparison of WeKnora v0.9.3 and Onyx CE for the corporate memory of people and agents: why neither gives document-level permissions synced with the source system, the ParadeDB licensing nuance, five permission patterns of Feishu (Lark) Wiki v2, an OpenFGA schema and two architectures: a quick pilot “one knowledge base = one audience” and a mature combination of retrieval/Wiki + OpenFGA + Graphiti/Cognee."
---

**Lead:** A shared company memory that both people and agents answer from depends not so much on search quality as on access rights. If an agent searches the whole knowledge base under a shared service account, sooner or later it will quote to an employee a document that employee is not allowed to see. Below is a review of two ready-made open-source systems, [Tencent/WeKnora](https://github.com/Tencent/WeKnora) `v0.9.3` and [Onyx](https://github.com/onyx-dot-app/onyx) `v6.0.1` in the Community edition, from the point of view of permissions. Then the permission model of [Feishu (Lark) Wiki v2](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-overview) as a reference, an [OpenFGA](https://github.com/openfga/openfga) schema based on that model, and two architectures: a quick pilot on WeKnora and a mature combination of a search engine and Wiki, OpenFGA, and agent memory on [Graphiti](https://github.com/getzep/graphiti) or [Cognee](https://github.com/topoteretes/cognee).

Snapshot as of 25.12.2026. Versions were checked against releases and sources at the corresponding tags.

| Project | Version | Release date (MSK) | License |
|---|---|---|---|
| [Tencent/WeKnora](https://github.com/Tencent/WeKnora) | [`v0.9.3`](https://github.com/Tencent/WeKnora/releases/tag/v0.9.3) | 25.12.2026 | MIT, with a list of third-party components |
| [onyx-dot-app/onyx](https://github.com/onyx-dot-app/onyx) | [`v6.0.1`](https://github.com/onyx-dot-app/onyx/releases/tag/v6.0.1) | 24.12.2026 | MIT outside the `ee/` directories; the `ee/` directories are under the Onyx Enterprise License |
| [onyx-dot-app/agent-wiki](https://github.com/onyx-dot-app/agent-wiki) | latest tag `agent-workspace-0.3.35` | 24.07.2026 | Elastic License 2.0 (not OSI) |
| [openfga/openfga](https://github.com/openfga/openfga) | `v1.23.1` | 10.12.2026 | Apache-2.0 |
| [getzep/graphiti](https://github.com/getzep/graphiti) | `v1.0.1` | 17.12.2026 | Apache-2.0 |
| [topoteretes/cognee](https://github.com/topoteretes/cognee) | `v1.6.19` | 24.12.2026 | Apache-2.0 |
| [Feishu Wiki v2 API](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-overview) | documentation | — | proprietary SaaS, used only as a reference for the model |

## 1. Short conclusion

**Neither WeKnora nor Onyx CE gives document-level permissions synced with the source system.**

In WeKnora the unit of access is the workspace and the knowledge base (KB): a role in the workspace, resource ownership, and sharing of a KB between workspaces through “organizations”. Copies imported by connectors **inherit the KB permissions**, and revoking access in the source does not affect the copy. For WeCom Drive this is stated directly in the `v0.9.3` release notes.

In Onyx CE a document is visible to the creator of the connector and to everyone if the connector is public. Syncing permissions from the source (Auto-sync) and groups exist only in Enterprise and Cloud ([Understanding Permissions](https://docs.onyx.app/admins/permissions/understanding_permissions)).

So among the open-source options reviewed there is no ready-made system where you “install it and document permissions are pulled in from Confluence or a drive”. WeKnora, however, gives the best ready foundation.

**For a pilot today, WeKnora `v0.9.3` fits** as a core of RAG, a self-maintained Wiki, an agent and an MCP server, on one condition: **one KB — one access audience**. Different clearance levels mean different KBs and different workspaces. Agents and external MCP clients are given only keys and endpoints limited to the required KBs. The license is MIT, and there is a Helm chart, OIDC, tracing to Langfuse over OTLP, Qdrant or PostgreSQL as the search engine, and a Russian interface.

**As a reference for the permission model, Feishu (Lark) Wiki v2 fits.** It is not a candidate for deployment, but a proven data and permission model:

- a tree node (`node_token`) is separate from the content object (`obj_token` + `obj_type`);
- the tree has three permission levels: reading a node, editing a single page, editing a container;
- an application or bot sees nothing by default until it is explicitly added as a space member or a document collaborator;
- Wiki search works only on behalf of a user (`user_access_token`);
- the personal library of someone who has left is transferred to a designated employee (`my_library_resigned`).

These patterns carry over into an OpenFGA schema.

**For mature production with strict document permissions, a composition is needed:** WeKnora or Onyx as the indexing and answering engine, **OpenFGA** as the single source of access decisions based on the Feishu model, and **Graphiti or Cognee** as the temporal and episodic memory of agents. Permission filtering is done **before or inside** search (pre-filtering or a materialized list of allowed objects), not after results are returned.

## 2. Summary matrix

| Criterion | WeKnora v0.9.3 | Onyx CE (v6.0.1) | Onyx Enterprise | OpenFGA + Graphiti/Cognee + Qdrant/pgvector | Feishu Wiki v2 (reference) |
|---|---|---|---|---|---|
| License | MIT; third-party components Apache-2.0, MIT, MPL-2.0 | MIT (core) | commercial (`ee/` directories) | Apache-2.0 (OpenFGA, Graphiti, Cognee, [Qdrant](https://github.com/qdrant/qdrant)); [pgvector](https://github.com/pgvector/pgvector) under a PostgreSQL-style license | proprietary SaaS |
| Stack | Go, Python docreader (gRPC), Vue | Python, Next.js | same | assembled: OpenFGA (Go), Graphiti and Cognee (Python) | — |
| Data model and Wiki | KB → documents → chunks; **Wiki mode**: automatic generation of linked Markdown pages (`summary`, `entity`, `concept`, `index`, `synthesis`, `comparison`), folders, versions with the edit author (`pipeline`/`agent`/`user`/`revert`), rollback | documents and chunks from connectors; no built-in Wiki. The separate Agent Wiki is Markdown in git, ELv2 | same | own model, nodes and objects are designed independently | space → tree of nodes; a node references an object `doc/sheet/bitable/file/folder` |
| Hybrid RAG and GraphRAG | vector + keywords, RRF fusion; rerankers; optional entity graph on Neo4j + APOC | hybrid index, agentic RAG, Deep Research | same | Qdrant/pgvector + own BM25/FTS; Graphiti is a temporal graph of episodes and facts; Cognee is a knowledge graph over datasets | not a RAG system |
| Search engines | PostgreSQL (pgvector + ParadeDB `pg_search`, default), SQLite, Elasticsearch v7/v8, OpenSearch, **Qdrant**, Milvus, Weaviate, Apache Doris, Tencent VectorDB | OpenSearch by default in Helm | same | Qdrant or pgvector | — |
| Permission model | **workspace RBAC** (Owner/Admin/Contributor/Viewer) + resource ownership + sharing of KBs and agents between workspaces; **no document permissions**; source permissions are not synced | connector creator + everyone (public connector); no groups | groups, group permissions, **Auto-sync of permissions from the source**, SCIM | **ReBAC** of arbitrary depth (OpenFGA); Cognee has dataset-level ACL; Graphiti uses `group_id` as a partition, reference servers without authentication | space membership + node permissions: read / edit page / edit container |
| Permissions of agents and bots | scoped API keys with a list of allowed KBs; MCP endpoints with their own token, KB scope and tool allowlist; `read_only` / `confirm` / `auto_write` modes | MCP Server: OAuth on behalf of the user or PAT; “document permissions are always enforced” | + service accounts | the agent as a separate subject acting `on_behalf_of`; intersection of permissions | an application or bot gets access only as a space member or a document collaborator |
| Agents: MCP, skills, sandboxes | ReAct agent, multi-agent delegation; MCP client; **built-in MCP Server** `/mcp/<endpoint_id>`; skills from ClawHub/SkillHub/Git/ZIP; Docker / E2B / CubeSandbox sandboxes | agents, actions, MCP integrations, skills, sandbox | same | not out of the box | API for applications |
| Observability and limits | **Langfuse over OTLP/HTTP**, workspace audit log, queue panel; in `v0.9.3` usage accounting by agents, KBs and tasks, spending alerts and limits, stopping loops of tool calls | tracing to Langfuse/Braintrust | + spending limits, audit log | Langfuse through the gateway; the rest is custom | — |
| Connectors | Feishu wiki / Feishu Drive / Lark, WeCom Drive (`v0.9.3`), Confluence, GitLab, Tencent IMA, Notion, Yuque, DingTalk Docs, Seafile, RSS; Nextcloud is described in the documentation | 60+ connectors (Confluence, GitLab, Notion, Google Drive, Jira, Slack and others) | + connectors with permission sync | own synchronizers | — |
| Authentication | password or **OIDC**; syncing groups from the IdP is not described in the documentation | one SSO provider (OIDC/SAML) in all editions | multiple SSO, SCIM | Keycloak + OpenFGA | — |
| Operation in Kubernetes | Helm chart in the repository (`helm/`, chart 0.1.2, appVersion `v0.9.3`), Docker Compose, Lite binary | Helm, Docker Compose | same | each component separately | — |
| Localization | interface: zh-CN, zh-TW, en-US, ja-JP, ko-KR, **ru-RU**; documentation in the repository is mostly in Chinese | English | same | — | Chinese, English |

## 3. WeKnora v0.9.3

### 3.1. What is strong in it

1. **Three modes over one knowledge base:** hybrid RAG with citations, a ReAct agent with tools, and a **self-maintained Wiki**. The Wiki generates entity and concept pages with links to sources (`SourceRefs`, `ChunkRefs`), keeps versions and distinguishes who edited: the pipeline, an agent, a person or a rollback. A rollback creates a new version, so it can be rolled back too. History is cleaned by two thresholds: after 50 versions auto-generated snapshots are deleted, after 200 any versions. `v0.9.3` added recovery of an interrupted Wiki build from a saved plan.
2. **Swappable search engines.** By default PostgreSQL with pgvector and ParadeDB `pg_search` (BM25). Qdrant, Milvus, Weaviate, Elasticsearch, OpenSearch, Doris, Tencent VectorDB and SQLite are supported. For managed PostgreSQL without `pg_search`, the documentation directly suggests moving search to Qdrant. A vector store can be bound to a specific KB.
3. **The agent part and integrations.** A built-in MCP Server over Streamable HTTP: several endpoints can be created per workspace, each with its own token (stored as SHA-256, can be rotated), KB scope, tool allowlist (read-only by default) and requests-per-minute limit. The MCP client supports OAuth 2.0 with dynamic registration and PKCE, and tokens are stored separately for each principal. Since `v0.9.3`, session secrets or caller attributes can be passed in headers to trusted MCP services; the receiving side is responsible for authorization.
4. **Operations.** Tracing to Langfuse through OpenTelemetry (OTLP/HTTP), an audit log, a queue panel. `v0.9.3` added model usage accounting by agents, KBs and scheduled tasks, alerts and limits, up to five fallback chat models, and stopping an agent that repeats a failed call or goes in circles without new data. Enforcement of limits and failover are off by default.
5. **Execution control.** Three modes: read-only, confirmation before a change, automatic writing. Destructive operations require confirmation even in automatic mode. Execution permissions do not extend KB permissions.

### 3.2. Limitations

**Access rights.**

- A workspace (tenant) defines the scope of resources and permissions. Inside a workspace, a Viewer sees the KB list, documents, search and preview; a Contributor manages the resources they created; an Admin manages everything in the workspace. Only the Owner manages members.
- Between workspaces, KBs and agents are opened through “organizations”: the resulting permissions equal the minimum of the sharing permissions and the role of the receiving workspace in the organization, and a user with the Viewer role in their own workspace does not get write permissions.
- **There are no permissions at the level of an individual document or Wiki page.** Wiki routes are checked at the KB level (`KBAccessRead` / `KBAccessWrite`).
- **Permissions from sources are not carried over.** For WeCom Drive, the `v0.9.3` notes say: imported copies inherit the KB permissions, and revoking access in the source does not delete already imported copies. For the other connectors, ACL sync is not described in the documentation, and the access model does not imply it.
- The built-in MCP Server authenticates the **endpoint**, not the end user: the endpoint token opens the KBs configured for it. So such an endpoint cannot be given to an agent that works for people with different clearances if these KBs contain data not meant for everyone.
- There is a cross-tenant superuser flag (`IsCrossTenantSuperuser`) and an `enable_rbac` flag, which in `false` mode only writes to the log. Before production, it is worth making sure that RBAC is enabled and that the list of superusers is empty or controlled.

Practical conclusion: in WeKnora the unit of isolation is the KB. Knowledge can be split into KBs by audience (team, project, clearance level), but this is manual discipline, not automatic permission sync.

**GraphRAG.** The entity graph is stored in Neo4j and requires the APOC plugin. Neo4j Community Edition is distributed under GPL-3.0. The Wiki link graph is a separate feature and does not need Neo4j.

**Licenses of the default services.** The default database image is `paradedb/paradedb`, and [ParadeDB](https://github.com/paradedb/paradedb) is distributed under **AGPL-3.0**. It is a separate service, not part of WeKnora, but for a license policy it is worth taking into account or replacing: business data in plain PostgreSQL, search in Qdrant (Apache-2.0).

**Sandboxes.** The Docker backend is off by default. A local connection requires passing the Docker socket into the application container, and that gives the application control over the host's Docker. Scripts run as `root` inside the sandbox by default. For self-hosted, an E2B-compatible backend or CubeSandbox with an egress policy is more sensible.

**Localization and ecosystem.** There is a Russian interface: the `frontend/src/i18n/locales/ru-RU` directory and an entry in the [CHANGELOG](https://github.com/Tencent/WeKnora/blob/v0.9.3/CHANGELOG.md) about English and Russian support. The documentation in the repository (`website-docs/`) is mostly in Chinese. Some integrations are oriented toward the Chinese ecosystem (WeChat, WeCom, QQBot, DingTalk, Yuque, Tencent IMA, Tencent, Alibaba, Huawei and Volcengine clouds), but the core components are neutral: OIDC, Ollama, OpenAI-compatible APIs, S3/MinIO, Qdrant, OpenSearch.

### 3.3. The license of WeKnora itself

- [`LICENSE`](https://github.com/Tencent/WeKnora/blob/v0.9.3/LICENSE) in `v0.9.3`: “WeKnora is licensed under the MIT except for the third-party components listed below”. The list includes Apache-2.0 (`longbridgeapp/opencc`) and MIT (`anydoc`, modified by Tencent; `wails`).
- `licenses/` contains the texts of Apache-2.0, MIT, BSD-3-Clause and **MPL-2.0** (`go-sql-driver/mysql`, `go-m1cpu`). MPL-2.0 is a weak file-level copyleft and does not get in the way of internal use.
- `THIRD_PARTY_NOTICES.md` says directly that the GPL code of `cedar-go` is **not included**: only the OpenCC dictionary data is used.
- AGPL, BSL and SSPL were not found in the license of WeKnora itself. The GitHub API shows `NOASSERTION` only because the file starts with a Tencent notice and contains a list of third-party components.
- The licenses of the default services are counted separately: ParadeDB (AGPL-3.0) and Neo4j CE (GPL-3.0).

## 4. Onyx CE and Agent Wiki

Onyx remains a strong enterprise search: more than 60 connectors, an MCP Server with OAuth on behalf of the user, and one SSO provider available in all editions. But document permissions from sources, groups, SCIM, audit and spending limits belong to Enterprise.

The separate [Agent Wiki](https://github.com/onyx-dot-app/agent-wiki) from the Onyx team is interesting for its permission model on paths and folders and stores pages as Markdown in git. It is distributed under Elastic License 2.0, so it is not part of the target open-source stack. The last push to the repository was on 27.08.2026, and the documentation is marked as under development.

## 5. The permission model of Feishu (Lark) Wiki v2

Sources: [Wiki overview](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-overview), [FAQ](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-qa), [list of spaces](https://open.feishu.cn/document/server-docs/docs/wiki-v2/space/list), [list of child nodes](https://open.feishu.cn/document/server-docs/docs/wiki-v2/space-node/list), [Wiki search](https://open.feishu.cn/document/server-docs/docs/wiki-v2/search_wiki), [wiki token routing in larksuite/cli](https://github.com/larksuite/cli/blob/HEAD/skills/lark-shared/references/lark-wiki-token-routing.md).

### Pattern 1. A tree node and a content object are different entities (`node_token` ≠ `obj_token`)

- A **space** (`space_id`) is a knowledge container. Types: `team` (team space), `my_library` (personal library), `person` (old version, disabled), `my_library_resigned`.
- A **node** (`node_token`) is an element of the hierarchy. It references a real object: `obj_token` + `obj_type` (`doc`, `sheet`, `bitable`, `file`, `folder`; in the Lark CLI also `docx`, `slides`, `mindnote`). To read or change the content, the API of the corresponding object is called with `obj_token`.
- An existing document can be embedded into the tree (`move_docs_to_wiki`); this is an asynchronous operation with a `task_id`.

**What to take:** store the structure (placement, hierarchy, navigation) separately from the content and its versions. Permissions on placement and permissions on content are described separately.

### Pattern 2. Three permission levels on the tree

| Permission | What it allows |
|---|---|
| Read node (节点阅读权限) | viewing a node or document; if there is an edit permission, read access is automatic |
| Edit container (容器编辑权限) | editing the document **and** adding or removing child nodes; space administrators always have it and it cannot be removed |
| Edit single page (单页面编辑权限) | editing the document **without** the right to add or remove child nodes |

By default a space member gets read permission; this can be changed in the space settings. Moving a node requires the container edit permission on both the source and the target parent node (from the description of error 131006 in [Get Wiki node information](https://open.larksuite.com/document/server-docs/docs/wiki-v2/space-node/get_node)).

**What to take:** an agent that maintains a Wiki can be given the right to edit the text of a page without the right to change the structure. This reduces the damage from a mistaken or injected command.

### Pattern 3. Zero default access for applications and bots

- Only its members have access to a space.
- An application or bot gets access in one of two ways: it is added as a **space member or administrator**, or as a **document collaborator**. For partial access, the application is added as a collaborator of the required node, and it gets collaborator permissions on the documents under that node.
- All Wiki API methods except creating a space and Wiki search allow `tenant_access_token` (on behalf of the application), but the application itself must be authorized by an administrator in advance.

**What to take:** an agent is a separate subject with no default permissions. Access is granted by an explicit relationship, with a limited scope and the ability to revoke it.

### Pattern 4. Search on behalf of the user

- [Wiki search](https://open.feishu.cn/document/server-docs/docs/wiki-v2/search_wiki): `POST /open-apis/wiki/v2/nodes/search`, credential requirement — **only `user_access_token`**. A user finds only what is visible to them.
- The list of child nodes is filtered by permissions: a page may come back empty with `has_more = true`.

**What to take:** an agent answering a person searches within that person's permissions, not under a service account. An empty answer does not mean there is no data, so the answer must not reveal the existence of closed documents.

### Pattern 5. Preserving the knowledge of people who left (`my_library_resigned`)

In the list of spaces, the parameter `space_type=my_library_resigned` returns the libraries of people who left. The definition in the documentation: “离职文档库，离职成员的个人文档库，成员离职后将转移给指定成员管理” — the personal document library of a departed member, which after their departure is transferred to a designated member to manage.

**What to take:** an employee leaving is part of the memory model. Personal knowledge is not deleted and does not become shared automatically; it passes to a successor with permissions preserved.

## 6. An OpenFGA schema based on these patterns

An illustration, not tested on a stand. The syntax is described in the [OpenFGA configuration language documentation](https://openfga.dev/docs/configuration-language).

```
model
  schema 1.1

type user

type agent
  relations
    define sponsor: [user]

type group
  relations
    define member: [user, group#member]

type space
  relations
    define admin: [user]
    define editor: [user, group#member]
    define viewer: [user, group#member] or editor or admin

type node
  relations
    define parent: [space, node]
    define container_editor: [user, group#member, agent] or admin from parent or container_editor from parent
    define page_editor: [user, group#member, agent] or container_editor
    define viewer: [user, group#member, agent] or page_editor or viewer from parent

type document
  relations
    define node: [node]
    define collaborator_editor: [user, group#member, agent]
    define collaborator_viewer: [user, group#member, agent]
    define can_edit: collaborator_editor or page_editor from node
    define can_view: collaborator_viewer or can_edit or viewer from node
```

How the schema reflects the patterns:

- `node` and `document` are separate, like `node_token` and `obj_token` (pattern 1);
- `container_editor` and `page_editor` give the agent the ability to edit text without the right to change the tree (pattern 2);
- `agent` has no permissions until it is explicitly added to `viewer`, `page_editor`, `container_editor` or the document collaborators (pattern 3);
- the rule for an agent: the decision equals `can_view` for the agent itself **and** `can_view` for the sponsoring user (`on_behalf_of`), that is, the intersection of permissions (pattern 4).

Inheritance through `parent` sets a cascade of permissions down the tree. Denials in OpenFGA are modeled separately through exclusions, if they are needed. The inheritance rules of Feishu Wiki itself are not explicitly described in the overview, so the cascade in the schema is a design decision, not a copy of Feishu's behavior.

## 7. Two architectures

### Option A. Quick pilot: WeKnora as the core

```
Users ──OIDC──> Keycloak
                         │
Agents / IDE ──MCP──> agentgateway ──> WeKnora MCP endpoints (one per audience)
                         │                     │
                      Langfuse <──OTLP──────── WeKnora app ──> PostgreSQL (business data)
                                               │         └──> Qdrant (search)  or ParadeDB
                                               └──> docreader, Redis, S3/MinIO
```

1. Deploy WeKnora `v0.9.3` with the Helm chart in a test cluster and pin the image version, not `latest`.
2. Connect OIDC to [Keycloak](https://www.keycloak.org/). If IdP groups cannot be mapped to workspace roles, membership is maintained in WeKnora manually or through the API.
3. Design KBs by audience: one KB — one audience. Closed materials are not placed in a KB available to a broad workspace.
4. For agents, create separate MCP endpoints: only read tools, only the required KBs, their own request limit. Route traffic to models and MCP through [agentgateway](https://agentgateway.dev/), and traces to [Langfuse](https://langfuse.com/).
5. If the license policy excludes AGPL, use plain PostgreSQL for data and Qdrant for search.
6. Turn on Wiki auto-generation selectively: it increases the number of model calls. The quality of auto-generation in Russian and English should be checked on one set of documents.
7. Exit criteria for the pilot: no leaks between audiences in tests (user A does not get fragments of user B's KB in the answer, in citations or through MCP); acceptable answer quality in Russian; traces visible in Langfuse; a clear upgrade process (database migrations, backups of the database, files and encryption key — a requirement of the `v0.9.1` notes).

### Option B. A mature system with strict document permissions

```
Sources (Confluence, GitLab, wiki, drives)
   │ content                         │ source ACL
   ▼                                 ▼
Indexing (WeKnora or own pipeline) ──> mapping table doc_id ↔ object
   │                                 OpenFGA (model based on Feishu Wiki v2)
   ▼                                 │ ListObjects(user, can_view) ∩ ListObjects(agent, can_view)
Search index (Qdrant payload / pgvector) <── filter by allowed doc_id BEFORE results
   │
   ├──> the agent answers only with allowed fragments
   └──> Graphiti / Cognee: episodic and temporal memory of agents (who, when, what was decided, what was replaced)
```

1. **OpenFGA is the single point of access decisions.** Membership from Keycloak, the structure of spaces and nodes, document collaborators and source ACLs are synced into it. The ACL synchronizer is a custom component; its cost and the latency of permission revocation are the main risk, and it is worth measuring on one or two sources.
2. **Pre-filtering.** The list of allowed documents is passed into a Qdrant filter (payload) or an SQL condition before ranking. Post-filtering after top-k gives incomplete results and a risk of leakage through summarization. For very large lists, a materialized access table fits.
3. **WeKnora in this scheme** remains the engine for parsing, indexing, Wiki and the agent, but only if its search can be limited to a list of documents from outside. A built-in external permission filter was not found in the documentation. If there is none, either WeKnora holds only the data of one audience (option A), or search is built independently on top of Qdrant or pgvector.
4. **Graphiti or Cognee** is a layer of agent memory, not a replacement for document storage. Graphiti provides temporal edges and episodes; its reference MCP and REST servers are explicitly marked as unauthenticated, so they need a custom service with permission checks in front of them. In multi-user mode, Cognee provides dataset-level ACL (read/write/delete/share for users, tenants and roles, see [ACL](https://docs.cognee.ai/core-concepts/multi-user-mode/permissions-system/acl) and [Permissions Setup](https://docs.cognee.ai/setup-configuration/permissions)), that is, coarser than a document; document permissions still remain in OpenFGA. Graphiti requires a graph database: Neo4j (CE is GPL-3.0), FalkorDB, Amazon Neptune or an embedded engine.
5. **Departure** according to pattern 5: personal memory areas pass to a successor, the agent's links to its sponsor are revoked, and agent access is reviewed.

## 8. What follows from this

For a pilot where each knowledge base serves one audience, WeKnora `v0.9.3` is the most ready open-source option: MIT, Helm, OIDC, Langfuse, a Russian interface and a Wiki that the system maintains itself. It does not solve document permissions, and this needs to be built into the KB split in advance.

When permissions must reach an individual document and follow the source system, the access decision is moved into a separate layer. The Feishu Wiki v2 model provides a ready set of rules for this, OpenFGA expresses them, and search must apply them before returning results. Agent memory on Graphiti or Cognee is added alongside as a separate layer and is also subject to these rules.

More about what is called agent memory and what approaches to it exist is in the overview [“Memory of AI agents: where I start figuring it out”](/ru/blog/agent-memory-overview/) (in Russian).

## Sources

- WeKnora: [repository](https://github.com/Tencent/WeKnora), [release v0.9.3](https://github.com/Tencent/WeKnora/releases/tag/v0.9.3), [`LICENSE`](https://github.com/Tencent/WeKnora/blob/v0.9.3/LICENSE), [CHANGELOG](https://github.com/Tencent/WeKnora/blob/v0.9.3/CHANGELOG.md); documentation in the repository (`website-docs/`): RBAC and OIDC, agent permissions, search engines, knowledge graph, Wiki, MCP, observability, skills and sandboxes, data sources.
- Onyx: [repository](https://github.com/onyx-dot-app/onyx), [Understanding Permissions](https://docs.onyx.app/admins/permissions/understanding_permissions).
- Agent Wiki: [onyx-dot-app/agent-wiki](https://github.com/onyx-dot-app/agent-wiki).
- OpenFGA: [repository](https://github.com/openfga/openfga), [configuration language](https://openfga.dev/docs/configuration-language).
- Graphiti: [README](https://github.com/getzep/graphiti).
- Cognee: [repository](https://github.com/topoteretes/cognee), [Permissions Setup](https://docs.cognee.ai/setup-configuration/permissions), [ACL](https://docs.cognee.ai/core-concepts/multi-user-mode/permissions-system/acl), [Tenants](https://docs.cognee.ai/core-concepts/multi-user-mode/permissions-system/tenants).
- Feishu Wiki v2: links in section 5.
- Licenses: [ParadeDB](https://github.com/paradedb/paradedb) (AGPL-3.0), [Neo4j](https://github.com/neo4j/neo4j) (GPL-3.0), [Qdrant](https://github.com/qdrant/qdrant) (Apache-2.0).
