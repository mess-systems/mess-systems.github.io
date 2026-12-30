---
title: "DeepSeek Harness изнутри: Cordis, плагины и подтверждение команд"
date: 2026-12-30T00:50:00+03:00
weight: 44
draft: false
description: "Первая статья серии о DeepSeek Harness и Mess Harness. Как устроен открытый DeepSeek Harness: плагинный фреймворк Cordis, контекст, сервисы, inject, обратимые эффекты, профили и патчи конфигурации, цикл агента, конвейер инструментов и одноразовое подтверждение команд."
---

*Это первая статья серии из трёх о DeepSeek Harness и Mess Harness. Вторая: [«Как DeepSeek Harness проверяет и выпускает код: GitHub Actions и что оставляет себе Mess Harness»](https://mess.systems/ru/blog/dsh-github-actions-mess-harness-2026/). Третья: [«Mess Harness как корпоративный harness: секреты, аудит и подписанные Skills»](https://mess.systems/ru/blog/mess-harness-corporate-harness-2026/).*

Мы решили сделать [Mess Harness](https://github.com/mess-systems/mess-harness) как пример корпоративного harness, который компания собирает для своих сотрудников и может проверить своей службой безопасности. За основу взяли [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (DSH), открытый agent harness от DeepSeek AI под лицензией MIT. Прежде чем что-то менять, мы прочитали код и документацию форка. Эта статья рассказывает, что мы там нашли.

## С чего началось: одна строка конфигурации

Первое изменение форка касается телеметрии. В базовом bundle есть строка `session-telemetry-otel`, которая в upstream отправляет журнал сессии на коллектор DeepSeek после явного отзыва пользователя. В форке у этой строки появилось одно поле, [`packages/bundle/base/cordis.patch.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/bundle/base/cordis.patch.yml):

```yaml
    - id: session-telemetry-otel
      name: '@deepseek-ai/dsh-session-telemetry-otel'
      disabled: !!js "!process.env.DSH_TELEMETRY_OTLP_URL"
```

Пока переменная `DSH_TELEMETRY_OTLP_URL` не задана, строка выключена. Чтобы понять, почему такое изменение умещается в одну строку, нужно разобраться, как DSH собирает приложение из плагинов. Сейчас в форке версия [`0.4.0-alpha.1`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/package.json). Это превью для разработчиков, и несовместимые изменения возможны.

## Что такое DeepSeek Harness

Описание репозитория DeepSeek Harness на GitHub короткое: «Everything is a Plugin». На [странице продукта](https://www.deepseek.com/en/harness/) DeepSeek описывает его как harness на архитектуре Cordis «всё является плагином», который запускается как desktop-приложение или как web-интерфейс из исходников.

Главная мысль архитектуры записана в [`docs/architecture.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/architecture.md): плагином является каждая часть продукта, включая адаптер модели, реестр инструментов, журнал сессии и сам цикл агента, поэтому каждую из них можно заменить из конфигурации. Привилегированного ядра, которое пришлось бы патчить, нет: DSH расширяют, подключая плагин рядом с остальными.

## Карта монорепозитория

DSH — монорепозиторий на pnpm 11.28.5. Основные каталоги:

- [`apps/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/apps) — точки запуска: `cli`, `web`, `desktop`, `desktop-host`, `desktop-publisher`, `plugin-market-generator`;
- [`packages/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages) — плагины, 442 пакета вида `packages/<group>/<pkg>`. Самые большие группы — `client` (82 пакета web-интерфейса) и `experimental` (80);
- [`vendor/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/vendor) — исходники [Cordis](https://github.com/cordiverse/cordis) и его базовых библиотек;
- [`python/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/python) — Python SDK, [`native/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/native) — нативные модули.

Пакеты называются `@deepseek-ai/dsh-<pkg>` и разложены по группам возможностей, как описано в [`packages/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/README.md). Desktop-приложение на Electron запускает внутренний Desktop Host, а тот вызывает общий CLI и web-приложение (раздел Desktop application в [`docs/architecture.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/architecture.md)).

![Карта репозитория DeepSeek Harness: vendor/cordis, packages/core, остальные группы packages и apps/cli, apps/web, apps/desktop](/images/blog/dsh-inside-cordis-plugins-2026/01-repository-map-light.png "Упрощённая карта репозитория: Cordis лежит в vendor/, основные плагины в packages/core, остальные плагины в группах packages/, а запускают всё apps/cli, apps/web и apps/desktop.")

## Cordis: контекст, сервисы и обратимые эффекты

[Cordis](https://github.com/cordiverse/cordis) — TypeScript-фреймворк плагинов с dependency injection, сервисами с областью видимости, очисткой ресурсов, привязанной к жизненному циклу, и загрузкой по конфигурации. Лицензия MIT, текущая версия в npm — `4.0.0-rc.16`, и README предупреждает, что API ещё не стабилен. DSH держит свою копию: в `vendor/cordis` лежит `@deepseek-ai/cordis` версии `4.2.2-alpha.3`, основанная на upstream `4.0.0-rc.12`, вместе с плагинами loader, include, group, hmr, timer и logger-console. В [`vendor/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/vendor/README.md) причина названа прямо: так harness полностью владеет своим слоем фреймворка, его можно проверить, пропатчить и закрепить. Там же ведётся журнал всех отличий встроенной копии от upstream Cordis.

У Cordis есть теоретическое описание: статья [«A Programming Paradigm for Spatiotemporal Composability»](https://arxiv.org/abs/2608.25512) на arXiv. В ней выделены два свойства динамической композиции. Temporal composability — возможность полностью отменить побочные эффекты компонента при его удалении. Spatial composability — возможность объявить зависимости между компонентами и реактивно ими управлять. Первое реализовано через обратимые эффекты, второе — через реактивные зависимости, и оба проходят через один контекст.

### Контекст и сервисы

Корневой объект — `Context` ([`vendor/cordis/src/context.ts`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/vendor/cordis/src/context.ts)). Это хранилище сервисов: сервис занимает стабильный ключ `ctx.<имя>`, например `ctx.tools`, `ctx.llm` или `ctx.sessions`, а другие плагины находят его по ключу, не импортируя конкретную реализацию. Контекст — это Proxy: чтение свойства проходит через поиск сервиса, а `extend()`, `isolate()` и `intercept()` создают дочерние контексты, не меняя родительский.

Плагин — это функция с необязательными полями `inject` и `apply(ctx)` или подкласс `Service` ([`vendor/cordis/src/service.ts`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/vendor/cordis/src/service.ts)). Вызов `ctx.plugin()` запускает плагин и возвращает `Fiber`, объект его жизненного цикла ([`vendor/cordis/src/fiber.ts`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/vendor/cordis/src/fiber.ts)). Сервис регистрируется в конструкторе через `super(ctx, 'имя')` и снимается автоматически вместе со своим fiber.

Короткий пример по мотивам README Cordis, с именами пакетов DSH:

```ts
import { Context, Service } from '@deepseek-ai/cordis'

declare module '@deepseek-ai/cordis' {
  interface Context {
    counter: Counter
  }
}

class Counter extends Service {
  value = 0
  constructor(ctx: Context) {
    super(ctx, 'counter')
  }
}

const greeter = Object.assign((ctx: Context) => {
  ctx.logger.info('counter = %d', ctx.counter.value)
}, { inject: ['counter'] })

const root = new Context()
await root.plugin(Counter)
await root.plugin(greeter)
```

### inject: порядок загрузки через зависимости

`inject` перечисляет сервисы, без которых плагин не может работать. Пока их нет, fiber стоит в состоянии `PENDING`. Когда нужные сервисы появляются, плагин загружается. Поэтому порядок запуска задаётся требованиями к сервисам, а не ручной последовательностью инициализации.

Внутри это сделано через epoch. Fiber собирает строку из идентификаторов реализаций всех сервисов, которые он запросил. Если хотя бы одного сервиса нет, epoch становится неактивной. Когда epoch меняется, fiber перезагружается или выгружается. Отсюда следует важное свойство: если сервис, от которого зависит плагин, исчез или был заменён, зависимые плагины выгружаются и при необходимости загружаются снова уже с новой реализацией.

Состояния fiber: `PENDING`, `LOADING`, `ACTIVE`, `FAILED`, `UNLOADING`, `DISPOSED`.

### Эффекты и dispose

Регистрация в Cordis — обратимый эффект. Обработчик события, сервис, раздел системного промпта, схема инструмента, адаптер модели — всё это ставится через `ctx.effect()` или `ctx.on()` и возвращает функцию очистки. Когда fiber выгружается, его функции очистки выполняются в порядке, обратном регистрации, и выгрузка ждёт асинхронные очистки. Эффект может вернуть одну функцию, промис или итератор функций, если шагов очистки несколько.

Для harness это практично. Плагин, который добавил инструмент и слушателя, при отключении не оставляет ни инструмента в реестре, ни слушателя в шине событий.

### Изоляция

`ctx.isolate(name, label)` создаёт дочерний контекст, в котором сервис `name` разрешается в отдельной области. Два вызова с одной меткой объединяют свои области. Так один и тот же ключ сервиса может означать разные реализации в разных частях дерева.

Поверх этого DSH добавляет свою библиотеку [`dsh-scope`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/core/scope/README.md): она даёт каждому агенту или группе свой набор регистраций с общим временем жизни. Дочерние области наследуют вклад предков, ближайшее определение имеет приоритет, а удаление области снимает всё, что ей принадлежит. У агента есть собственный `agent.ctx`, и регистрацию можно ограничить одним агентом. Так отдельному агенту или subagent можно дать свой набор инструментов.

### События

Сервисы объявляют события через declaration merging в TypeScript, в интерфейсе `Events`. Режим отправки — часть контракта события ([`docs/cordis-primer.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/cordis-primer.md)):

| Режим | Ожидается | Порядок | Возвращает значение |
|---|---|---|---|
| `emit` | нет | по порядку регистрации | нет |
| `waterfall` | нет | по порядку регистрации | да |
| `parallel` | да | все слушатели параллельно | нет |
| `serial` | да | по порядку регистрации | да |
| `bail` | нет | по порядку, до первого отказа | да |

`waterfall` работает как middleware: слушатель получает `next()` и либо передаёт управление дальше, либо завершает цепочку сам. Так устроены точки перехвата в цикле агента и в конвейере инструментов: `agent/pre-step`, `llm/stream`, `tools/pre-execute`, `tools/execute`, `tools/post-execute`. Плагин политики может не вызывать `next()` и сам принять решение, например отклонить вызов инструмента. Hook `agent/request` в [`docs/architecture.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/architecture.md) помечен как устаревший.

## Как из YAML получается запущенный агент

Запущенный `dsh` — это дерево плагинов, собранное при старте из упорядоченных слоёв ([`docs/architecture.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/architecture.md), раздел Profiles and bundles; [`packages/boot/app-boot/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/boot/app-boot/README.md)).

- **Профиль** — именованная композиция в домашнем каталоге harness. Он перечисляет bundles, хранит установленные внешние плагины и собственный `cordis.patch.yml` пользователя.
- **Bundle** — формат поставки строк конфигурации Cordis и кода, который они подключают. Всё, что вставляет bundle, можно переопределить слоями выше.

Базовый bundle `dsh-base` вставляет одним блоком 109 строк: адаптеры моделей, инструменты, хранение сессий, sandbox и политику подтверждений, настройки, учётные данные, телеметрию, навыки, MCP и цикл агента. В комментарии к [`packages/bundle/base/cordis.patch.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/bundle/base/cordis.patch.yml) сказано, что порядок строк не влияет на загрузку, потому что активация зависит от доступности сервисов, а группировка сделана для читателя. Патч заменяет `config` целевой строки целиком, а не сливает его, и при нескольких слоях для строки побеждает последняя запись. Выражения `!!js` вычисляются при загрузке, поэтому строку можно включать по условию. Так работает и строка телеметрии из начала статьи.

Итоговое дерево можно посмотреть командой:

```sh
dsh --profile web --dump-config
```

Любую строку из этого вывода можно заменить своим патчем. Часть настроек компании задаётся таким слоем конфигурации, а свои функции форк добавляет отдельными плагинами и правками исходников.

![Слои конфигурации профиля: bundle dsh-base, bundle режима приложения, установленные плагины и пользовательский патч собираются Cordis Loader в работающее дерево плагинов](/images/blog/dsh-inside-cordis-plugins-2026/02-profile-composition-light.png "Слои применяются по порядку, патч заменяет config строки целиком. Красным выделен пользовательский патч, которым форк выключает телеметрию.")

Плагин [`cordis-plugin-hmr`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/vendor/hmr/README.md) следит за исходниками, проходит по графу модулей Node, очищает кэш затронутых модулей и перезагружает только те плагины, которые зависят от изменённых файлов. Если изменилась зависимость уровня фреймворка, процесс перезапускается целиком. Перечитывается ли конфигурация профиля на лету, решает итоговая композиция YAML.

## Путь одного запроса

Цикл агента сам является плагином `agent-loop` ([`packages/core/agent-loop/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/core/agent-loop/README.md)). Он различает шаг и ход: шаг — один запрос к модели и вызванные им инструменты, ход — ноль или больше шагов. По ходу работы цикл проходит через события `turn/start`, `agent/pre-step`, `step/start`, `llm/stream`, `tools/pre-execute`, `tools/post-execute`, `agent/turn-stopping` и `turn/end`.

События делятся на три группы:

- **события сессии** — долговременные факты, которые дописываются в журнал и рассылаются через `session/event`;
- **события агента** (`agent/*`) — работа в процессе: входная очередь, шаг, запрос, проверка;
- **события возможностей** (`fs/*`, `tools/*`, `telemetry/*`) — политика и адаптеры на стыке подсистем.

Журнал сессии append-only. Из него восстанавливается история для модели, и по нему же сессию можно воспроизвести. В документации это правило записано так: «Model-visible means logged» — каждый запрос к модели должен восстанавливаться из журнала. Для трассировки это удобная точка подключения: достаточно слушать `session/event`.

Многие возможности DSH устроены как capability seam: интерфейс (Service Definition), провайдер (Service Provider) и потребитель (Consumer), обычно инструмент для модели ([`docs/capability-seams.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/capability-seams.md)). Поэтому замена одного провайдера меняет поведение всех потребителей. Например, если провайдеры файловой системы и процессов указывают на удалённую sandbox, вместе с ними туда переезжают Bash, PTY и LSP.

## Инструменты, sandbox и подтверждение команд

Вызов инструмента проходит через общий конвейер, описанный в [`docs/tool-execution-pipeline.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/tool-execution-pipeline.md) и [`packages/core/tools/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/core/tools/README.md). Упрощённо порядок такой:

1. Вызов записывается в журнал сессии как `tool/call` до выполнения.
2. Событие `tools/pre-execute` возвращает `allow`, `deny` или `ask`.
3. Если решение `ask`, сервис подтверждений показывает пользователю одноразовый запрос.
4. Зарегистрированные guards могут отклонить вызов.
5. Событие `tools/execute` оборачивает выполнение: таймауты, повторы, метрики.
6. Выполняется тело инструмента.
7. Событие `tools/post-execute` может принять, заблокировать или заменить результат.
8. Итог записывается в журнал как `tool/result` и уходит модели.

![Путь вызова инструмента: вызов модели, tools/pre-execute с решениями allow, ask и deny, одноразовое подтверждение пользователем, guards, tools/execute, tools/post-execute и журнал сессии](/images/blog/dsh-inside-cordis-plugins-2026/03-tool-call-approval-light.png "Упрощённая схема по docs/tool-execution-pipeline.md. Красным выделено одноразовое подтверждение пользователем.")

Подтверждениями занимается [`user-approval`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/interaction/user-approval/README.md). Политика `ask` отправляет каждый запрос тому, кто на него отвечает, человеку или машине. Политика `never` отклоняет запрос без вопроса. Если ответить некому или ответ не получен, результат `unavailable`, и действие отклоняется. Подтверждение действует только на этот запрос. Каждый запрос и его исход записываются в журнал аудита сессии.

Процессы ограничивает [sandbox](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/sandbox/README.md) с тремя режимами: `read-only`, `workspace-write` и `danger-full-access`. На примере shell, [`tool-bash`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/shell/tool-bash/README.md) и [`bash-sandbox`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/shell/bash-sandbox/README.md): если sandbox запретила операцию с файлом, модель может один раз повторить ту же команду с `sandbox_permissions` (самый узкий более широкий режим) и `justification`, и пользователь увидит запрос на подтверждение. Отклонённое расширение прав окончательно для этой команды. Как добавить свой инструмент, описано в [`docs/cookbook/adding-a-tool.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/cookbook/adding-a-tool.md).

Для компании здесь важно, что подтверждения и ограничения — это плагины и события `waterfall` в конвейере. Свои правила можно подключить слушателем, не переписывая цикл агента.

## Модели, навыки, MCP и интерфейс

- **Модели.** Сервис `ctx.llm` задаёт общий словарь сообщений и потоков. Адаптер [`llm-pi-ai`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/llm/llm-pi-ai/README.md) направляет запросы к провайдерам из каталогов pi-ai, к OpenAI-совместимым шлюзам и к своим серверам. Маршрут можно описать конфигурацией без изменения кода.
- **Навыки.** Реестр `ctx.skills` объединяет каталоги от разных провайдеров. Провайдер [`skill-filesystem`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/skill/skill-filesystem/README.md) ищет навыки в каталогах проекта и пользователя и следит за изменениями. Модель видит короткий каталог и загружает полный текст навыка через инструмент `skill`.
- **MCP.** [`mcp-client`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/mcp/README.md) подключает один MCP-сервер, а менеджер управляет набором серверов из настроек.
- **Интерфейс.** Web-клиент тоже собран из плагинов. Точки расширения — типизированные слоты React: плагин регистрирует компонент и не импортирует компоненты других плагинов. Список панелей боковой колонки — слот `sidebar.panellist` ([`ui-sidebar`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/client/ui-sidebar/README.md)). Группа [`packages/extensions`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/extensions/README.md) даёт агенту средства для работы с плагинами во время сессии.

У этой архитектуры есть и цена. DSH и Cordis — превью, API Cordis не стабилен, и между версиями меняются точки расширения. Например, в 0.4 слот настроек плагина `settings.plugin.item` заменён на `settings.section`, это отмечено в [README плагина skills-registry для DSH](https://github.com/mess-systems/skills-registry/blob/main/integrations/dsh/README.md). Форк, который хочет оставаться обновляемым, держит свои изменения небольшими и переносит доработки в плагины.

## Дообучение модели под DSH

*Обновлено 30 декабря 2026.*

Провайдера модели в DSH можно заменить конфигурацией, а саму модель можно дообучить под DSH. [harness-hub выпустил LoRA для Qwen4-35B-A3B](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted): модель обучалась внутри `dsh 0.2.2-rc.1`, получала награду за решённую задачу и штраф за длинный ответ. Мы хотим провести пилот и сравнить этот адаптер с базовой Qwen4, которая уже работает у нас локально. Результаты из карточки, включая снижение точности в двух режимах, и план пилота описаны в разделе [«Адаптер модели под DeepSeek Harness»](https://mess.systems/ru/blog/mess-harness-corporate-harness-2026/#dsh-adapter) третьей статьи.

## Что из этого следует

Вернёмся к строке телеметрии. Одно поле `disabled` с выражением `!!js` выключает отправку журнала сессии, пока её явно не включат. Так получилось потому, что телеметрия в DSH — такая же строка конфигурации плагина, как инструменты или адаптер модели. Через плагины и патчи компания может выключить ненужное, заменить провайдера, добавить свои инструменты и поставить свои правила подтверждения в конвейер инструментов.

В следующей статье — [как DeepSeek Harness проверяет и выпускает код](https://mess.systems/ru/blog/dsh-github-actions-mess-harness-2026/): 44 workflow GitHub Actions в форке и что из них оставляет себе Mess Harness.

## Источники и проекты

- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness), [README.md](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/README.md)
- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness), [страница DeepSeek Harness](https://www.deepseek.com/en/harness/)
- [Архитектура DSH](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/architecture.md), [Cordis primer](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/cordis-primer.md), [Tool Execution Pipeline](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/tool-execution-pipeline.md), [Capability seams](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/capability-seams.md)
- [cordiverse/cordis](https://github.com/cordiverse/cordis), [vendor/README.md](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/vendor/README.md), [A Programming Paradigm for Spatiotemporal Composability](https://arxiv.org/abs/2608.25512)
- [user-approval](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/interaction/user-approval/README.md), [sandbox](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/packages/sandbox/README.md)
