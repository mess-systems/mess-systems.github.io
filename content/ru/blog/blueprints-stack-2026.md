---
title: "Что нового в стеке blueprints на конец 2026 года"
date: 2026-12-25T00:00:00+03:00
weight: 28
description: "Обзорный технический срез на 25 декабря 2026 года: новые возможности agentgateway (MCP Skills, IR Chat Completions и Responses, response-phase guardrails на CEL) и что меняют на практике обновления MCP SDK, CubeSandbox, agent-sandbox, Keycloak, OpenBao, Langfuse, CloudNativePG, NetBird и других технологий из типовых архитектур mess.systems."
---

**Лид:** Я собрал срез релизов на 25 декабря 2026 года по технологиям, из которых собраны [типовые архитектуры mess.systems](https://github.com/mess-systems/blueprints). Главное для меня здесь [agentgateway](https://github.com/agentgateway/agentgateway): в декабре он научился отдавать агентам навыки через MCP, переводить запросы между Chat Completions и Responses API и проверять ответы модели правилами на CEL. Ниже разбираю, какие инженерные задачи в [`ai-enablement`](https://github.com/mess-systems/blueprints/blob/main/ai-enablement/README.ru.md) это закрывает, а потом прохожу по остальным слоям: песочницам и инференсу, безопасности и идентичности, наблюдаемости и данным, сети и хранению. Все типовые архитектуры пока в статусе черновика, поэтому речь о том, что стоит учесть в их следующих версиях.

## agentgateway: что появилось в декабре

В [`ai-enablement`](https://github.com/mess-systems/blueprints/blob/main/ai-enablement/README.ru.md) agentgateway указан в версии 1.7.0 и описан как одна OpenAI-совместимая точка ко всем моделям: виртуальные ключи, бюджеты, каталог цен, фильтры запросов, MCP с OAuth и трассировки OTLP. Через него же идут вызовы инструментов MCP в [`obs-mcp-readonly`](https://github.com/mess-systems/blueprints/blob/main/obs-mcp-readonly/README.ru.md), а токены и стоимость для проверок агентов берутся из LLM-шлюза в [`adlc-agent-evals`](https://github.com/mess-systems/blueprints/blob/main/adlc-agent-evals/README.ru.md). То есть шлюз уже стоит в центре нескольких типовых архитектур, и каждое его обновление расходится по ним.

Актуальная стабильная версия на дату среза: [agentgateway v1.8.1](https://agentgateway.dev/blog/2026-12-01-agentgateway-v1.8.1/) от 1 декабря 2026 года. 19 декабря вышла предварительная [v1.9.0-alpha.1](https://github.com/agentgateway/agentgateway/releases/tag/v1.9.0-alpha.1).

Что добавила v1.8.1:

- **MCP Skills через шлюз.** Агент обнаруживает и загружает навыки прямо через agentgateway.
- **Нативные эндпоинты [Bedrock](https://docs.aws.amazon.com/bedrock/)** для Anthropic и OpenAI, без конверсии в Converse.
- **Сжатие ответов.**
- **Decisions/SystemOne** для Gemini, Azure OpenAI и Copilot.
- **Компактные JSON CRD.** В 1.8.0 был баг CRD-чарта, который мешал GitOps-контроллеру [Flux](https://fluxcd.io/), поэтому обновляться стоит сразу на 1.8.1.

Что добавила v1.9.0-alpha.1:

- **Трансляция Chat Completions в Responses API через общее промежуточное представление (IR)**, и в буферизованном, и в потоковом режиме.
- **Метаданные guardrails, доступные в CEL на фазе ответа** (response-phase).
- **Политика retry для callouts.**
- **SNI для HTTPS в CEL-политиках.**
- **Соответствие `restricted` Pod Security Standard в Helm-чарте.**

Одна оговорка по версиям. В одном из отчётов среза response-phase guardrails на CEL, SNI и `restricted` Pod Security Standard отнесены к линейке 1.8.x, в другом к 1.9.0-alpha.1. Для практики это значит одно: перед тем как закладывать эти функции в конфигурацию, стоит свериться с release notes конкретной версии.

### MCP Skills: навыки агентов через одну точку

В [`ai-enablement`](https://github.com/mess-systems/blueprints/blob/main/ai-enablement/README.ru.md) навык в формате [Agent Skills](https://agentskills.io/specification) считается исполняемым содержимым: его описание попадает в контекст агента ещё до вызова. Сейчас навыки доставляются на устройства синхронизатором, который ставит только подписанный тег, и отдельно через Langfuse. Там же отмечено, что загрузку локального навыка клиент делает чтением файла, и шлюз видит только её следствие в промпте, а явное событие использования навыка дают навыки, выданные через Langfuse или MCP.

Поддержка [MCP Skills](https://modelcontextprotocol.io/extensions/skills/overview) в agentgateway v1.8.1 как раз про второй путь. Если агент находит и подгружает навыки через шлюз, выдача навыка становится сетевым запросом через ту же точку, где уже проверяются токены, права и бюджеты. На практике это даёт:

- один список навыков, который можно связать с группами и правами, вместо копий в каталогах каждого клиента;
- событие загрузки навыка в трассировках шлюза, то есть видимость, которой у локальных файлов нет;
- меньше самописной обвязки вокруг доставки навыков тем агентам, которые умеют работать с MCP.

Локальная доставка при этом никуда не девается: клиенты вроде [OpenCode](https://opencode.ai/), [Zed](https://zed.dev/), [JetBrains Air](https://www.jetbrains.com/air/) и [Cursor](https://cursor.com/) по-прежнему ищут навыки в `.agents/skills`. MCP Skills добавляет второй канал, который проходит через шлюз.

### IR Chat Completions и Responses: один протокол для клиентов

Клиенты агентов расходятся по API. Часть работает с Chat Completions, часть переходит на Responses API: например, в [Ollama v0.40.25](https://github.com/ollama/ollama/releases/tag/v0.40.26) улучшена буферизация reasoning в OpenAI Responses API, а [OpenCode v2.6.7](https://github.com/anomalyco/opencode/releases) добавил Persistent mode для моделей с Responses API.

В v1.9.0-alpha.1 agentgateway принимает запрос в формате Chat Completions и проксирует его на бэкенд с Responses API через общий IR, причём и для обычных, и для потоковых ответов. Для `ai-enablement` это значит, что клиенту не нужно знать, какой API понимает конкретный провайдер или своя модель. Адаптер между протоколами переезжает из каждого клиента и из самописных прослоек в шлюз, а маршруты, ключи и учёт остаются общими.

Пока это alpha, поэтому разумный порядок такой: проверить трансляцию на отдельном стенде на тех клиентах и моделях, которые реально используются, и только потом думать о ней как о части типовой конфигурации.

### Response-phase guardrails на CEL: проверка ответа, а не только запроса

Защита данных в `ai-enablement` сейчас описана в основном со стороны запроса: фильтр маскирования персональных данных и секретов вызывается шлюзом, внешние проверки модерации подключаются через вебхук, а для MCP есть правила проверки аргументов и результатов вызовов инструментов.

Метаданные guardrails в response-phase CEL позволяют писать правила на CEL уже по ответу модели и по тому, что вернули проверки. На практике это закрывает задачи, которые на стороне запроса не решаются: отреагировать на то, что модель вернула, в той же точке, где действуют остальные политики шлюза, без отдельного сервиса-посредника после модели. Вместе с retry-политикой для callouts и SNI для HTTPS в CEL-политиках это делает CEL-правила шлюза более полным местом для политик.

### Виртуальные ключи, бюджеты и BYOK

Виртуальные ключи и бюджеты не новинка декабря: они уже описаны в `ai-enablement` для agentgateway 1.7.0. Бюджет задаётся на виртуальный ключ, например `--budget 1000tokens/24h`, а для хранения ключей с бюджетом нужна база данных ([бюджеты на ключ](https://agentgateway.dev/docs/standalone/latest/documentation/llm/cost-controls/budget-limits/per-key/)). Над ними стоит предел [NetBird Agent Network](https://docs.netbird.io/agent-network/policies/limits) на группу и пользователя, а цены берутся из каталога цен шлюза в Git.

Декабрьские изменения усиливают именно эту роль шлюза как единой точки. Навыки приходят через него, разные протоколы сходятся в нём через IR, ответы проверяются его CEL-правилами. Чем больше проходит через шлюз, тем полнее учёт по виртуальным ключам и бюджетам: событие, которое раньше шло мимо, теперь тоже можно привязать к ключу. BYOK в этом срезе к новым функциям agentgateway не относится; в отчётах он встречается как модель оплаты, когда пользователь приносит свой ключ или свою модель.

### Что из этого брать в работу

- Стабильную линию обновлять до v1.8.1, минуя 1.8.0 из-за бага CRD для Flux.
- MCP Skills проверить на связке со своим каталогом навыков: какие клиенты умеют получать навыки через MCP и как это видно в трассировках.
- v1.9.0-alpha.1 смотреть на отдельном стенде ради IR Chat Completions и Responses и response-phase CEL, не в основной конфигурации.

## Агенты, песочницы и инференс

### MCP SDK v2 и FastMCP v4

Протокол MCP перешёл на новое поколение SDK. [Python SDK](https://github.com/modelcontextprotocol/python-sdk/releases) дошёл до v2.4.1 (21 декабря): ограниченное декодирование JSON, новый OAuth-клиент, Skills, extensions API и middleware. [TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk/releases/tag/v2.6.0) вышел в 2.6.0 (17 декабря), ветка 1.x продолжается версией 1.32.3; в 2.6.0 появились экспериментальные Events (SEP-3415), Tasks и Skills. [FastMCP](https://github.com/jlowin/fastmcp/releases) перешёл на мажорную 4.x, актуальная версия v4.2.11.

Для своих MCP-серверов это плановая миграция с мажорным разрывом. Отдельно стоит учесть изменение поведения: в TypeScript SDK 1.32.3 и 2.6.0 сжатые тела запросов на JSON- и OAuth-маршрутах `createMcpExpressApp` получают HTTP 415. Если перед MCP-сервером стоит прокси, который сжимает тела, это проявится сразу после обновления.

### CubeSandbox v0.9.1: breaking changes

[`ai-enablement`](https://github.com/mess-systems/blueprints/blob/main/ai-enablement/README.ru.md) описывает зоны выполнения кода агентов на microVM CubeSandbox 0.8.0. [CubeSandbox v0.9.1](https://github.com/TencentCloud/CubeSandbox/releases/tag/v0.9.1) от 23 декабря собрал 113 PR и принёс удаления, которые ломают совместимость:

- удалён `CubeS3lvol` (`backend=s3`): шаблоны, снапшоты и приостановленные песочницы на `s3` больше не восстанавливаются;
- удалён Terraform-деплоер Tencent Cloud, вместо него рекомендуется Helm;
- логи control plane по умолчанию идут в stdout/stderr, сбор в [Loki](https://grafana.com/oss/loki/) или [Elasticsearch](https://www.elastic.co/elasticsearch) стал opt-in;
- `xattr` на volumes выключен по умолчанию.

Из нового: обновлённый Cubestor с общими системными дисками шаблонов по кластеру, ускоренная сборка rootfs, глобальный egress denylist на уровне ноды и валидация DNS-резолвера, которая закрывает обход allowlist через DNS. Для типовой архитектуры это значит, что хранилище песочниц стоит сразу закладывать на Cubestor, [JuiceFS](https://juicefs.com/) или локальный XFS, а развёртывание на Helm. Глобальный egress denylist хорошо ложится на правило `ai-enablement` о закрытом исходящем трафике по умолчанию.

### agent-sandbox v1.0.15

[kubernetes-sigs/agent-sandbox v1.0.15](https://github.com/kubernetes-sigs/agent-sandbox/releases/tag/v1.0.15) добавил настраиваемые политики хранения PVC (`Delete` или `Retain`) для ресурса `Sandbox`. В отчётах также отмечены контроллер в пределах namespace, маршрутизация Service по UID песочницы и suspend/resume, появившийся в 1.0.12. В `ai-enablement` связка [gVisor](https://gvisor.dev/docs/) с agent-sandbox записана как кандидат на замену в кольце Assess, рядом с [OpenSandbox](https://github.com/opensandbox-group/OpenSandbox) и [Kata Containers](https://github.com/kata-containers/kata-containers). Для сравнения кандидатов на одном наборе проверок теперь есть более зрелая версия Kubernetes-нативного варианта.

### vLLM 0.36 и SGLang 1.0.1

Свои модели в `ai-enablement` запускаются на [vLLM](https://github.com/vllm-project/vllm/releases/tag/v0.36.0). [vLLM v0.36.0](https://github.com/vllm-project/vllm/releases/tag/v0.36.0) публикует релизные образы в Hugging Face container registry, получил Rust-фронтенд и `vllm-proto 0.7.0` (gRPC). Зеркало образов полезно там, где основной реестр доступен нестабильно: источник образов для GPU-узла можно выбрать заранее.

[SGLang v1.0.1](https://github.com/sgl-project/sglang/releases/tag/v1.0.1) от 22 декабря вышел вместе с мажорным v1.0.0; отдельно существует `sgl-router v0.1.0` от 18 ноября. В `ai-enablement` SGLang пока не указан, так что для типовой архитектуры это скорее кандидат на сравнение со vLLM для своих моделей, чем повод что-то менять.

### Подписанные навыки: NVIDIA и skills-registry

17 декабря NVIDIA представила [подписанные OCI-пакеты Agent Skills](https://decentralised.news/nvidia-signed-oci-agent-skill-packages): две подписи, одна на пакет и одна на payload, и черновик Agent Package Specification ([документация NVIDIA Skills](https://docs.nvidia.com/skills)).

В [`iam-crypto`](https://github.com/mess-systems/blueprints/blob/main/iam-crypto/README.ru.md) обычные файлы подписываются [Minisign 2](https://github.com/jedisct1/minisign/releases/tag/2.0.0), а для контейнеров и OCI остаётся [cosign](https://github.com/sigstore/cosign). Навыки в `ai-enablement` ставятся только с подписанного тега, проверенного `git verify-tag`. Подход NVIDIA подтверждает саму идею подписанной поставки навыков, а практический шаг здесь в том, чтобы сверить метаданные навыков в [skills-registry](https://github.com/mess-systems/skills-registry) с черновиком OCI Agent Package Spec. Выпуски навыков в `skills-registry` подписываются через Sigstore (Fulcio/Rekor) или своим ключом ECDSA P-256 (подпись проверяется `cosign verify-blob`) / Ed25519, а Minisign 2 в `iam-crypto` остаётся для обычных файлов релизов. Если навыки начнут распространяться как OCI-пакеты, для них подойдёт та же схема подписи, что и для контейнеров.

## Безопасность и идентичность

### Keycloak 26.8.4 и upstream ID-JAG

В `ai-enablement` Keycloak указан в версии 26.8.2. [CVE-2026-127227](https://www.tuskira.ai/advisories/cve-2026-127227) (захват учётной записи через identity brokering) затрагивает Keycloak до 26.8.2 при включённом внешнем IdP и Forgot Password, публичный эксплойт доступен примерно с 16 декабря. Исправлено в 26.8.3, актуальный релиз [Keycloak 26.8.4](https://www.keycloak.org/securing-apps/identity-assertion-jwt-authorization-grant) от 21 декабря. Это обновление стоит сделать первым.

Вторая новость: [ID-JAG](https://www.keycloak.org/securing-apps/identity-assertion-jwt-authorization-grant) теперь описан в официальной документации upstream Keycloak. Раньше для пилота приходилось опираться на сторонний экспериментальный образ `ceposta/keycloak:id-jag`, который к тому же может быть уязвим к той же CVE. Keycloak стоит почти во всех типовых архитектурах: [`net-mesh`](https://github.com/mess-systems/blueprints/blob/main/net-mesh/README.ru.md), [`data-sql-access`](https://github.com/mess-systems/blueprints/blob/main/data-sql-access/README.ru.md), [`obs-mcp-readonly`](https://github.com/mess-systems/blueprints/blob/main/obs-mcp-readonly/README.ru.md), [`iam-access-management`](https://github.com/mess-systems/blueprints/blob/main/iam-access-management/README.ru.md). Поэтому версию в них удобно поднять одним проходом, а делегирование между приложениями для агентов теперь можно описывать на официальной функции.

### OpenBao v2.7.4

[OpenBao v2.7.4](https://github.com/openbao/openbao/releases) от 17 декабря закрывает `GHSA-6746-jjxj-w8mv`: обход `allowed_parameters` и `denied_parameters` из-за отсутствия каноникализации параметров. В линейке [2.7](https://openbao.org/blog/release-v2-7-0/) от 5 октября появились горизонтальное масштабирование на PostgreSQL, ключи во внешнем HSM или KMS и постквантовый TLS.

OpenBao встречается почти в каждой типовой архитектуре и служит единым источником секретов и ключей в [`iam-crypto`](https://github.com/mess-systems/blueprints/blob/main/iam-crypto/README.ru.md). Там же отмечено, что TLS и сертификаты PKI на постквантовые алгоритмы пока не переведены, а постквантовые алгоритмы есть только в подписи. Quantum-Ready TLS в OpenBao 2.7 даёт для этого готовый вариант на стороне хранилища секретов. Внешний HSM или KMS и PostgreSQL HA снимают два типичных ограничения одиночного OpenBao: хранение мастер-ключа и доступность.

### OPA v1.23.3

[OPA v1.23.3](https://github.com/open-policy-agent/opa/releases/tag/v1.23.3) от 16 декабря содержит исправления безопасности в индексации правил, включая обход через обратный слэш в значении. В [`iam-access-management`](https://github.com/mess-systems/blueprints/blob/main/iam-access-management/README.ru.md) OPA указан для политик допуска и RBAC Kubernetes. Обновление здесь про безопасность, без новых функций для архитектуры.

### betterleaks v2.0.3

[betterleaks v2.0.3](https://github.com/betterleaks/betterleaks/releases) от 17 декабря позиционируется как сканер секретов следующего поколения: быстрее сканирует, умеет live-анализ прав (`-a`), отзыв токенов (`revoke`), сканирование контейнерных образов, потоковую маскировку логов (`redact --line-buffered`) и правила на `Expr`. [Gitleaks](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) при этом не выпускал релизов с 21 марта 2026 года.

Gitleaks стоит в [`adlc-app-pipeline`](https://github.com/mess-systems/blueprints/blob/main/adlc-app-pipeline/README.ru.md) и в `ai-enablement`. Для конвейера с агентами особенно интересна потоковая маскировка логов: вывод агента можно чистить на лету, до того как он попадёт в журнал. Рекомендация среза: перевести betterleaks из «Оценивать» в «Пробовать» и в закрытом CI запускать без `-a`.

## Наблюдаемость и данные

### Langfuse v4.105.0

[Langfuse v4.105.0](https://github.com/langfuse/langfuse/releases/tag/v4.105.0) вышел 24 декабря. В v4.104.0 от 23 декабря появились guardrails для вызовов MCP-инструментов, которые перехватывают секреты в аргументах и результатах, автообнаружение моделей OpenCode 2.0+ и тестирование code evaluators на целой сессии. В v4.103.0 добавлены экспорт audit logs организации в blob storage и контракты для session code evaluators.

В `ai-enablement` Langfuse указан в версии 4.88.0 и отвечает за трассировки, стоимость, промпты, навыки и оценку моделью-судьёй. MCP guardrails в Langfuse дополняют правила MCP на шлюзе: секреты в вызовах инструментов ловятся ещё и на стороне трассировок. Session evaluators позволяют оценивать не отдельный ответ, а всю сессию агента, что ближе к тому, как агент реально решает задачу. Для [`adlc-agent-evals`](https://github.com/mess-systems/blueprints/blob/main/adlc-agent-evals/README.ru.md) это ещё один источник оценок рядом с регрессионным гейтом в CI.

### OpenTelemetry Collector v0.167

В [OTel Collector contrib v0.167.0](https://newreleases.io/project/github/open-telemetry/opentelemetry-collector-releases/release/v0.167.0) transform processor достиг [версии v1](https://opentelemetry.io/blog/2026/transform-processor-v1/). Стабильный transform processor означает, что преобразование и вычищение телеметрии в коллекторе можно описывать без оглядки на нестабильный компонент. Для трассировок агентов, которые уходят в Langfuse по OTLP, это место, где можно централизованно убирать лишние атрибуты.

### CloudNativePG v1.31.0, резервные копии и PostgreSQL 19

[CloudNativePG v1.31.0](https://cloudnative-pg.io/releases/cloudnative-pg-1-31.0-released/) от 10 декабря стал первым минорным релизом в статусе CNCF Incubating. В нём поддержка PostgreSQL 19, нативный экспорт логов в [OpenTelemetry](https://opentelemetry.io/), изменение ресурсов Pod без пересоздания и failover/switchover на основе `Lease` основного экземпляра. При обновлении оператора все кластеры один раз проходят rolling update, это стоит заложить в окно работ. Ветка 1.30.x поддерживается до 10 марта 2027 года.

По резервным копиям: нативного клиентского шифрования пока нет в GA. Запрос [plugin-barman-cloud#911](https://github.com/cloudnative-pg/plugin-barman-cloud/issues/911) открыт, в [plugin-barman-cloud v0.16.0](https://github.com/cloudnative-pg/plugin-barman-cloud/releases) добавлено сжатие `zstd`. Параллельно развивается плагин [Klio](https://cloudnative-pg.io/klio/) с многоуровневым хранением, потоковой передачей WAL, дедупликацией и шифрованием резервных копий at rest и in transit. На горизонте Q1 2027 в CloudNativePG v1.32.0 удаляется встроенный `barmanObjectStore`, поэтому миграцию на plugin-barman-cloud стоит спланировать заранее. Для [`iam-crypto`](https://github.com/mess-systems/blueprints/blob/main/iam-crypto/README.ru.md), где резервные копии CloudNativePG описаны с шифрованием бакета, и для [`data-platform-stages`](https://github.com/mess-systems/blueprints/blob/main/data-platform-stages/README.ru.md) это вопрос выбора плагина резервного копирования.

[PostgreSQL 19](https://www.postgresql.org/about/news/postgresql-19-released-3449/) вышел 19 ноября 2026 года с поддержкой до ноября 2031 года: `REPACK (CONCURRENTLY)`, `pg_plan_advice`, read-your-writes на standby-репликах. Поддержка в CloudNativePG 1.31 делает переход на 19 плановым, а не отдельным проектом.

Рядом стоит [PgBouncer 1.26.2](https://github.com/pgbouncer/pgbouncer/releases) от 15 декабря с исправлением `CVE-2026-145678`.

## Сеть, инфраструктура и хранение

### NetBird v0.86.0: exit nodes как ресурс API

В [NetBird v0.86.0](https://newreleases.io/project/github/netbirdio/netbird/release/v0.86.0) от 24 декабря exit nodes стали самостоятельным ресурсом management API: ими можно управлять через политики доступа, у них есть HA из нескольких routing peers и флаг `auto_apply`. Важная деталь миграции: старые маршруты `0.0.0.0/0` автоматически не конвертируются.

В [`net-mesh`](https://github.com/mess-systems/blueprints/blob/main/net-mesh/README.ru.md) выходные узлы плоскости задаются группой `egress-<plane>` в OpenTofu, а в `ai-enablement` NetBird указан в версии 0.83.2. Переход на 0.86 даёт exit nodes как объект с политиками и отказоустойчивостью, но существующие маршруты придётся перенести в новый ресурс вручную. Раз NetBird в срезе использует плавающий тег `:latest`, это ещё и повод закрепить версию.

### ingress-nginx выведен из эксплуатации

[`ingress-nginx` выведен из эксплуатации](https://www.cncf.io/blog/2026/12/14/what-carries-over-from-nginx-to-gateway-api-and-what-comes-next/), а 14 декабря CNCF опубликовал руководство по миграции с NGINX Ingress на [Gateway API](https://gateway-api.sigs.k8s.io/). Сами типовые архитектуры ingress-nginx не используют, но Gateway API поддерживают [Cilium](https://cilium.io/), Traefik 3.8 и agentgateway, так что для новых кластеров вход через Gateway API становится вариантом по умолчанию.

### Traefik 3.8.3

[Traefik v3.8.3](https://github.com/traefik/traefik/releases) от 18 декабря отстоит от v3.3, указанной в реестре стека, на пять минорных версий. Traefik стоит внешним обратным прокси перед сервером NetBird в [`net-mesh`](https://github.com/mess-systems/blueprints/blob/main/net-mesh/README.ru.md) и перед MCP в [`obs-mcp-readonly`](https://github.com/mess-systems/blueprints/blob/main/obs-mcp-readonly/README.ru.md). Такой разрыв лучше закрывать по release notes каждой минорной версии, а не одним прыжком.

### RustFS 1.0 GA

[RustFS 1.0.0 GA](https://rustfs.com/blog/announcing-rustfs-1-0-0-ga/) вышел 16 сентября 2026 года: S3-совместимое хранилище на Rust под Apache-2.0, объявленное готовым к production. В [`iam-crypto`](https://github.com/mess-systems/blueprints/blob/main/iam-crypto/README.ru.md) RustFS хранит объекты с шифрованием на стороне сервера и ключами через transit OpenBao. Практический шаг: заменить плавающий тег `latest` на закреплённую версию 1.0.x.

## Что стоит обновить в типовых архитектурах

Если свести срез к действиям, получается такой список:

1. **Обновления безопасности:** Keycloak до 26.8.4, OpenBao до v2.7.4, OPA до v1.23.3, PgBouncer до 1.26.2.
2. **agentgateway:** стабильная линия до v1.8.1; MCP Skills проверить со своим каталогом навыков; v1.9.0-alpha.1 с IR и response-phase CEL смотреть на отдельном стенде.
3. **CubeSandbox v0.9.1:** учесть удаление `CubeS3lvol` и Terraform-деплоера, заложить Cubestor, JuiceFS или XFS и Helm.
4. **Планы миграции:** CloudNativePG на plugin-barman-cloud до v1.32.0, вход в кластер на Gateway API, MCP-серверы на SDK v2, NetBird exit nodes в новый ресурс API.
5. **Закрепить версии** там, где сейчас стоят `:latest`: NetBird, RustFS.

Общая картина декабря: функции, которые раньше приходилось собирать вокруг шлюза, реестра навыков и трассировок самостоятельно, всё чаще появляются в самих продуктах. Для типовых архитектур это повод пересмотреть, где остаётся самописная обвязка, и обновить версии и примеры конфигураций.
