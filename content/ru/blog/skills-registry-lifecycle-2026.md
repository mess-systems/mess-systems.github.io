---
title: "skills-registry: жизненный цикл навыков агентов в компании"
date: 2026-12-25T03:00:00+03:00
weight: 29
draft: false
description: "Как устроен mess-systems/skills-registry: создание, ревью, сканирование, подписание, выпуск, доставка через маркетплейсы и MCP Skills за agentgateway, аудит, передача владельца и отзыв. Как компания берёт релиз v0.1.0, разворачивает реестр навыков и подключает клиентов."
---

**Лид:** Я хотел, чтобы другая компания могла взять [skills-registry](https://github.com/mess-systems/skills-registry), развернуть его у себя и вести через него весь жизненный цикл [Agent Skills](https://agentskills.io/specification): от предложения навыка до отзыва. Сам жизненный цикл в репозитории уже проходил целиком в `./demo.sh`, но готовой поставки не было: не было релиза, который можно закрепить, а примеры CI останавливались перед публикацией маркетплейсов. Теперь вышел [релиз v0.1.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0) с готовыми бинарниками `mess-skills`, появилась заготовка репозитория навыков компании и примеры CI, которые доводят выпуск до маркетплейсов. Ниже устройство, команды и то, что компания подключает сама.

## Зачем отдельный реестр

Навык — это папка с `SKILL.md` и, часто, скриптом. Его исполняет ассистент на компьютере сотрудника, поэтому у компании появляются три практических вопроса: кто одобрил этот навык, кто может его получить и как быстро его убрать.

Публичные каталоги вроде [skills.sh](https://skills.sh/) удобны, чтобы найти чужой навык. [Tessl](https://tessl.io/blog/skills-are-software-and-they-need-a-lifecycle-introducing-skills-on-tessl/) отдельно говорит о жизненном цикле навыков как о пакетах: сборка, оценка, распространение. [OWASP Agentic Skills Top 10](https://owasp.org/www-project-agentic-skills-top-10/) перечисляет риски вредоносных навыков и компрометации цепочки поставки. [skills-registry](https://github.com/mess-systems/skills-registry) закрывает внутреннюю сторону: навыки лежат в Git компании, проходят ревью как код, выпускаются подписанной неизменяемой версией и доходят до людей через маркетплейсы клиентов или через MCP.

Проект не заменяет маркетплейсы Claude Code и VS Code. Он наполняет их из одного проверенного источника. Лицензия кода — Apache-2.0. Текущий релиз — [v0.1.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0), реализация на TypeScript и [Bun](https://bun.sh). CLI называется `mess-skills`, а не `skills-registry`, чтобы не пересекаться с чужими пакетами этого имени.

## Жизненный цикл

| Этап | Что делает компания | Команды и файлы |
|---|---|---|
| Создание | Навык в `skills/<namespace>/<skill>/SKILL.md`, предложение через форму issue | [форма «Propose a skill»](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/.github/ISSUE_TEMPLATE/propose-skill.yml), `skills-policy.yaml` |
| Ревью | Pull request, CODEOWNERS по namespace, независимое одобрение | `mess-skills report`, `approvedBy` |
| Сканирование | Проверка спецификации, секретов и риска; внешние сканеры пока только отчётом | `mess-skills validate`, [gitleaks](https://github.com/gitleaks/gitleaks), [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector), [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) |
| Подписание | Подпись release spec | `mess-skills keygen`, `sign --key`, `sign --keyless`, `verify --trust trust.json` |
| Выпуск | Неизменяемая версия, индекс, каталог | `mess-skills build`, `tag-check`, `gen`, `catalog` |
| Доставка | Маркетплейсы по группам и MCP Skills | `gen`; `mess-skills serve` за [agentgateway](https://agentgateway.dev/) v1.8+ |
| Аудит | Журнал решений и журнал обращений | `registry/governance.jsonl`, `log-rebuild`, `audit.jsonl` |
| Смена владельца и отзыв | Передача владельца, pin, deprecate, revoke, yank | `ownerTransfer`, `pin`, `revoke`, `yank` |

### 1. Создание

Навык хранится как обычный [Agent Skills](https://agentskills.io/specification): каталог `skills/<namespace>/<skill>/` с обязательным `SKILL.md`. В примере репозитория у навыка есть `name`, `description`, лицензия и `metadata.version`, а рядом могут лежать `scripts/` и `references/`.

Владелец задаётся не внутри `SKILL.md`, а в политике. В [`skills-policy.yaml`](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/skills-policy.yaml) описаны группы и их `idpGroup`, владельцы namespace, аудитории навыка, статус и `approvedBy`. Предложить навык можно формой issue: короткое имя, что должен делать ассистент, аудитория и признаки риска (скрипты, сеть, секреты). Ревьюер переносит предложение в pull request.

### 2. Ревью и сканирование

Изменения идут через pull request. В примере [CODEOWNERS](https://github.com/mess-systems/skills-registry/blob/main/examples/skills-repo/CODEOWNERS) владельцы namespace смотрят свои навыки, а платформенная команда смотрит политику.

`mess-skills report` собирает отчёт по pull request: какие навыки меняются, кто должен одобрить, что записано в `approvedBy` и какие есть находки. К отчёту можно приложить внешний JSON сканера через `--scan-report`. В примерах workflow `report` вызывается на каждом pull request.

Выпуск активного или устаревшего навыка без `approvedBy` `build` отклоняет. Автор выпуска не может быть единственным одобрившим: нужно независимое одобрение.

`mess-skills validate` проверяет правила Agent Skills, сверяет навык с политикой, ищет секреты и относит навык к классу риска: `instruction-only`, `shell-execution`, `network-access`, `credential-access`.

В CI примера дополнительно стоят gitleaks и два внешних сканера в режиме отчёта: NVIDIA SkillSpector 2.14.0 с `--no-llm` и Cisco skill-scanner 2.3.3 без LLM-опций. Отчёты JSON и SARIF кладутся в артефакт `skill-scanner-reports`, сводка попадает в job summary. Находки job не роняют. [Snyk Agent Scan](https://github.com/snyk/agent-scan) в эти workflow не подключён.

### 3. Подписание

Подписывается `spec.json`, канонический JSON спецификации выпуска. Режимы:

- свой ключ ECDSA P-256, подпись `spec.json.sig` проверяется `cosign verify-blob`;
- свой ключ Ed25519;
- keyless [Sigstore](https://www.sigstore.dev/): Fulcio и Rekor, в GitHub Actions с `id-token: write`.

Это не Minisign. Minisign в skills-registry не используется.

`trust.json` перечисляет доверенные открытые ключи и keyless-идентичности. `gen`, `catalog` и `serve` берут только выпуски, чья подпись проходит эту политику.

Ограничение, которое стоит знать заранее: keyless-подпись реализована, но в тестах репозитория этот сценарий пропускается без OIDC-токена. Для Forgejo пример использует свой ключ: принимает ли публичный Fulcio OIDC-токены Forgejo Actions, в документации оставлено открытым.

Отдельно от этой схемы [NVIDIA](https://docs.nvidia.com/skills/signing-agent-skills) подписывает каталог навыка целиком через OpenSSF Model Signing (OMS), файлом `skill.oms.sig`. skills-registry подписывает спецификацию выпуска, в которой записаны SHA-256 архива и файлов, а не кладёт OMS-подпись внутрь папки навыка.

### 4. Выпуск

`mess-skills build` пишет детерминированный `skill.tar.gz`, `release.json`, `spec.json` и обновляет `registry/index.json`. Повторно выпустить ту же версию с другим содержимым нельзя: команда отказывается и просит поднять `metadata.version`.

В `index.json` есть `latest` и `latestBeta`. Предрелизы уходят в beta. Чтобы откатить `latest`, в политике у навыка ставят `pin` и `reason`; следующий build направляет `latest` на эту версию и пишет событие `pin`.

`mess-skills tag-check` проверяет тег вида `<namespace>/<skill>/v<semver>`. `build` сверяет такой тег, если ref похож на тег навыка и содержит `/`. Примеры CI для GitHub Actions, Forgejo Actions и GitLab CI запускают выпуск именно по таким тегам (`*/*/v*`), проверяют тег через `tag-check`, а пример GitHub Actions дополнительно проверяет подпись тега через `git verify-tag`.

`mess-skills gen` собирает по маркетплейсу на группу видимости: `.claude-plugin/marketplace.json` для Claude Code и `.github/plugin/marketplace.json` плюс `plugin.json` Agent Plugins 1.0 для VS Code и GitHub Copilot. `mess-skills catalog` собирает статический каталог с вкладками для руководителей и для инженеров, фильтрами и журналом решений.

### 5. Доставка

Локальный канал — сгенерированные маркетплейсы. В README каждого маркетплейса уже есть команды установки:

- Claude Code: `/plugin marketplace add <URL репозитория>`, затем `/plugin install <plugin>@<marketplace>`;
- VS Code с GitHub Copilot: репозиторий добавляется в `chat.plugins.marketplaces`;
- GitHub Copilot CLI: `copilot plugin marketplace add <URL репозитория>`.

Рядом `gen` кладёт административные заготовки: `extraKnownMarketplaces` и `strictKnownMarketplaces` для Claude Code и `chat.plugins.marketplaces` для VS Code. Клиенты вендоров подпись skills-registry не проверяют, поэтому писать в репозиторий маркетплейса должен только CI-бот.

Отдельного агента синхронизации на устройство в прототипе нет: в ограничениях `docs/usage.md` прямо сказано, что device sync не входит в прототип. Для закрытой сети есть другой механизм: `mess-skills export <namespace/skill>@<version> --out release.tar.gz` и `mess-skills import release.tar.gz`. Import сверяет digest архива и digest спецификации и отказывается принять другую версию с тем же номером. Подпись при этом проверяют следующие шаги `verify`, `gen` и `serve`.

Сетевой канал — MCP Skills, расширение [SEP-2640](https://modelcontextprotocol.io/seps/2640-skills-extension). `mess-skills serve` отдаёт `skills/list`, `skills/get` и `resources/read` с URI `skill://<namespace>/<skill>/...`, digest и `_meta` выпуска. Сервер не стартует без JWKS, проверяет JWT, на каждом запросе сверяет группы, проверяет подпись и перечитывает отзыв и `yanked` без перезапуска.

Перед ним ставится [agentgateway](https://agentgateway.dev/) v1.8.1. Готовый комплект лежит в [`examples/agentgateway/`](https://github.com/mess-systems/skills-registry/tree/main/examples/agentgateway): `agentgateway.yaml`, `Dockerfile`, `compose.yaml`. Шлюз проверяет токен, режет доступ правилами CEL `mcpAuthorization` по `jwt.groups`, `mcp.resource.target` и `mcp.resource.name` и пробрасывает тот же Bearer через `backendAuth.passthrough`. Подпись навыка шлюз не проверяет: это делает `mess-skills serve`. `mess-skills serve` отвечает на `tools/list` и `prompts/list` пустыми списками, поэтому на общем маршруте с серверами инструментов работает и стандартный `failureMode: failClosed`.

По [списку реализаций расширения](https://github.com/modelcontextprotocol/ext-skills/blob/main/docs/implementations.md) Skills over MCP в статусе beta есть у Claude Code (с v2.1.331), VS Code / GitHub Copilot и OpenCode. В `docs/usage.md` поддержка Claude Code и VS Code тоже названа beta. Как прописать URL agentgateway в Claude Code, VS Code / GitHub Copilot и OpenCode, описано в [`docs/clients.md`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/docs/clients.md). Проверять сервер можно командой `mess-skills probe`.

Маркетплейсы для Cursor и Codex в покрытии требований отмечены как ещё не сделанные.

### 6. Аудит

Решения о выпуске, подписи, pin, отзыве, yank, export и import пишутся в `registry/governance.jsonl` и показываются в каталоге. `mess-skills log-rebuild --repo . --registry registry --write` пересобирает этот журнал из истории git.

Обращения к MCP-серверу пишутся в `audit.jsonl`: кто пришёл, какие группы, какой метод, какой URI, digest и решение allow или deny. В `demo.sh` после прогона видно и разрешённые чтения, и отказы по аудитории, отзыву и отсутствию токена.

Трассы запросов через шлюз настраиваются в `agentgateway.yaml` блоком `frontendPolicies.tracing` на OTel Collector, дальше их можно отправить в Langfuse. Сам skills-registry OTLP не отправляет.

### 7. Передача владельца, отзыв и yank

Владелец навыка закреплён за предыдущим выпуском. Сменить его можно только явным блоком `ownerTransfer` в политике: `from`, `to`, `reason` и не меньше двух разных `approvedBy`.

Статусы: `active`, `deprecated` (ещё доставляется, но помечен), `archived`, `revoked`, `yanked`.

- `mess-skills revoke <namespace/skill> --reason "..."` снимает навык целиком через политику.
- `mess-skills revoke <namespace/skill> --version <v> --reason "..."` снимает одну версию.
- `mess-skills yank <namespace/skill>@<version> --reason "..."` помечает версию как yanked: из доставки она уходит, для аудита остаётся.

Отозванная или yanked-версия обратно в live не возвращается. MCP-сервер подхватывает изменение `index.json` без перезапуска. Маркетплейсы обновляются следующим `gen`, то есть следующим прогоном CI, а не в ту же секунду.

## Как развернуть у себя

Поставка закреплена релизом [v0.1.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.1.0). В нём лежат бинарники `mess-skills-linux-x64` и `mess-skills-linux-arm64` и файл `SHA256SUMS.txt`. Скрипт установки скачивает бинарник и сверяет контрольную сумму.

1. Посмотреть весь поток локально, без сети:

```sh
git clone https://github.com/mess-systems/skills-registry.git
cd skills-registry
git checkout v0.1.0
bun install
./demo.sh
bun test
```

На `v0.1.0` `./demo.sh` проходит целиком, `bun test` даёт 132 pass, 2 skip и 0 fail. Пропуски — проверка `cosign verify-blob` и keyless Sigstore: для них нужны `cosign` и OIDC-токен.

2. Взять заготовку репозитория навыков компании [`examples/company-starter/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/company-starter): пример навыка `example/hello`, `skills-policy.yaml`, `trust.json` и workflow. Более полный образец с несколькими namespace, CODEOWNERS и формой предложения лежит в [`examples/skills-repo/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/skills-repo).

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

Я прогнал эту последовательность на бинарнике из релиза: навык `example/hello@1.0.0` прошёл проверку, выпуск подписан и проверен, собраны маркетплейс и каталог.

3. Поставить workflow в репозиторий навыков:

- GitHub Actions, заготовка: [`examples/company-starter/.github/workflows/skills-ci.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/company-starter/.github/workflows/skills-ci.yml);
- GitHub Actions, полный пример: [`examples/skills-repo/.github/workflows/skills-release.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.github/workflows/skills-release.yml), keyless-подпись;
- Forgejo Actions: [`examples/skills-repo/.forgejo/workflows/skills-release.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.forgejo/workflows/skills-release.yml), подпись своим ключом из секрета;
- GitLab CI: [`examples/skills-repo/.gitlab-ci.yml`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/examples/skills-repo/.gitlab-ci.yml), подпись своим ключом, каталог публикуется через GitLab Pages.

Все примеры ставят `mess-skills` v0.1.0 из релиза и сверяют `SHA256SUMS.txt`. На pull request они запускают `validate`, `report` и сканеры в режиме отчёта. На теге `<namespace>/<skill>/v<semver>` они делают `tag-check`, `build`, `sign`, `verify`, `gen` и `catalog`, затем [`scripts/publish-generated.sh`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/scripts/publish-generated.sh) коммитит `registry/` и отправляет каждый маркетплейс в свой репозиторий. Каталог примеры GitHub Actions публикуют на GitHub Pages, GitLab CI кладёт его в артефакт GitLab Pages, а Forgejo Actions отправляет его в репозиторий из `CATALOG_GIT_URL`. Для этого компания создаёт репозитории маркетплейсов, задаёт секрет `MARKETPLACE_TOKEN` и включает Pages или задаёт `CATALOG_GIT_URL`.

4. Подключить свой identity provider. Для MCP нужны issuer, audience, JWKS и claim групп. Пример шлюза рассчитан на Keycloak, но сам Keycloak в compose не поднимается.

5. Поднять MCP-сервер за шлюзом из [`examples/agentgateway/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/agentgateway): положить `registry/` и `trust.json` в `examples/agentgateway/data/`, заменить placeholder в `agentgateway.yaml`, задать переменные OIDC и запустить `docker compose up`. В `compose.yaml` указан образ `ghcr.io/mess-systems/skills-registry:v0.1.0`. Этот образ собран и загружен в GHCR, но пока закрыт для анонимного скачивания, поэтому без входа в GHCR его pull не проходит. До открытия образа сервер собирается из [`Dockerfile`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/Dockerfile) в корне репозитория на теге `v0.1.0`:

```sh
git clone --branch v0.1.0 https://github.com/mess-systems/skills-registry.git
cd skills-registry
docker build -t ghcr.io/mess-systems/skills-registry:v0.1.0 .
cd examples/agentgateway
docker compose up
```

6. Проверить доступ и подключить клиентов:

```sh
mess-skills probe --url http://localhost:3000/skills/mcp --token "$TOKEN"
```

Настройки Claude Code, VS Code / GitHub Copilot и OpenCode для `/skills/mcp` и общего `/mcp`, а также команды подключения маркетплейсов собраны в [`docs/clients.md`](https://github.com/mess-systems/skills-registry/blob/v0.1.0/docs/clients.md).

Дальше компания раздаёт людям настройки клиентов и решает, блокировать ли pull request по находкам сканеров. Сейчас сканеры этого не делают.

## Что получает другая компания

Компания получает закреплённую версию v0.1.0 и весь жизненный цикл навыка: предложение, ревью с отчётом по pull request, проверку и сканирование, неизменяемый выпуск, подпись своим ключом или keyless Sigstore, маркетплейсы для Claude Code и VS Code / GitHub Copilot, каталог, MCP-сервер за agentgateway, аудит, передачу владельца, отзыв и yank. Заготовка [`examples/company-starter/`](https://github.com/mess-systems/skills-registry/tree/v0.1.0/examples/company-starter) и примеры CI для GitHub, Forgejo и GitLab доводят выпуск до маркетплейсов без дописывания workflow.

Со стороны компании остаются свои репозитории маркетплейсов, секрет для CI-бота, identity provider и решение, что делать с находками сканеров.
