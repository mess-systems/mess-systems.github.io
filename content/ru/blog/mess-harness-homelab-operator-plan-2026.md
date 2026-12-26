---
title: "Mess Harness как оператор Enterprise Homelab: план пилота"
date: 2026-12-26T13:57:00+03:00
weight: 35
description: "План пилота: Mess Harness как оператор Enterprise Homelab с навыками. Приватный реестр навыков в Forgejo с подписью Ed25519 и ключом в OpenBao, mess-skills serve за agentgateway, плагин из внутреннего npm-реестра NORA, модель homelab в linked-workspace, дежурный Automation task в режиме Read Only и трейсы в Langfuse как будущие датасеты для оценки моделей."
---

После [сквозной связки Mess Harness, подписанных навыков и WeKnora](https://mess.systems/ru/blog/mess-harness-skills-weknora-stack-2026/) я решил попробовать [Mess Harness](https://github.com/mess-systems/mess-harness) в деле посерьёзнее: сделать из него оператора своего Enterprise Homelab. Идея простая. Рутинные проверки и изменения в homelab описываются навыками, навыки лежат в git как исполняемые ранбуки, агент выполняет их по шагам, а человек сохраняет контроль над тем, что агенту разрешено. Всё, что агент делает, пишется в [Langfuse](https://github.com/langfuse/langfuse), и эти трейсы потом можно превратить в датасеты для оценки моделей на реальных задачах homelab.

Цель двойная: автоматизировать рутину homelab, не теряя контроля, и потом поделиться опытом с homelab-community. Ниже план пилота, первые шаги, которые уже сделаны, грабли, которые уже попались, и то, что ещё не решено. Это план, а не отчёт о результатах.

![Архитектура пилота: приватный реестр homelab-skills в Forgejo, CI с проверками и подписью, релизы, mess-skills serve, agentgateway, клиенты Mess Harness, OpenCode и Codex, плагин из NORA, linked-workspace и Langfuse](/images/blog/mess-harness-homelab-operator-plan-2026/01-pilot-architecture-light.png "Навыки из приватного homelab-skills в Forgejo проходят CI, подписываются ключом из OpenBao и отдаются через mess-skills serve и agentgateway клиентам. Плагин mess-skills-dsh ставится из NORA, linked-workspace подключён к Mess Harness по stdio, трейсы уходят в Langfuse по OTLP.")

## Из чего состоит пилот

В пилоте три роли у трёх частей:

- **Навыки** — исполняемые ранбуки в git. Навык описывает, что проверить или как сделать изменение, и проходит тот же путь, что код: PR, проверки, ревью, подписанный релиз.
- **Automation tasks** — дежурный. Задача по расписанию запускает навык проверки и собирает сводку.
- **Langfuse** — память пилота. Трейсы каждой сессии хранят, что делал агент, и позже становятся датасетами для оценки моделей.

[Mess Harness](https://github.com/mess-systems/mess-harness) — форк [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) (DSH). В прошлой заметке он уже получил Linux-клиент, плагин подписанного каталога навыков и трассировку в Langfuse, поэтому для пилота почти ничего не нужно начинать с нуля.

## Навыки на двух уровнях

Навыки homelab будут жить в двух местах.

Первый уровень — приватный репозиторий `homelab-skills` в self-hosted [Forgejo](https://forgejo.org/). Формат навыка и жизненный цикл взяты из [skills-registry](https://github.com/mess-systems/skills-registry), про который я писал в заметке [«skills-registry: жизненный цикл навыков агентов в компании»](https://mess.systems/ru/blog/skills-registry-lifecycle-2026/):

```text
PR
 → mess-skills validate
 → gitleaks + сканеры (NVIDIA SkillSpector, Cisco skill-scanner), режим отчёта
 → ревью по CODEOWNERS
 → тег <ns>/<skill>/v<semver>
 → build
 → sign (Ed25519, ключ в OpenBao; keyless Sigstore позже)
 → verify по trust.json
```

Подпись Ed25519 делается ключом, который хранится в [OpenBao](https://github.com/openbao/openbao). Keyless-подпись через [Sigstore](https://github.com/sigstore/sigstore) оставлена на потом. [gitleaks](https://github.com/gitleaks/gitleaks), [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) и [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) на старте работают в режиме отчёта: они пишут находки, но не блокируют релиз.

Отдаёт навыки свой `mess-skills serve`: MCP-сервер только для чтения по расширению Skills ([SEP-2640](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2640)), с методами `skills/list`, `skills/get` и `resources/read` для URI `skill://`. Он стоит за [agentgateway](https://github.com/agentgateway/agentgateway), который проверяет JWT и применяет `mcpAuthorization`. Клиенты — Mess Harness, [OpenCode](https://github.com/anomalyco/opencode) и [Codex](https://github.com/openai/codex) — читают каталог по MCP.

Для шлюза здесь важны детали из статьи [«MCP tasks and skills through agentgateway: routing and authorization»](https://agentgateway.dev/blog/2026-12-04-agentgateway-mcp-tasks-skills/):

- agentgateway поддерживает MCP Skills начиная с `v1.8.0`;
- `skills/list` собирает навыки со всех целевых серверов в один список;
- если целевых серверов больше одного, URI переписываются в вид `skill://<target>/<path>`, чтобы следующий запрос ушёл на нужный сервер;
- правило `mcpAuthorization` для навыка должно учитывать целевой сервер через поле `mcp.resource.target`: в проверке `mcp.resource.name` содержит URI самого сервера, а не `skill://<target>/...`, который видит клиент;
- если рядом стоят серверы только с навыками и серверы с инструментами, сервер без инструментов может ответить на `tools/list` ошибкой «method not found», и при `failureMode: failClosed` по умолчанию падает весь список. Тогда нужен `failureMode: failOpen`. У этого режима есть цена: он скрывает и сервер, который действительно недоступен.

Второй уровень — публичный [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry). Туда пойдут только обезличенные навыки: адреса и имена хостов вынесены в переменные вида `${HOMELAB_*}`, а конкретные значения остаются в homelab.

## Плагины через NORA

Плагины агента в homelab ставятся через внутренний npm-реестр [NORA](https://github.com/getnora-io/nora). NORA хранит опубликованные версии неизменяемыми и умеет курировать поставки: allowlist, blocklist, карантин новых версий, внутренние пространства имён. Для плагинов агента это удобно: клиент ставит то, что прошло через внутренний реестр, а не произвольный пакет извне.

Это уже сделано: `@mess-systems/mess-skills-dsh@0.1.0-homelab.2` публикуется в NORA, и Mess Harness ставит плагин оттуда. По пути попался урок: DSH регистрирует плагин по имени пакета, поэтому первая сборка, опубликованная под прежним идентификатором, не подошла, и пакет получил имя `@mess-systems/mess-skills-dsh`. У неизменяемости есть обратная сторона: опубликованную версию нельзя перезаписать (реестр отвечает 409), так что ошибка в номере версии навсегда оставляет в реестре лишний пакет. Отсюда правило: номер версии выставляет CI, а не человек руками. Обычные токены NORA, которые выдаёт её API, ограничиваются только ролью (read, write или admin), без привязки к пакету. Ограничение по пространству имён есть через OIDC (`namespace_scope`), но OIDC в homelab пока не используется.

Если плагин когда-нибудь пойдёт в upstream, это имя нужно согласовать с публичным `integrations/dsh/package.json` в skills-registry.

## linked-workspace как модель homelab

Третья часть — модель самого homelab в [linked-workspace](https://github.com/mess-systems/linked-workspace). Команда `mess-arch ingest` с адаптерами `compose` и `k8s` собирает состояние из файлов Compose и манифестов [k3s](https://github.com/k3s-io/k3s) в модель `.archjson`, которая хранится в git:

```bash
mess-arch ingest --adapter compose --input compose.yaml --out proposal.json
mess-arch ingest --adapter k8s --input manifests.yaml --out proposal.json
mess-arch mcp --workspace <каталог>
```

`mess-arch mcp` поднимает MCP-сервер linked-workspace по stdio, и Mess Harness подключается к нему как к локальному MCP-серверу. Модель агент сам не переписывает: ingest и действия агента создают предложения, которые принимает человек, а инструмент `impact_analysis` показывает, чего коснётся изменение.

Поверх этого планируется навык, который собирает весь сценарий: сбор состояния, план изменения, согласование, внедрение, обновление модели.

## Дежурный: Automation task в Read Only

Дежурный устроен так. В фоне работает `dsh --profile web` как пользовательский unit systemd. Каждый день в 08:00 Automation task в сессии с режимом Read Only запускает навык `homelab-health-digest`. Навык проверяет:

- сроки сертификатов;
- свободное место на дисках;
- ошибки файловых систем;
- состояние k3s;
- статус OpenBao;
- здоровье шлюза и Langfuse;
- свежесть бэкапов.

На выходе сводка, где каждая проверка помечена OK, WARN или FAIL, и список действий.

Read Only выбран сознательно. Automation task не получает отдельных прав: он наследует пресет прав сессии, в которой запущен, а в DSH есть три пресета: `read-only`, `workspace-write` и `danger-full-access`. В Read Only попытка записи просто отклоняется, поэтому утренняя проверка ничего не может изменить. На Linux песочница DSH использует bubblewrap, а если его нет — Landlock.

Есть ограничение, которое важно для дежурного: задачи расписания выполняются, только пока работает Host. Поэтому фоновый `dsh --profile web` под systemd и нужен: окно desktop-клиента для этого держать открытым не требуется, но сам процесс Host должен работать.

## Второй навык: agentgateway-add-model

Первый навык только читает. Второй, `agentgateway-add-model`, добавляет модель в конфигурацию шлюза и поэтому пишет. Для него правило другое: изменение попадает только в отдельную ветку, и применяется оно после подтверждения человеком.

## Langfuse: от трейсов к датасетам

Трейсы Mess Harness в Langfuse по OTLP уже работают, в виде дерева `Mess Harness → Turn → Chat completion`, как описано в [прошлой заметке](https://mess.systems/ru/blog/mess-harness-skills-weknora-stack-2026/). Следующий шаг — добавлять к трейсам теги: workspace, навык и тип задачи. По этим тегам потом можно собрать датасеты и оценивать модели на реальных задачах homelab, а не на синтетических примерах.

## Первая контрибьюция: Referrers API в NORA

Пока разбирался, где хранить подписанные релизы навыков, нашёлся пробел, который мешает не только мне. В homelab стоит NORA 1.4.4, и Docker/OCI там выключен, потому что образы живут в Harbor, так что на практике OCI в NORA я ещё не проверял. Но в её [документации](https://getnora.dev/registries/docker/) и в [`COMPAT.md`](https://github.com/getnora-io/nora/blob/main/COMPAT.md) прямо написано, что OCI 1.1 Referrers API не реализован. Через Referrers API [cosign](https://github.com/sigstore/cosign) и [notation](https://github.com/notaryproject/notation) прикрепляют к артефакту подписи, SBOM и аттестации, а [ORAS](https://github.com/oras-project/oras) и другие клиенты их находят. Когда реестр API не поддерживает, спецификация предлагает клиентам запасной путь: они сами ведут тег `sha256-<digest>` со списком вложений. Локальная проверка на NORA 1.4.15 показала, что этот путь работает: ORAS в обычном режиме находит вложение, cosign подписывает артефакт и проверяет подпись. Не работает другое. Клиент, которому нужен именно Referrers API, получает ошибку, а манифест с `subject`, записанный напрямую без обновления тега, другие клиенты не видят.

Что уже есть в текущем коде NORA на `main`: манифесты хранятся как есть, поэтому поле `subject` сохраняется, а сборщик мусора не удаляет артефакты, которые ссылаются на сохранённый манифест через `subject` ([#1079](https://github.com/getnora-io/nora/pull/1079)). Чего нет: маршрута `GET /v2/<name>/referrers/<digest>` и заголовка `OCI-Subject` в ответе на загрузку манифеста. Отдельного issue или PR про Referrers API в трекере нет, а в [роадмапе](https://github.com/getnora-io/nora/blob/main/ROADMAP.md) рядом стоит проверка подписей cosign при скачивании из upstream.

План такой:

1. Воспроизвести пробел локально: `oras attach`, `cosign sign` и `oras discover` против NORA в разных режимах клиента. Это уже сделано, результат описан выше.
2. Открыть design issue: открыто, [#1424](https://github.com/getnora-io/nora/issues/1424). [CONTRIBUTING](https://github.com/getnora-io/nora/blob/main/CONTRIBUTING.md) просит обсуждать крупные фичи до PR. Отдельный вопрос для обсуждения: как при включении API подхватить вложения, которые клиенты уже записали через запасной тег.
3. Первый PR: Referrers API для hosted-репозиториев, фильтр `artifactType`, заголовок `OCI-Subject` и тесты на cosign и ORAS.
4. Второй PR: referrers для pull-through репозиториев, когда будет понятно, как отличить полный ответ от неполного кэша, не ломая текущее поведение, когда upstream недоступен. Запасной тег при этом остаётся заботой клиентов.
5. Позже и отдельно: источник `oci://` в skills-registry, чтобы `mess-skills serve` брал подписанные навыки из любого OCI-реестра: NORA, Harbor или GHCR.

## Порядок работ

| Шаг | Что делаем | Состояние |
|---|---|---|
| 1 | Приватный реестр `homelab-skills` и `mess-skills serve` за agentgateway, развёртывание через [Ansible](https://github.com/ansible/ansible) | отдано coding-агенту |
| 2 | Первый навык `homelab-health-digest` и Automation task дежурного | отдано coding-агенту |
| 3 | linked-workspace как модель homelab | в плане |
| 4 | Навык `agentgateway-add-model` | в плане |
| 5 | Теги workspace, навыка и типа задачи в Langfuse | в плане |
| 6 | Первый обезличенный навык в публичный каталог | в плане |
| 7 | Referrers API в NORA: design issue, затем PR | design issue открыто ([#1424](https://github.com/getnora-io/nora/issues/1424)) |

Шаги 1 и 2 отданы coding-агенту на автономную работу с правилами: развёртывать только из git, хранить секреты только в OpenBao, ничего не удалять командами destroy, в конце открыть один PR.

## Грабли, которые уже попались

Пока Mess Harness подключался к homelab, нашлось несколько несовместимостей:

- строгие OpenAI-совместимые провайдеры, например Mistral 5, отвергают поля `store` и `reasoning_content` в истории сообщений, а `content` в виде массива нужно нормализовать в строку. Разбор этих трёх случаев есть в [прошлой заметке](https://mess.systems/ru/blog/mess-harness-skills-weknora-stack-2026/);
- reasoning-модели тратят маленький `max_tokens` на скрытые рассуждения и возвращают пустой ответ. Помогает лимит `16384`;
- Linux-клиенту для внутренних HTTPS-сервисов с сертификатами собственного PKI нужен системный CA-бандл;
- OpenCode при подключении к удалённому MCP-серверу требует `oauth: false`, если сервер не использует OAuth.

## Что ещё не решено

- Где хранить подписанные релизы навыков как OCI-артефакты: в NORA или в [Harbor](https://github.com/goharbor/harbor). По [документации NORA](https://getnora.dev/registries/docker/) (на декабрь 2026) она умеет OCI Distribution, но не реализует OCI 1.1 Referrers API, через который cosign и notation прикрепляют к артефакту подписи и SBOM; подписи при этом находятся через запасной тег на стороне клиента. Читать релизы из OCI-реестра `mess-skills serve` пока тоже не умеет.
- Когда переходить на keyless-подпись вместо ключа Ed25519 в OpenBao.
- Когда переводить сканеры из режима отчёта в блокирующий режим.
- Как проверять утечки внутренних адресов. Встроенный сканер `mess-skills` ловит секреты и ключи, но не внутренние IP-адреса, а для обезличенных навыков в публичном каталоге такая проверка нужна.

Первые два шага уже в работе у coding-агента. Когда приватный реестр, `mess-skills serve` за шлюзом и утренний `homelab-health-digest` заработают, об этом будет отдельная запись.

## Источники и проекты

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
- [Mess Harness на Linux, подписанные навыки и WeKnora: сквозная связка за один день](https://mess.systems/ru/blog/mess-harness-skills-weknora-stack-2026/)
- [skills-registry: жизненный цикл навыков агентов в компании](https://mess.systems/ru/blog/skills-registry-lifecycle-2026/)
