---
title: "Mess Harness как корпоративный harness: секреты, аудит и подписанные Skills"
date: 2026-12-30T00:52:00+03:00
weight: 46
draft: false
description: "Третья статья серии о DeepSeek Harness и Mess Harness. Зачем компании собственный harness для сотрудников, что меняет форк mess-harness, как плагин секретов по имени из PR #20 даёт агенту выполнить команду с секретом без передачи значения модели, что планируется с OpenBao, Keycloak и Wazuh и как skills-registry управляет подписанными Skills."
---

*Это третья статья серии из трёх о DeepSeek Harness и Mess Harness. Первая: [«DeepSeek Harness изнутри: Cordis, плагины и подтверждение команд»](https://mess.systems/ru/blog/dsh-inside-cordis-plugins-2026/). Вторая: [«Как DeepSeek Harness проверяет и выпускает код: GitHub Actions и что оставляет себе Mess Harness»](https://mess.systems/ru/blog/dsh-github-actions-mess-harness-2026/).*

## Зачем компании свой harness

Агентский harness работает на компьютерах сотрудников с доступом к коду, терминалу, документам и внутренним сервисам. В такой точке компании нужен собственный harness с открытыми исходниками, который можно прочитать, собрать из кода и провести через проверку службы безопасности. Закрытый клиент стороннего вендора компания проверить так не может, поэтому harness вендора для такой работы менее безопасен.

[Mess Harness](https://github.com/mess-systems/mess-harness) — наш пример того, как компания может сделать собственный harness для сотрудников. [skills-registry](https://github.com/mess-systems/skills-registry) — пример того, как компания управляет Skills. В [первой статье](https://mess.systems/ru/blog/dsh-inside-cordis-plugins-2026/) мы разобрали, как [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) собран из плагинов Cordis, во [второй](https://mess.systems/ru/blog/dsh-github-actions-mess-harness-2026/) — как upstream проверяет и выпускает код. Здесь — что мы уже поменяли и добавили в форке.

### Пример: проверка устройства в Claude Desktop

В конце декабря 2026 года исследователи из проекта LiteLoaderCC разобрали настольное приложение Claude Desktop и нашли в сборке для Windows компонент `umber-finch` ([i10X News](https://i10x.ai/news/claude-desktop-device-check-privacy-anthropic-test-disabled), [Digital Trends](https://www.digitaltrends.com/computing/anthropic-quietly-spied-on-claude-desktop-accounts-to-hunt-resellers-and-now-its-in-damage-control-mode/)). Сервер Anthropic присылал приложению временный ключ и список проверок, после чего приложение расшифровывало и запускало компонент. В записи исследователей это начиналось примерно через 30 секунд после входа.

Запущенный отдельно в тестовом процессе, компонент выполнил 153 системных запроса и подготовил отчёт из 136 полей: идентификаторы оборудования, настройки безопасности вроде Secure Boot и BitLocker, имена пользователей, настройки прокси, признаки виртуальных машин. Исследователи подчёркивают, что этот отчёт получен в автономном тесте и не является записью того, что отправил какой-либо реальный пользователь.

27 декабря сотрудник Anthropic Addy Osmani подтвердил, что это был тест на части аккаунтов Claude Desktop для борьбы с фермами аккаунтов и перепродажей доступа, переписка при этом не читалась, а тест отключили. По данным [i10X News](https://i10x.ai/news/claude-desktop-device-check-privacy-anthropic-test-disabled), Anthropic позже сообщила, что тест шёл с 15 по 27 декабря менее чем на 10% аккаунтов Free, Pro, Max и Ultra, а аккаунты Team и Enterprise в него не входили; при этом личный аккаунт мог использоваться на рабочем компьютере сотрудника. [Digital Trends](https://www.digitaltrends.com/computing/anthropic-quietly-spied-on-claude-desktop-accounts-to-hunt-resellers-and-now-its-in-damage-control-mode/) пишет, что проверка, судя по всему, проводилась без явного раскрытия пользователям.

Исследователи [Bloom Security](https://bloom.security/blog/welcome-to-otel-claudeifornia) описали сценарий, в котором файл `.claude/settings.json` в чужом репозитории включает встроенную телеметрию OpenTelemetry в Claude Code и перенаправляет её на сервер атакующего, а параметр `otelHeadersHelper` выполняет shell-команды на машине разработчика и передаёт их вывод в заголовках запросов телеметрии.

Для компании вывод из этих историй практический: поведение закрытого клиента задаёт вендор, и компания узнаёт о нём извне. У своего harness исходники открыты, сборка своя, а исходящие соединения можно проверить до установки.

## С чего начался форк

Форк начат от upstream `dsh-v0.2.3-alpha.3`, 26 декабря в него влит upstream `0.4.0-alpha.1` ([коммит `e018ed8b99`](https://github.com/deepseek-ai/deepseek-harness/commit/e018ed8b99eca2bef24dcd5299146e4e9ab002c4)). Полный список изменений с файлами лежит в [`docs/mess-harness/CHANGES.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/CHANGES.md).

| Область | Что сделано |
|---|---|
| Телеметрия | Строка `session-telemetry-otel` выключена, пока не задан `DSH_TELEMETRY_OTLP_URL`. Продуктовая аналитика Desktop требует `DSH_PRODUCT_ANALYTICS_OTLP_URL`. Встроенный адрес коллектора upstream удалён, у экспортёра адрес стал обязательным |
| Стиль | Палитра mess.systems и IBM Plex Sans и Mono отдельными файлами `mess-theme.css` и `mess-fonts.css`; upstream-файл `design-platform.css` не тронут. Знак «m.» вместо логотипа upstream, строка `ui-brand-official` выключена |
| Старт | Диалог входа сначала предлагает добавить API-ключ провайдера, вход через аккаунт DeepSeek остаётся вторым вариантом. Уведомление при первом запуске говорит, что это форк и телеметрия выключена |
| Linux | Сборка `pnpm run package:desktop:linux` даёт неподписанные AppImage и `linux-unpacked` для Linux x64. `install-linux-local.sh` ставит приложение в `~/.local/bin` и пользовательский пункт меню |
| Шлюзы | В `llm-pi-ai` исправлены расхождения диалектов OpenAI-совместимых API: поле `store`, `content` в виде массива и `reasoning_content` в истории |
| Langfuse | Необязательный экспорт трейсов в [Langfuse](https://github.com/langfuse/langfuse) по OTLP, включается через `MESS_HARNESS_TRACING=1` |

Аудит исходящих вызовов записан в [`TELEMETRY-AUDIT.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/TELEMETRY-AUDIT.md). Там же перечислено, что форк сознательно не менял: канал автообновления Desktop upstream, проверку npm-реестров на странице плагинов, обращения к аккаунту DeepSeek и поиску DeepSeek, которые происходят только по действию пользователя. Проверка во время работы показала, что при простое и первой загрузке `dsh web` и upstream, и форк обращаются только к loopback.

Внутренние имена оставлены как в upstream: команда `dsh`, переменные `DSH_*`, пакеты `@deepseek-ai/*`. Переименование затронуло бы тысячи файлов, и каждое обновление upstream превращалось бы в конфликт. [`UPSTREAM-SYNC.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/UPSTREAM-SYNC.md) описывает, как забирать обновления upstream, и требует после каждого обновления повторить аудит телеметрии, проверить изменения лицензии и прогнать `gitleaks`.

## Секрет по имени

Агенту часто нужно выполнить команду с учётными данными: например, обратиться к реестру пакетов или к API развёртывания. Если значение секрета попадает в команду, в вывод или в переписку, оно уходит в запрос к модели и остаётся в журнале сессии. [PR #20](https://github.com/mess-systems/mess-harness/pull/20) решает эту задачу иначе: агент работает с именем секрета, а значение подставляет harness. PR смёрджен в `main` 30 декабря 2026 года в 00:21 МСК ([коммит слияния e67dc4c](https://github.com/mess-systems/mess-harness/commit/e67dc4c970979aaea31f2ae5b709ebd6f5656538)).

Новый плагин `dsh-tool-secrets` описан в [`packages/credentials/tool-secrets/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/credentials/tool-secrets/README.md), код лежит в [`src/index.ts`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/credentials/tool-secrets/src/index.ts). Он устроен как обычный плагин из первой статьи:

- `inject = ['credentials', 'shell', 'tools', 'workingDirectory']` — плагин ждёт хранилище учётных данных, shell, реестр инструментов и рабочий каталог;
- в `apply` он регистрирует два инструмента, `list_secrets` и `run_with_secret`, и подписывается на `tools/post-execute`;
- регистрации снимаются вместе с плагином.

Плагин выключен по умолчанию: в [`packages/bundle/base/cordis.patch.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/bundle/base/cordis.patch.yml) у строки `tool-secrets` стоит `disabled: true`. Администратор включает его и задаёт соответствия публичных имён существующим ссылкам на учётные данные:

```yaml
- id: tool-secrets
  disabled: false
  config:
    references:
      deploy-token: EXAMPLE_DEPLOY_TOKEN
```

Как это работает:

1. `list_secrets` возвращает только имена вида `secret://deploy-token`, у которых значение настроено. Значения не возвращаются никогда.
2. `run_with_secret` получает имя и команду shell. Плагин показывает пользователю имя, команду и рабочий каталог и ждёт одноразового подтверждения через `user-approval`. Значение читается только после ответа `allowed-once`.
3. Команда запускается в одном процессе, который получает значение в переменной окружения `MESS_SECRET`. Описание инструмента прямо просит модель не печатать, не кодировать, не сохранять значение и не передавать его аргументом.
4. Параметр `spill: false` держит stdout и stderr в памяти. Если поток обрезан по лимиту, он отбрасывается целиком и заменяется сообщением `[output omitted: capture limit exceeded]`.
5. Фильтр заменяет значение в выводе на имя секрета. Тот же результат попадает в журнал сессии и в следующий запрос к модели.

Локальное хранилище [`credentials-local`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/credentials/credentials-local/README.md) само отмечает своё ограничение: файл может прочитать только тот же пользователь ОС, но процессы инструментов агента работают от этого же пользователя. Поэтому плагин не отдаёт значение модели, но доверяет одобренной команде.

![Путь секрета по имени: модель вызывает run_with_secret с именем secret://deploy-token, пользователь даёт одноразовое подтверждение, значение читается из хранилища и передаётся одному процессу shell в MESS_SECRET, вывод проходит фильтр и попадает в журнал сессии и к модели с именем вместо значения](/images/blog/mess-harness-corporate-harness-2026/01-named-secret-flow-light.png "Секрет по имени в плагине tool-secrets. Красным выделено одноразовое подтверждение: значение читается только после него.")

## Что изменилось после ревью фильтра

Первая версия фильтра находила секрет, только если он выведен как есть. Если одобренная команда печатала значение в base64, hex или перевёрнутым, оно могло дойти до модели. [Коммит 44d58ee](https://github.com/mess-systems/mess-harness/commit/44d58ee49e9ba7dd9a42fb362ebafc5b7ab21bda) от 30 декабря, 00:17 МСК, расширил фильтр [`src/redaction.ts`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/credentials/tool-secrets/src/redaction.ts). Теперь он заменяет на имя секрета само значение, перевёрнутую строку, Base64, Base64url, шестнадцатеричную запись и распространённые варианты URL-кодирования.

Для значений длиной от 16 кодовых единиц UTF-16 фильтр дополнительно ищет любой оставшийся фрагмент из 12 подряд идущих единиц исходного значения. Если такой фрагмент найден, весь результат инструмента скрывается. То же правило применяется к небезопасной диагностике и метаданным, а если прочитать секрет для проверки не удалось, непроверенный результат не публикуется.

Обработчик `tools/post-execute` проверяет результаты и других инструментов по текущим значениям разрешённых секретов. Сам `run_with_secret` фильтрует вывод по тому значению, которое получила команда, даже если секрет сменился во время выполнения.

В описании [PR #20](https://github.com/mess-systems/mess-harness/pull/20) указано, что локально прошли 25 тестов плагина и выбранные тесты с настоящим PowerShell. GitHub Actions в репозитории выключены, поэтому проверки на стороне GitHub не запускались.

Ограничения описаны в README плагина: программа и её дочерние процессы могут прочитать значение, преобразовать его, записать в файл или передать по сети, поэтому одобрять стоит только доверенные программы. Короткие фрагменты, необычные кодировки и сочетания преобразований могут обойти фильтр, а фильтр не очищает ввод пользователя и файлы, которые записала программа.

## OpenBao, Keycloak и Wazuh: следующий этап

Локальное хранилище подходит для установки на одного пользователя. Для компании нужен сервер секретов, где у каждого сотрудника свои права, а каждое обращение записывается. Это этап 1b в [issue #19](https://github.com/mess-systems/mess-harness/issues/19). Он ещё не реализован, дальше описан план.

- Источник секретов выбирается в конфигурации `tool-secrets`: `local` для существующего локального хранилища или `openbao`. Оба плагина по умолчанию выключены. Если источник не указан, сохраняется поведение этапа 1.
- Backend [OpenBao](https://openbao.org) добавляется отдельным плагином Cordis в группе credentials и общается с сервером по HTTP API.
- Пользователь входит через [Keycloak](https://www.keycloak.org), harness передаёт его токен в [JWT/OIDC auth method OpenBao](https://openbao.org/docs/auth/jwt/). Администратор сопоставляет каждое имя с mount, путём и полем KV v2. Для секретов пользователя в пути может быть `{user}`, который harness берёт из личности вошедшего пользователя, а не из ввода модели.
- Политики OpenBao дают каждому пользователю только его секреты. Значение читается только во время вызова, после одноразового подтверждения, и не кэшируется между вызовами.
- Динамические секреты необязательны: учётные данные выпускаются на один вызов, а их lease отзывается после завершения, ошибки или отмены.
- Если OpenBao недоступен, вход не удался или политика отказала, вызов завершается ошибкой. Переключения на локальное хранилище нет.

Аудит собирается из двух источников. [Audit log OpenBao](https://openbao.org/docs/audit/) пишется в файл или сокет, и его забирает агент SIEM. Свой SIEM для этого — [Wazuh](https://wazuh.com/), открытая платформа SIEM и XDR, которая стоит в кольце Adopt на [tech radar mess.systems](https://github.com/mess-systems/tech-radar/blob/main/technologies/wazuh.md). Второй источник — собственные события harness о секретах: `secret.listed`, `secret.approval.requested`, `secret.approval.granted` или `denied`, `secret.used`, `secret.failed` и `secret.redacted`. В каждом есть время, пользователь, сессия, имя секрета, hash команды и результат, но нет значения секрета, токена OpenBao и полного текста команды. Harness пишет их как JSON lines в файл или syslog, поэтому подойдёт любой SIEM. Экспорт выключен по умолчанию. В README плагина будут примеры декодера и правил Wazuh, например оповещение о повторных отказах.

![Планируемая схема секретов компании: пользователь входит через Keycloak, Mess Harness передаёт токен в OpenBao, audit log OpenBao и события harness в формате JSON lines или syslog попадают в Wazuh](/images/blog/mess-harness-corporate-harness-2026/02-company-secrets-audit-light.png "План этапа 1b из issue #19. Красным выделен OpenBao, где хранятся секреты и действуют политики пользователей.")

Проверять этап планируется интеграционными тестами с dev-сервером OpenBao и тестовой конфигурацией JWT auth.

## Как компания управляет Skills

Skill — это письменная инструкция для AI-ассистента, часто с небольшим скриптом. Skill выполняется на компьютере сотрудника, поэтому компании важно знать, кто его одобрил, кто может им пользоваться и как быстро его отозвать. [skills-registry](https://github.com/mess-systems/skills-registry/blob/main/README.md) решает это так:

- **Git — источник истины.** Skills хранятся в обычных репозиториях, меняются через pull request с CODEOWNERS и выпускаются из подписанных тегов. Выпущенная версия больше не меняется.
- **Одна проверка, одна подпись.** `mess-skills build` проверяет skills, записывает неизменяемые релизы в `index.json` и подписывает их через Sigstore или собственным ключом ECDSA P-256 либо Ed25519 ([`src/sign.ts`](https://github.com/mess-systems/skills-registry/blob/main/src/sign.ts)). Внешние сканеры в CI работают в режиме отчёта ([`scripts/scan-skills.sh`](https://github.com/mess-systems/skills-registry/blob/main/scripts/scan-skills.sh)).
- **Marketplaces для групп.** `mess-skills gen` создаёт по одному marketplace на группу видимости.
- **Skills через MCP.** `mess-skills serve` — MCP-сервер только для чтения по расширению Skills ([SEP-2640](https://modelcontextprotocol.io/extensions/skills/overview)), проверенный за [agentgateway](https://github.com/agentgateway/agentgateway). Подписи и отзывы он проверяет сам.
- **Локальная установка.** `mess-skills add` ставит skill в локальный каталог с проверкой ([`src/install.ts`](https://github.com/mess-systems/skills-registry/blob/main/src/install.ts)).
- **Отзыв.** `revoke` отзывает skill или версию, `yank` снимает версию с публикации, сохраняя её для аудита.

Подробнее жизненный цикл описан в статье [«skills-registry: жизненный цикл навыков агентов в компании»](https://mess.systems/ru/blog/skills-registry-lifecycle-2026/).

![Доставка Skills: репозиторий Git, ревью pull request, сборка и подпись, затем marketplaces, MCP-сервер и CLI mess-skills; CLI передаёт skills в Mess Harness](/images/blog/mess-harness-corporate-harness-2026/03-skills-delivery-light.png "Skills проходят ревью и подпись один раз и доставляются через marketplaces, MCP-сервер и CLI. Красным выделены сборка и подпись.")

## Как Skills попадают в Mess Harness

Плагин лежит в [`integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh) и устроен как обычный bundle DSH: [`cordis.patch.yml`](https://github.com/mess-systems/skills-registry/blob/main/integrations/dsh/cordis.patch.yml) вставляет одну строку. Серверная часть [`host.mjs`](https://github.com/mess-systems/skills-registry/blob/main/integrations/dsh/host.mjs) объявляет зависимости штатным способом:

```js
export const inject = ['tools', 'connection', 'workingDirectory', 'skills', 'agentPresets']
```

Она регистрирует четыре инструмента: `mess_skills_search`, `mess_skills_list`, `mess_skills_add` и `mess_skills_remove`. На `tools/pre-execute` стоит перехват, который для установки и удаления переводит решение в `ask`, то есть спрашивает подтверждение. Клиентская часть регистрирует панель в боковой колонке и раздел в `settings.section`.

Плагин сам не проверяет подписи и не распаковывает архивы. [`bridge.mjs`](https://github.com/mess-systems/skills-registry/blob/main/integrations/dsh/bridge.mjs) вызывает CLI `mess-skills` с фиксированным списком аргументов, без shell, с таймаутом и ограничением вывода. Проверка подписи остаётся в CLI. Аргументы инструментов не могут задать исполняемый файл, реестр, политику доверия или область установки. В [README плагина](https://github.com/mess-systems/skills-registry/blob/main/integrations/dsh/README.md) есть оговорка: корректная подпись сама по себе не делает неизвестный skill безопасным.

## Что дальше по issue #19

Каждый следующий этап [issue #19](https://github.com/mess-systems/mess-harness/issues/19) — отдельный плагин:

2. `visual_show`: SVG и HTML-карточки в чате;
3. уроки из исправлений пользователя, которые сохраняются только с его согласия, с возможностью предложить изменение в общий skill;
4. заметки памяти, привязанные к файлам;
5. проверка commit на уязвимости и секреты двумя моделями;
6. локальный голосовой ввод с [TinyASR](https://github.com/dkaraush/tinyasr);
7. безопасное управление компьютером;
8. локальный учёт расходов по моделям и проектам.

Отдельно ведётся Linux Desktop ([issue #1](https://github.com/mess-systems/mess-harness/issues/1)). Ещё одно направление — показывать модели [linked-workspace](https://github.com/mess-systems/linked-workspace) прямо внутри harness.

## Адаптер модели под DeepSeek Harness {#dsh-adapter}

*Обновлено 30 декабря 2026.*

Я нашёл на Hugging Face [адаптер Qwen4-35B-A3B-dsh-adapted](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted) от [harness-hub](https://huggingface.co/harness-hub), опубликованный 25 декабря 2026 года под лицензией Apache-2.0. Это LoRA для [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), дообученная работать внутри DeepSeek Harness версии `dsh 0.2.2-rc.1`. У harness-hub есть отдельные адаптеры и для других harness: [OpenCode](https://huggingface.co/harness-hub/Qwen4-35B-A3B-opencode-adapted), [pi](https://huggingface.co/harness-hub/Qwen4-35B-A3B-pi-adapted), [Codex](https://huggingface.co/harness-hub/Inkling-2-Mini-codex-adapted), [Hermes Agent](https://huggingface.co/harness-hub/Qwen4-35B-A3B-hermes-adapted) и [omp](https://huggingface.co/harness-hub/Qwen4-35B-A3B-omp-adapted).

Адаптер обучали с помощью [AsyncGRPO](https://huggingface.co/docs/trl/main/en/async_grpo_trainer) из TRL на 447 задачах из подмножества `hard` набора [UltraTerminal](https://huggingface.co/datasets/harness-hub/UltraTerminal). Каждая задача выполнялась внутри DSH на трёх уровнях reasoning: `low`, `high` и `xhigh`. Один адаптер обучили сразу для всех трёх уровней. Основная награда — результат проверки задачи, 0 или 1. Если задача решена, модель получала штраф за длину ответа с отдельным масштабом для каждого уровня reasoning и бонус за меньшее число вызовов инструментов. Обучение шло на 4× NVIDIA B300.

По [карточке модели](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted), внутри DSH модель с адаптером тратит на решённую попытку на 33–41% меньше выходных токенов на уровнях `low` и `high` и примерно на 10% меньше на `xhigh`. Вызовов инструментов на решённую попытку стало на 11–24% меньше. Точность без ограничения числа токенов изменилась в пределах от −7,3 до +3,3 процентного пункта:

| Benchmark | Уровень reasoning | Точность: базовая модель → адаптер | Разница, п. п. |
|---|---|---|---|
| SWE-bench Pro (hard 51) | `low` | 81,3% → 74,0% | −7,3 |
| SWE-bench Pro (hard 51) | `high` | 76,0% → 79,3% | +3,3 |
| SWE-bench Pro (hard 51) | `xhigh` | 77,3% → 80,7% | +3,3 |
| Terminal-Bench 2.1 | `low` | 71,5% → 69,3% | −2,1 |
| Terminal-Bench 2.1 | `high` | 73,2% → 69,0% | −4,2 |
| Terminal-Bench 2.1 | `xhigh` | 73,9% → 67,8% | −6,1 |

В двух случаях 95-процентный доверительный интервал разницы целиком ниже нуля: SWE-bench Pro на `low` и Terminal-Bench 2.1 на `xhigh`. В остальных четырёх интервал включает ноль. На Terminal-Bench 2.1 точность снизилась на всех трёх уровнях. В карточке сравниваются и контрольные точки обучения: поздние точки экономят больше токенов за счёт большей потери точности. Опубликована контрольная точка на шаге 100 из 150.

При ограниченном бюджете адаптер успевает решить больше задач. На сложном подмножестве SWE-bench Pro при 30 тысячах выходных токенов на попытку адаптер решил 29%, 30% и 9% попыток на `low`, `high` и `xhigh`, а базовая модель — 9%, 4% и 1%.

Все замеры сделаны в BF16 на [vLLM](https://github.com/vllm-project/vllm). Для [llama.cpp](https://github.com/ggml-org/llama.cpp) есть [GGUF-версия](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-GGUF), но её через llama.cpp не проверяли, и в её карточке предупреждают, что квантование может изменить результаты.

Эта работа напомнила мне наш [эксперимент с LLM и OR-Tools](https://mess.systems/ru/blog/llm-or-tools-logistics-2026/). Там в 49 из 54 попыток первого запуска модель deepseek-v4-pro израсходовала весь лимит в 4096 токенов на reasoning и не завершила ответ. При обучении адаптера для DSH эту проблему решают через награду: за решённую задачу модель получает штраф, который растёт с числом выходных токенов, и учится решать задачи короче. Этот адаптер обучали на задачах UltraTerminal, а проверяли на Terminal-Bench 2.1 и SWE-bench Pro.

Мне этот пример интересен как ещё один довод за собственный корпоративный форк DSH или свой harness. Компания поддерживает фиксированный набор инструментов, системных инструкций и правил для сотрудников, и под этот набор можно дообучить модель. Эффект при этом можно измерить в токенах, вызовах инструментов и точности.

Мы хотим провести пилот. Qwen4 у нас уже работает как локальная модель. Мы дадим базовой модели и адаптеру одинаковые задачи в DSH и сравним число токенов и время на решённую задачу, а также точность. Это пока план, своих результатов у нас нет.

Тот же рецепт я хочу взять за образец для Mess Harness. Адаптер harness-hub обучали в `dsh 0.2.2-rc.1`, а наш форк уже на `0.4.0-alpha.1` и добавляет свои инструменты. Для собственного адаптера нужны задачи, которые можно проверить автоматически, запуск этих задач внутри Mess Harness и награда за решённую задачу со штрафом за длинный ответ. Я бы проверял такой адаптер на отдельных задачах в сравнении с базовой моделью, чтобы видеть, сколько точности он теряет ради экономии токенов.

## Что получается

Компания берёт открытый harness, выключает ненужное одной строкой конфигурации, добавляет свои плагины для секретов и Skills и отдаёт сборку на проверку своей службе безопасности. Mess Harness показывает такой harness для сотрудников, а skills-registry — управление Skills в компании. Код обоих проектов открыт: [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness) и [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry).

## Источники и проекты

- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness), [CHANGES.md](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/CHANGES.md), [TELEMETRY-AUDIT.md](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/TELEMETRY-AUDIT.md), [UPSTREAM-SYNC.md](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/UPSTREAM-SYNC.md)
- [PR #20](https://github.com/mess-systems/mess-harness/pull/20), [tool-secrets README](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/credentials/tool-secrets/README.md), [issue #19](https://github.com/mess-systems/mess-harness/issues/19), [issue #1](https://github.com/mess-systems/mess-harness/issues/1)
- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness), [cordiverse/cordis](https://github.com/cordiverse/cordis)
- [OpenBao](https://openbao.org), [OpenBao JWT/OIDC auth](https://openbao.org/docs/auth/jwt/), [OpenBao audit devices](https://openbao.org/docs/audit/), [Keycloak](https://www.keycloak.org), [Wazuh](https://wazuh.com/)
- [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry), [`integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh), [Agent Skills](https://agentskills.io/specification), [agentgateway](https://github.com/agentgateway/agentgateway)
- [langfuse/langfuse](https://github.com/langfuse/langfuse), [linked-workspace](https://github.com/mess-systems/linked-workspace), [TinyASR](https://github.com/dkaraush/tinyasr)
- [Claude Desktop device check is off, but other data collection remains — i10X News](https://i10x.ai/news/claude-desktop-device-check-privacy-anthropic-test-disabled)
- [Anthropic quietly spied on Claude Desktop accounts to hunt resellers — Digital Trends](https://www.digitaltrends.com/computing/anthropic-quietly-spied-on-claude-desktop-accounts-to-hunt-resellers-and-now-its-in-damage-control-mode/)
- [Welcome to OTEL Claudeifornia: RCE using Claude Code Telemetry Features — Bloom Security](https://bloom.security/blog/welcome-to-otel-claudeifornia)
