---
title: "人和智能体的企业记忆：WeKnora、Onyx 以及通过 OpenFGA 的访问权限"
date: 2026-12-25T16:30:00+03:00
weight: 31
description: "从人和智能体的企业记忆角度比较 WeKnora v0.9.3 和 Onyx CE：为什么两者都不提供与源系统同步的文档级权限、ParadeDB 的许可证细节、Feishu（Lark）Wiki v2 的五种权限模式、OpenFGA 模式，以及两种架构：快速试点“一个知识库 = 一类受众”，和成熟的 retrieval/Wiki + OpenFGA + Graphiti/Cognee 组合。"
---

**导语：** 人和智能体都从中获取答案的公司共享记忆，与其说取决于搜索质量，不如说取决于访问权限。如果智能体用共享的服务账号在整个知识库中搜索，它迟早会向员工引用该员工无权查看的文档。下面从权限角度分析两个现成的开源系统：[Tencent/WeKnora](https://github.com/Tencent/WeKnora) `v0.9.3` 和 Community 版的 [Onyx](https://github.com/onyx-dot-app/onyx) `v6.0.1`。然后是作为参照的 [Feishu (Lark) Wiki v2](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-overview) 权限模型、按该模型设计的 [OpenFGA](https://github.com/openfga/openfga) 模式，以及两种架构：基于 WeKnora 的快速试点，和由搜索引擎与 Wiki、OpenFGA，以及基于 [Graphiti](https://github.com/getzep/graphiti) 或 [Cognee](https://github.com/topoteretes/cognee) 的智能体记忆组成的成熟组合。

截至 2026 年 12 月 25 日。版本已按相应标签上的发布版本和源码核对。

| 项目 | 版本 | 发布日期（MSK） | 许可证 |
|---|---|---|---|
| [Tencent/WeKnora](https://github.com/Tencent/WeKnora) | [`v0.9.3`](https://github.com/Tencent/WeKnora/releases/tag/v0.9.3) | 25.12.2026 | MIT，附第三方组件清单 |
| [onyx-dot-app/onyx](https://github.com/onyx-dot-app/onyx) | [`v6.0.1`](https://github.com/onyx-dot-app/onyx/releases/tag/v6.0.1) | 24.12.2026 | `ee/` 目录之外为 MIT；`ee/` 目录采用 Onyx Enterprise License |
| [onyx-dot-app/agent-wiki](https://github.com/onyx-dot-app/agent-wiki) | 最新标签 `agent-workspace-0.3.35` | 24.07.2026 | Elastic License 2.0（非 OSI） |
| [openfga/openfga](https://github.com/openfga/openfga) | `v1.23.1` | 10.12.2026 | Apache-2.0 |
| [getzep/graphiti](https://github.com/getzep/graphiti) | `v1.0.1` | 17.12.2026 | Apache-2.0 |
| [topoteretes/cognee](https://github.com/topoteretes/cognee) | `v1.6.19` | 24.12.2026 | Apache-2.0 |
| [Feishu Wiki v2 API](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-overview) | 文档 | — | 专有 SaaS，仅作为模型参照 |

## 1. 简短结论

**WeKnora 和 Onyx CE 都不提供与源系统同步的文档级权限。**

在 WeKnora 中，访问单位是工作空间和知识库（KB）：工作空间中的角色、资源所有权，以及通过“组织”在工作空间之间共享 KB。连接器导入的副本**继承 KB 的权限**，而在源端撤销访问不会影响副本。对于 WeCom Drive，`v0.9.3` 的发布说明中直接写明了这一点。

在 Onyx CE 中，文档对连接器的创建者可见；如果连接器是公开的，则对所有人可见。从源端同步权限（Auto-sync）和用户组只在 Enterprise 和 Cloud 中提供（[Understanding Permissions](https://docs.onyx.app/admins/permissions/understanding_permissions)）。

因此，在所考察的开源方案中，没有“装好之后文档权限就从 Confluence 或网盘自动同步过来”的现成系统。不过 WeKnora 提供了最好的现成基础。

**对于今天的试点，WeKnora `v0.9.3` 适合**作为由 RAG、自我维护的 Wiki、智能体和 MCP 服务器组成的核心，但有一个条件：**一个 KB 对应一类访问受众**。不同的访问级别意味着不同的 KB 和不同的工作空间。智能体和外部 MCP 客户端只获得限定在所需 KB 范围内的密钥和 endpoint。许可证为 MIT，有 Helm chart、OIDC、通过 OTLP 追踪到 Langfuse，可用 Qdrant 或 PostgreSQL 作为搜索引擎，并有俄文界面。

**作为权限模型的参照，Feishu (Lark) Wiki v2 合适。** 它不是部署候选，而是一个经过验证的数据和权限模型：

- 树节点（`node_token`）与内容对象（`obj_token` + `obj_type`）分离；
- 树上有三个权限级别：阅读节点、编辑单个页面、编辑容器；
- 应用或机器人默认什么都看不到，直到被显式添加为空间成员或文档协作者；
- Wiki 搜索只能以用户身份进行（`user_access_token`）；
- 离职人员的个人文档库会移交给指定员工（`my_library_resigned`）。

这些模式可以迁移到 OpenFGA 模式中。

**对于有严格文档权限的成熟生产环境，需要组合使用：** WeKnora 或 Onyx 作为索引和回答引擎，**OpenFGA** 作为按 Feishu 模型做出访问决定的唯一来源，**Graphiti 或 Cognee** 作为智能体的时间和情景记忆。权限过滤在搜索**之前或之中**完成（pre-filtering 或物化的允许对象列表），而不是在返回结果之后。

## 2. 汇总矩阵

| 标准 | WeKnora v0.9.3 | Onyx CE (v6.0.1) | Onyx Enterprise | OpenFGA + Graphiti/Cognee + Qdrant/pgvector | Feishu Wiki v2（参照） |
|---|---|---|---|---|---|
| 许可证 | MIT；第三方组件为 Apache-2.0、MIT、MPL-2.0 | MIT（核心） | 商业（`ee/` 目录） | Apache-2.0（OpenFGA、Graphiti、Cognee、[Qdrant](https://github.com/qdrant/qdrant)）；[pgvector](https://github.com/pgvector/pgvector) 采用 PostgreSQL 风格的许可证 | 专有 SaaS |
| 技术栈 | Go、Python docreader（gRPC）、Vue | Python、Next.js | 相同 | 自行组合：OpenFGA（Go）、Graphiti 和 Cognee（Python） | — |
| 数据模型和 Wiki | KB → 文档 → 分块；**Wiki 模式**：自动生成相互链接的 Markdown 页面（`summary`、`entity`、`concept`、`index`、`synthesis`、`comparison`）、文件夹、带修改者的版本（`pipeline`/`agent`/`user`/`revert`）、回滚 | 来自连接器的文档和分块；没有内置 Wiki。单独的 Agent Wiki 是 git 中的 Markdown，ELv2 | 相同 | 自有模型，节点和对象自行设计 | 空间 → 节点树；节点引用对象 `doc/sheet/bitable/file/folder` |
| 混合 RAG 和 GraphRAG | 向量 + 关键词，RRF 融合；重排序器；基于 Neo4j + APOC 的可选实体图 | 混合索引、agentic RAG、Deep Research | 相同 | Qdrant/pgvector + 自有 BM25/FTS；Graphiti 是情景和事实的时间图；Cognee 是按数据集的知识图谱 | 不是 RAG 系统 |
| 搜索引擎 | PostgreSQL（pgvector + ParadeDB `pg_search`，默认）、SQLite、Elasticsearch v7/v8、OpenSearch、**Qdrant**、Milvus、Weaviate、Apache Doris、Tencent VectorDB | Helm 中默认为 OpenSearch | 相同 | Qdrant 或 pgvector | — |
| 权限模型 | **工作空间 RBAC**（Owner/Admin/Contributor/Viewer）+ 资源所有权 + 在工作空间之间共享 KB 和智能体；**没有文档权限**；不同步源端权限 | 连接器创建者 + 所有人（公开连接器）；没有用户组 | 用户组、组权限、**从源端 Auto-sync 权限**、SCIM | 任意深度的 **ReBAC**（OpenFGA）；Cognee 提供数据集级 ACL；Graphiti 用 `group_id` 作为分区，参考服务器没有认证 | 空间成员身份 + 节点权限：阅读 / 编辑页面 / 编辑容器 |
| 智能体和机器人的权限 | 带允许 KB 列表的 scoped API keys；带自有令牌、KB 范围和工具白名单的 MCP endpoint；`read_only` / `confirm` / `auto_write` 模式 | MCP Server：以用户身份的 OAuth 或 PAT；“文档权限始终生效” | + 服务账号 | 智能体作为独立主体，以 `on_behalf_of` 方式行动；权限取交集 | 应用或机器人只有作为空间成员或文档协作者才能获得访问权 |
| 智能体：MCP、skills、沙箱 | ReAct 智能体、多智能体委派；MCP 客户端；**内置 MCP Server** `/mcp/<endpoint_id>`；来自 ClawHub/SkillHub/Git/ZIP 的 skills；Docker / E2B / CubeSandbox 沙箱 | 智能体、actions、MCP 集成、skills、沙箱 | 相同 | 没有开箱即用的 | 面向应用的 API |
| 可观测性和限制 | **通过 OTLP/HTTP 的 Langfuse**、工作空间审计日志、队列面板；`v0.9.3` 中有按智能体、KB 和任务的用量统计、费用告警和限制、停止工具调用循环 | 追踪到 Langfuse/Braintrust | + 费用限制、审计日志 | 通过网关接入 Langfuse；其余自建 | — |
| 连接器 | Feishu wiki / Feishu Drive / Lark、WeCom Drive（`v0.9.3`）、Confluence、GitLab、Tencent IMA、Notion、Yuque、DingTalk Docs、Seafile、RSS；文档中描述了 Nextcloud | 60 多个连接器（Confluence、GitLab、Notion、Google Drive、Jira、Slack 等） | + 带权限同步的连接器 | 自有同步器 | — |
| 认证 | 密码或 **OIDC**；文档中没有描述从 IdP 同步用户组 | 所有版本都有一个 SSO 提供商（OIDC/SAML） | 多个 SSO、SCIM | Keycloak + OpenFGA | — |
| Kubernetes 运维 | 仓库中的 Helm chart（`helm/`，chart 0.1.2，appVersion `v0.9.3`）、Docker Compose、Lite 二进制文件 | Helm、Docker Compose | 相同 | 每个组件单独部署 | — |
| 本地化 | 界面：zh-CN、zh-TW、en-US、ja-JP、ko-KR、**ru-RU**；仓库中的文档主要是中文 | 英文 | 相同 | — | 中文、英文 |

## 3. WeKnora v0.9.3

### 3.1. 它的优势

1. **同一个知识库上的三种模式：** 带引用的混合 RAG、带工具的 ReAct 智能体，以及**自我维护的 Wiki**。Wiki 生成带有来源链接（`SourceRefs`、`ChunkRefs`）的实体和概念页面，保存版本，并区分修改者：流水线、智能体、人或回滚。回滚会创建一个新版本，因此回滚本身也可以被回滚。历史按两个阈值清理：超过 50 个版本后删除自动生成的快照，超过 200 个后删除任意版本。`v0.9.3` 增加了从保存的计划恢复中断的 Wiki 构建的功能。
2. **可替换的搜索引擎。** 默认是带 pgvector 和 ParadeDB `pg_search`（BM25）的 PostgreSQL。支持 Qdrant、Milvus、Weaviate、Elasticsearch、OpenSearch、Doris、Tencent VectorDB、SQLite。对于没有 `pg_search` 的托管 PostgreSQL，文档直接建议把搜索移到 Qdrant。向量存储可以绑定到特定的 KB。
3. **智能体部分和集成。** 基于 Streamable HTTP 的内置 MCP Server：每个工作空间可以创建多个 endpoint，每个 endpoint 有自己的令牌（以 SHA-256 存储，可以轮换）、KB 范围、工具白名单（默认只读）和每分钟请求限制。MCP 客户端支持带动态注册和 PKCE 的 OAuth 2.0，令牌按每个 principal 分开存储。从 `v0.9.3` 起，可以把会话密钥或调用方属性通过请求头传递给受信任的 MCP 服务；授权由接收方负责。
4. **运维。** 通过 OpenTelemetry（OTLP/HTTP）追踪到 Langfuse、审计日志、队列面板。`v0.9.3` 增加了按智能体、KB 和定时任务统计模型用量、告警和限制、最多五个备用 chat 模型，以及停止重复失败调用或在没有新数据的情况下循环的智能体。强制执行限制和 failover 默认关闭。
5. **执行控制。** 三种模式：只读、修改前确认、自动写入。即使在自动模式下，破坏性操作也需要确认。执行权限不会扩大 KB 权限。

### 3.2. 限制

**访问权限。**

- 工作空间（tenant）定义资源和权限的范围。在工作空间内，Viewer 可以看到 KB 列表、文档、搜索和预览；Contributor 管理自己创建的资源；Admin 管理工作空间中的一切。只有 Owner 管理成员。
- 工作空间之间通过“组织”开放 KB 和智能体：最终权限等于共享权限与接收方工作空间在组织中的角色两者中的较小者，而在自己工作空间中角色为 Viewer 的用户不会获得写权限。
- **没有单个文档或 Wiki 页面级别的权限。** Wiki 路由在 KB 级别检查（`KBAccessRead` / `KBAccessWrite`）。
- **源端权限不会被带过来。** 对于 WeCom Drive，`v0.9.3` 的说明写道：导入的副本继承 KB 的权限，在源端撤销访问不会删除已经导入的副本。对于其他连接器，文档中没有描述 ACL 同步，按其访问模型也不应期待有这种同步。
- 内置 MCP Server 认证的是 **endpoint**，而不是最终用户：endpoint 的令牌可以打开为它配置的 KB。因此，如果这些 KB 中有并非所有人都能看的数据，就不能把这样的 endpoint 交给为不同访问级别的人工作的智能体。
- 有跨租户超级用户标志（`IsCrossTenantSuperuser`）和 `enable_rbac` 标志，后者在 `false` 模式下只写日志。上生产之前，应当确认 RBAC 已启用，并且超级用户列表为空或受到控制。

实际结论：在 WeKnora 中，隔离单位是 KB。可以按受众（团队、项目、访问级别）把知识分配到不同的 KB，但这是人工的纪律，而不是自动的权限同步。

**GraphRAG。** 实体图存储在 Neo4j 中，需要 APOC 插件。Neo4j Community Edition 采用 GPL-3.0 发布。Wiki 链接图是单独的功能，不需要 Neo4j。

**默认服务的许可证。** 默认数据库镜像是 `paradedb/paradedb`，而 [ParadeDB](https://github.com/paradedb/paradedb) 采用 **AGPL-3.0** 发布。它是独立的服务，不是 WeKnora 的一部分，但从许可证政策的角度应当考虑或替换它：业务数据放在普通 PostgreSQL 中，搜索放在 Qdrant（Apache-2.0）中。

**沙箱。** Docker 后端默认关闭。本地连接需要把 Docker socket 挂载进应用容器，这会让应用获得对宿主机 Docker 的控制权。脚本默认在沙箱内以 `root` 身份运行。对于 self-hosted，更合理的是兼容 E2B 的后端，或带出站流量策略的 CubeSandbox。

**本地化和生态。** 有俄文界面：目录 `frontend/src/i18n/locales/ru-RU`，以及 [CHANGELOG](https://github.com/Tencent/WeKnora/blob/v0.9.3/CHANGELOG.md) 中关于支持英文和俄文的记录。仓库中的文档（`website-docs/`）主要是中文。部分集成面向中国生态（WeChat、WeCom、QQBot、DingTalk、Yuque、Tencent IMA，以及腾讯、阿里、华为、火山引擎的云），但基础组件是中立的：OIDC、Ollama、OpenAI 兼容 API、S3/MinIO、Qdrant、OpenSearch。

### 3.3. WeKnora 自身的许可证

- `v0.9.3` 中的 [`LICENSE`](https://github.com/Tencent/WeKnora/blob/v0.9.3/LICENSE)：“WeKnora is licensed under the MIT except for the third-party components listed below”。清单中有 Apache-2.0（`longbridgeapp/opencc`）和 MIT（`anydoc`，由 Tencent 修改；`wails`）。
- `licenses/` 中有 Apache-2.0、MIT、BSD-3-Clause 和 **MPL-2.0**（`go-sql-driver/mysql`、`go-m1cpu`）的文本。MPL-2.0 是文件级的弱 copyleft，不影响内部使用。
- `THIRD_PARTY_NOTICES.md` 直接说明 `cedar-go` 的 GPL 代码**未被包含**：只使用了 OpenCC 的词典数据。
- 在 WeKnora 自身的许可证中没有发现 AGPL、BSL 和 SSPL。GitHub API 显示 `NOASSERTION`，只是因为文件以 Tencent 的声明开头，并包含第三方组件清单。
- 默认服务的许可证单独计算：ParadeDB（AGPL-3.0）和 Neo4j CE（GPL-3.0）。

## 4. Onyx CE 和 Agent Wiki

Onyx 仍然是强大的企业搜索：60 多个连接器、支持以用户身份 OAuth 的 MCP Server，所有版本都提供一个 SSO 提供商。但来自源端的文档权限、用户组、SCIM、审计和费用限制属于 Enterprise。

Onyx 团队单独的 [Agent Wiki](https://github.com/onyx-dot-app/agent-wiki) 在路径和文件夹的权限模型上很有意思，并把页面作为 Markdown 存储在 git 中。它采用 Elastic License 2.0 发布，因此不进入目标开源技术栈。仓库最后一次 push 是在 2026 年 8 月 27 日，文档标记为开发中。

## 5. Feishu (Lark) Wiki v2 的权限模型

来源：[Wiki 概述](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-overview)、[常见问题](https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-qa)、[空间列表](https://open.feishu.cn/document/server-docs/docs/wiki-v2/space/list)、[子节点列表](https://open.feishu.cn/document/server-docs/docs/wiki-v2/space-node/list)、[Wiki 搜索](https://open.feishu.cn/document/server-docs/docs/wiki-v2/search_wiki)、[larksuite/cli 中的 wiki token 路由](https://github.com/larksuite/cli/blob/HEAD/skills/lark-shared/references/lark-wiki-token-routing.md)。

### 模式 1. 树节点和内容对象是不同的实体（`node_token` ≠ `obj_token`）

- **空间**（`space_id`）是知识的容器。类型有：`team`（团队空间）、`my_library`（个人文档库）、`person`（旧版本，已停用）、`my_library_resigned`。
- **节点**（`node_token`）是层级中的元素。它引用真实的对象：`obj_token` + `obj_type`（`doc`、`sheet`、`bitable`、`file`、`folder`；在 Lark CLI 中还有 `docx`、`slides`、`mindnote`）。要读取或修改内容，需要用 `obj_token` 调用相应对象的 API。
- 已有文档可以嵌入到树中（`move_docs_to_wiki`），这是一个带 `task_id` 的异步操作。

**可以借鉴的：** 把结构（位置、层级、导航）与内容及其版本分开存储。对位置的权限和对内容的权限分别描述。

### 模式 2. 树上的三个权限级别

| 权限 | 允许什么 |
|---|---|
| 节点阅读权限 | 查看节点或文档；如果有编辑权限，则自动拥有阅读权限 |
| 容器编辑权限 | 编辑文档**并且**添加或删除子节点；空间管理员始终拥有该权限，且不能被移除 |
| 单页面编辑权限 | 编辑文档，**但没有**添加或删除子节点的权限 |

默认情况下，空间成员获得阅读权限；这可以在空间设置中更改。移动节点需要在源父节点和目标父节点上都有容器编辑权限（来自 [Get Wiki node information](https://open.larksuite.com/document/server-docs/docs/wiki-v2/space-node/get_node) 中对错误 131006 的说明）。

**可以借鉴的：** 可以给维护 Wiki 的智能体编辑页面文本的权限，而不给它修改结构的权限。这能减少错误命令或注入命令造成的损害。

### 模式 3. 应用和机器人默认零访问

- 只有空间成员才能访问该空间。
- 应用或机器人通过两种方式之一获得访问权：被添加为**空间成员或管理员**，或者被添加为**文档协作者**。对于部分访问，把应用添加为所需节点的协作者，它就获得该节点下文档的协作者权限。
- 除创建空间和 Wiki 搜索之外，所有 Wiki API 方法都允许 `tenant_access_token`（以应用身份），但应用本身必须事先由管理员授权。

**可以借鉴的：** 智能体是没有默认权限的独立主体。访问通过显式的关系授予，范围受限，并且可以撤销。

### 模式 4. 以用户身份搜索

- [Wiki 搜索](https://open.feishu.cn/document/server-docs/docs/wiki-v2/search_wiki)：`POST /open-apis/wiki/v2/nodes/search`，对凭据的要求是**只能使用 `user_access_token`**。用户只能找到自己可见的内容。
- 子节点列表会按权限过滤：在 `has_more = true` 时，某一页可能返回为空。

**可以借鉴的：** 回答某个人的智能体，在这个人的权限范围内搜索，而不是用服务账号。空的回答并不意味着没有数据，因此回答不应泄露受限文档的存在。

### 模式 5. 保留离职人员的知识（`my_library_resigned`）

在空间列表中，参数 `space_type=my_library_resigned` 返回离职人员的文档库。文档中的定义是：“离职文档库，离职成员的个人文档库，成员离职后将转移给指定成员管理”。

**可以借鉴的：** 员工离职是记忆模型的一部分。个人知识不会被删除，也不会自动变成共享，而是在保留权限的情况下移交给继任者。

## 6. 基于这些模式的 OpenFGA 模式

这是一个示意，没有在测试环境中验证。语法见 [OpenFGA 配置语言文档](https://openfga.dev/docs/configuration-language)。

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

该模式如何体现这些模式：

- `node` 和 `document` 分开，就像 `node_token` 和 `obj_token`（模式 1）；
- `container_editor` 和 `page_editor` 让智能体可以编辑文本，而没有修改树的权限（模式 2）；
- 在被显式加入 `viewer`、`page_editor`、`container_editor` 或文档协作者之前，`agent` 没有任何权限（模式 3）；
- 智能体的规则：决定等于智能体自身的 `can_view` **并且** 发起用户（`on_behalf_of`）的 `can_view`，也就是权限的交集（模式 4）。

通过 `parent` 的继承设定了沿树向下的权限级联。如果需要，OpenFGA 中的拒绝（deny）通过例外单独建模。Feishu Wiki 自身的继承规则在概述中没有明确描述，因此模式中的级联是一个设计决定，而不是对 Feishu 行为的复制。

## 7. 两种架构

### 方案 A. 快速试点：以 WeKnora 为核心

```
Users ──OIDC──> Keycloak
                         │
Agents / IDE ──MCP──> agentgateway ──> WeKnora MCP endpoints (one per audience)
                         │                     │
                      Langfuse <──OTLP──────── WeKnora app ──> PostgreSQL (business data)
                                               │         └──> Qdrant (search)  or ParadeDB
                                               └──> docreader, Redis, S3/MinIO
```

1. 在测试集群中用 Helm chart 部署 WeKnora `v0.9.3`，并固定镜像版本，而不是使用 `latest`。
2. 把 OIDC 接到 [Keycloak](https://www.keycloak.org/)。如果 IdP 的用户组无法映射到工作空间角色，成员关系就在 WeKnora 中手动或通过 API 维护。
3. 按受众设计 KB：一个 KB 对应一类受众。受限材料不放进对大范围工作空间开放的 KB。
4. 为智能体创建单独的 MCP endpoint：只有读取工具，只有所需的 KB，各自的请求限制。到模型和 MCP 的流量经过 [agentgateway](https://agentgateway.dev/)，追踪记录发送到 [Langfuse](https://langfuse.com/)。
5. 如果许可证政策排除 AGPL，数据使用普通 PostgreSQL，搜索使用 Qdrant。
6. 有选择地开启 Wiki 自动生成：它会增加模型调用次数。自动生成在俄文和英文上的质量，应当在同一组文档上检查。
7. 试点的退出标准：测试中没有受众之间的泄露（用户 A 在回答、引用或通过 MCP 时都不会得到用户 B 的 KB 片段）；俄文回答质量可接受；Langfuse 中能看到追踪记录；升级流程清楚（数据库迁移，数据库、文件和加密密钥的备份，这是 `v0.9.1` 说明中的要求）。

### 方案 B. 有严格文档权限的成熟系统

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

1. **OpenFGA 是访问决定的唯一节点。** 来自 Keycloak 的成员关系、空间和节点的结构、文档协作者和源端 ACL 都同步到这里。ACL 同步器是自建组件；它的成本和权限撤销的延迟是主要风险，值得在一两个来源上测量。
2. **Pre-filtering。** 允许的文档列表在排序之前传入 Qdrant 过滤器（payload）或 SQL 条件。在 top-k 之后做后过滤会导致结果不完整，并有通过摘要泄露的风险。对于非常大的列表，适合使用物化的访问表。
3. **这一方案中的 WeKnora** 仍然是解析、索引、Wiki 和智能体的引擎，但前提是它的搜索可以从外部限定在一个文档列表内。文档中没有找到内置的外部权限过滤器。如果没有，要么 WeKnora 中只放一类受众的数据（方案 A），要么在 Qdrant 或 pgvector 之上自行构建搜索。
4. **Graphiti 或 Cognee** 是智能体记忆层，而不是文档存储的替代品。Graphiti 提供时间边和情景；它的参考 MCP 和 REST 服务器被明确标记为没有认证，因此前面需要一个自建的、检查权限的服务。Cognee 在多用户模式下提供数据集级 ACL（针对用户、租户和角色的 read/write/delete/share，见 [ACL](https://docs.cognee.ai/core-concepts/multi-user-mode/permissions-system/acl) 和 [Permissions Setup](https://docs.cognee.ai/setup-configuration/permissions)），也就是比文档更粗的粒度；文档权限仍然留在 OpenFGA 中。Graphiti 需要图数据库：Neo4j（CE 为 GPL-3.0）、FalkorDB、Amazon Neptune 或嵌入式引擎。
5. 按模式 5 处理**离职**：个人记忆区域移交给继任者，智能体与发起人的关联被撤销，智能体的访问权限重新审查。

## 8. 由此得出什么

对于每个知识库只服务一类受众的试点，WeKnora `v0.9.3` 是最现成的开源方案：MIT、Helm、OIDC、Langfuse、俄文界面，以及系统自我维护的 Wiki。它不解决文档权限问题，这一点需要提前纳入 KB 的划分。

当权限必须细化到单个文档并跟随源系统时，访问决定被移到单独的一层。Feishu Wiki v2 模型为此提供了一套现成的规则，OpenFGA 可以表达这些规则，而搜索必须在返回结果之前应用它们。基于 Graphiti 或 Cognee 的智能体记忆作为单独的一层加在旁边，同样服从这些规则。

关于什么被称为智能体记忆以及有哪些相关方法，详见综述[《AI 智能体的记忆：我从哪里开始了解》](/ru/blog/agent-memory-overview/)（俄文）。

## 来源

- WeKnora：[仓库](https://github.com/Tencent/WeKnora)、[v0.9.3 版本](https://github.com/Tencent/WeKnora/releases/tag/v0.9.3)、[`LICENSE`](https://github.com/Tencent/WeKnora/blob/v0.9.3/LICENSE)、[CHANGELOG](https://github.com/Tencent/WeKnora/blob/v0.9.3/CHANGELOG.md)；仓库中的文档（`website-docs/`）：RBAC 和 OIDC、智能体权限、搜索引擎、知识图谱、Wiki、MCP、可观测性、skills 和沙箱、数据源。
- Onyx：[仓库](https://github.com/onyx-dot-app/onyx)、[Understanding Permissions](https://docs.onyx.app/admins/permissions/understanding_permissions)。
- Agent Wiki：[onyx-dot-app/agent-wiki](https://github.com/onyx-dot-app/agent-wiki)。
- OpenFGA：[仓库](https://github.com/openfga/openfga)、[配置语言](https://openfga.dev/docs/configuration-language)。
- Graphiti：[README](https://github.com/getzep/graphiti)。
- Cognee：[仓库](https://github.com/topoteretes/cognee)、[Permissions Setup](https://docs.cognee.ai/setup-configuration/permissions)、[ACL](https://docs.cognee.ai/core-concepts/multi-user-mode/permissions-system/acl)、[Tenants](https://docs.cognee.ai/core-concepts/multi-user-mode/permissions-system/tenants)。
- Feishu Wiki v2：见第 5 节中的链接。
- 许可证：[ParadeDB](https://github.com/paradedb/paradedb)（AGPL-3.0）、[Neo4j](https://github.com/neo4j/neo4j)（GPL-3.0）、[Qdrant](https://github.com/qdrant/qdrant)（Apache-2.0）。
