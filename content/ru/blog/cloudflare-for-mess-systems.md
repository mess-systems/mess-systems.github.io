---
title: "Что из сервисов Cloudflare полезно mess.systems"
date: 2026-12-06T14:08:00+03:00
weight: 21
description: "Техническая заметка: какие сервисы Cloudflare имеют смысл для mess.systems, сколько они стоят, и как выложить linked-workspace как демо. Факты и лимиты сверены 06.12.2026."
---

# Что из сервисов Cloudflare полезно mess.systems

**Лид:** Техническая заметка, чтобы зафиксировать, какие сервисы Cloudflare имеют смысл для mess.systems, сколько они стоят и как выложить linked-workspace как демо. Основной сайт остаётся на Hugo и GitHub Pages. Ниже каталог сервисов, расчёт стоимости контейнерного демо, решения от 06.12.2026 (Workers Paid, адрес демо, потолок расходов) и что ещё стоит решить до запуска.

Дата: 06.12.2026 (MSK, UTC+3). Версии, даты, цены и лимиты сверены с официальными страницами 06.12.2026. Где подтвердить не удалось, стоит **«непроверено»** со ссылкой. Это не юридическая и не финансовая консультация.

Как читать. Каждый факт про лимит или цену дан со ссылкой на официальную страницу. Слова «Free» и «Paid» означают планы Workers Free и Workers Paid (Paid стоит от 5 долларов США в месяц), если не сказано иное. Цитаты из документации даны в моём пересказе. Расчёты стоимости мои, формулы показаны. Оценки трудоёмкости мои и помечены «оценка».

## 1. Коротко

**Пять главных рекомендаций простыми словами.**

1. **Демо linked-workspace делать на `demo.mess.systems`, вариант C.** Один контейнер на сессию, внутренний агент выключен, вход через Turnstile. Потолок в коде воркера: не больше 3 одновременных сессий, простой 3 минуты, предел сессии 20 минут, лимит стартов с одного адреса, месячный бюджет контейнер-минут. Диск контейнера сбрасывается сам, это готовый «сброс демо». План Workers Paid (5 долларов в месяц) подключён 06.12.2026. Потолок расходов: 5 долларов в месяц сверх подписки; как его держать, в разделе 2.
2. **Поставить на основной сайт Cloudflare Web Analytics.** Бесплатно, работает и на сайте, который не проксируется через Cloudflare (в том числе на GitHub Pages), по документации не использует cookies и localStorage. Это один скрипт в шаблоне Hugo.
3. **Приватные превью черновиков сделать на Workers (статические файлы) за Cloudflare Access.** Для Access нужна активация Zero Trust. На плане Free платёжные данные обязательны, но по документации ничего не списывается.
4. **Для статей про MCP, агентов и песочницы собирать маленькие публичные демо на Workers Free:** удалённый MCP-сервер, Workers AI с дневной квотой, при необходимости Dynamic Workers или Sandbox SDK (последние два на Paid).
5. **Email Routing на корне домена не включать, если почта уже живёт у другого провайдера:** при включении Cloudflare добавит свои MX-записи и они вступят в конфликт с текущими. Общие адреса бренда лучше завести алиасами у текущего почтового провайдера. Отдельно: до публикации демо включить DNSSEC. Потолок расходов для демо описан в разделе 2.

**Решение по демо linked-workspace.** Выбран вариант C (Containers с целым Bun-сервером) на `demo.mess.systems`, плюс проксирование уже существующего `/mcp` в тот же контейнер, чтобы внешний агент мог предлагать изменения. Агент внутри редактора в публичном демо выключен. Подробности в разделе 4.

## 2. Оплата и защита от неожиданных счетов

**Что уже решено.** План Workers Paid (5 долларов в месяц) подключён 06.12.2026. Потолок расходов: 5 долларов в месяц сверх этой подписки.

**Что требует платёжных данных (по официальным страницам).**

- Workers Paid (5 долларов в месяц минимум): нужен основной способ оплаты, [Create billing profile](https://developers.cloudflare.com/billing/get-started/create-billing-profile/). Он нужен «для покупки любых продуктов и услуг Cloudflare».
- R2: нужно активировать подписку; в записи об изменениях от 25.11.2026 сказано, что активация возможна из CLI или MCP, если у аккаунта подтверждена почта и в профиле оплаты есть способ оплаты, [Changelog](https://developers.cloudflare.com/changelog/post/2026-11-25-activate-pay-as-you-go-cli-mcp/). Бесплатно в месяц: 10 ГБ хранения, [R2 pricing](https://developers.cloudflare.com/r2/pricing/).
- Zero Trust, в том числе план Free (до 50 пользователей, по [записи от 25.11.2026](https://developers.cloudflare.com/changelog/post/2026-11-25-activate-pay-as-you-go-cli-mcp/)): шаг с вводом платёжных данных обязателен, но по Free ничего не списывается, [Get started](https://developers.cloudflare.com/cloudflare-one/setup/).
- Containers, Sandbox SDK, Dynamic Workers, Workers for Platforms: только платные планы (ссылки в разделе 3).
- Кредиты AI Gateway (Unified Billing): покупаются только банковской картой, PayPal не поддерживается, комиссия 5 процентов, [AI Gateway pricing](https://developers.cloudflare.com/ai-gateway/reference/pricing/).

**Какие способы оплаты принимает Cloudflare.** Visa, Mastercard, American Express, Discover, PayPal, Apple Pay, Google Pay, Stripe Link, UnionPay. Подарочные и предоплаченные карты могут не приниматься, потому что не привязаны к платёжному адресу, [Billing policy](https://developers.cloudflare.com/billing/understand/billing-policy/). При создании профиля могут спросить, личный аккаунт или бизнес (из-за налогов).

**Что работает без Workers Paid и без Zero Trust** (по страницам «Available on Free and Paid plans» или с явной строкой Free в лимитах): Workers Free, статические файлы Workers, D1, KV, SQLite Durable Objects, Queues, Workflows, Workers AI (10 000 нейронов в день), AI Gateway (базовые функции), Vectorize, AI Search (включено 1000 запросов в месяц), Browser Run (10 минут в день), Email Routing, Turnstile, Web Analytics, Images (5000 преобразований в месяц), DNS. Требовала ли платёжные данные сама регистрация аккаунта, я не проверял.

**Лимит расходов.**

- Потолок для демо: 5 долларов в месяц сверх подписки Workers Paid. Плата за саму подписку в этот потолок не входит.
- Лимиты расходов на платформе есть только у Workers и у Durable Objects; поддержка других продуктов обещана позже, [Spending limits and alerts](https://developers.cloudflare.com/billing/manage/spend-management/), [блог от 13.11.2026](https://blog.cloudflare.com/spend-management/). Лимит Workers считает запросы и CPU сверх включённого и не включает Durable Objects, Workers AI, KV, R2 и прочие продукты; после порога новые вызовы Workers отклоняются, статические файлы без запуска Worker продолжают отдаваться, [Workers spending limits](https://developers.cloudflare.com/workers/platform/spend-management/). Лимит Durable Objects считает запросы, длительность и операции с данными, хранение в него не входит, [Durable Objects spending limits](https://developers.cloudflare.com/durable-objects/platform/spend-management/). Память, CPU и диск контейнеров в эти списки не входят.
- Эти лимиты не дают точного потолка счёта: учёт и отключение происходят с задержкой, [Workers spending limits](https://developers.cloudflare.com/workers/platform/spend-management/), [Spending limits and alerts](https://developers.cloudflare.com/billing/manage/spend-management/).
- Budget alerts только отправляют письмо и использование не останавливают, [Budget alerts](https://developers.cloudflare.com/billing/manage/budget-alerts/).
- Поэтому потолок 5 долларов держится в коде воркера: не больше 3 одновременных сессий, простой 3 минуты через `setInactivityTimeout`, предел сессии 20 минут, лимит стартов с одного адреса, месячный бюджет контейнер-минут (6000 минут для типа `basic`, 3000 для `standard-1`). Политика планирования `durable_object` в публичной beta, настройка `max_instances` в ней не поддерживается, предел числа сессий задаётся кодом приложения, [Scheduling policies](https://developers.cloudflare.com/containers/configuration/scheduling-policy/), [миграция](https://developers.cloudflare.com/containers/guides/migrate-to-durable-object-scheduling-policy/), [setInactivityTimeout](https://developers.cloudflare.com/containers/api/durable-object-container/#setinactivitytimeout). Оценка худшего случая по тарифам Containers: около 2,1 доллара для `basic` и около 3,0 доллара для `standard-1`, с запасом не меньше 2 долларов из пяти на Worker, Durable Objects и журналы; это оценка, её ещё нужно проверить замером, тип экземпляра тоже выбирается по замеру, [Containers pricing](https://developers.cloudflare.com/containers/pricing/).

## 3. Каталог сервисов

Условные обозначения статуса: GA (общедоступный, страница так прямо говорит), «Available» (страница показывает доступность без метки beta, слово GA на ней не стоит), Beta, Open beta, Experimental. Для приоритетов см. итоговую таблицу в разделе 6.

### 3.1. Вычисления и хостинг

**Workers.** Серверный код на краю (JavaScript, TypeScript, Python и другое), HTTP, cron, очереди. Лимиты Free: 100 000 запросов в сутки, 10 мс CPU на запрос, 50 подзапросов на запрос, 100 Workers, 5 cron-триггеров, до 20 000 статических файлов на версию, файл до 25 МиБ, [Workers limits](https://developers.cloudflare.com/workers/platform/limits/). Paid: от 5 долларов в месяц, включено 10 млн запросов и 30 млн мс CPU, дальше 0,30 доллара за миллион запросов и 0,02 доллара за миллион мс CPU, [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/). Карта: на Free нет, на Paid да. Статус: Available. Нам: основа для всего остального (обёртка демо, MCP, Turnstile-проверка, превью).

**Статические файлы Workers (Workers Static Assets) и Pages.** Раздача сайта. Запросы к статическим файлам бесплатны и без лимита, платятся только запросы, которые запускают код Worker, [Billing and limitations](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/). Документация Pages сама советует для новых проектов начинать с Workers, [Pages](https://developers.cloudflare.com/pages/). Лимиты Pages Free: 500 сборок в месяц, 100 своих доменов на проект, предпросмотры хранятся 30 дней, [Pages limits](https://developers.cloudflare.com/pages/platform/limits/). Pages Functions тарифицируются как Workers. Карта: нет. Статус: Available. Нам: основа превью черновиков и демо A; основной сайт переносить не планируем.

**Containers.** Запуск Docker-образа рядом с Worker. Только Workers Paid. Общедоступны (GA) вместе с Sandbox SDK с 13.04.2026, [Changelog](https://developers.cloudflare.com/changelog/post/2026-04-13-containers-sandbox-ga/). Тарификация за активное время с шагом 10 мс: в Paid включено 25 ГиБ-часов памяти, 375 vCPU-минут и 200 ГБ-часов диска в месяц; сверх этого 0,0000025 доллара за ГиБ-секунду памяти, 0,000020 доллара за vCPU-секунду, 0,00000007 доллара за ГБ-секунду диска; исходящий трафик включён 1 ТБ для Северной Америки и Европы, потом 0,025 доллара за ГБ, [Containers pricing](https://developers.cloudflare.com/containers/pricing/). Размеры экземпляров: от lite (1/16 vCPU, 256 МиБ, 2 ГБ) до standard-4 (4 vCPU, 12 ГиБ, 20 ГБ), на аккаунт до 15 000 одновременных vCPU, [Limits and Instance Types](https://developers.cloudflare.com/containers/platform-details/limits/). Диск по умолчанию временный: после сна экземпляр стартует со свежим диском из образа; постоянное хранение возможно через монтирование R2 по FUSE, [FAQ](https://developers.cloudflare.com/containers/faq/). Холодный старт часто 1-3 секунды, зависит от образа, там же. Нам: демо linked-workspace (раздел 4).

**Sandbox SDK.** Песочница для кода агента или пользователя поверх Containers: команды, файлы, превью-адреса, интерпретаторы кода. Только Paid, GA с 13.04.2026, [Sandboxes](https://developers.cloudflare.com/sandbox/). Нам: статьи про песочницы агентов, демо «агент запускает код».

**Dynamic Workers.** Изолированные Workers, создаваемые на лету из кода, который передаёт ваш Worker; лёгкая альтернатива контейнерам для недоверенного кода и режима Code Mode для агентов. Только Paid. Включено 1000 уникальных Dynamic Workers в месяц, дальше 0,002 доллара за штуку в день; запросы и CPU по ставкам Workers, [Pricing](https://developers.cloudflare.com/dynamic-workers/pricing/), [обзор](https://developers.cloudflare.com/dynamic-workers/). Метка статуса на странице не найдена: непроверено. Нам: тема «песочницы и Code Mode» для MCP-статей, позже.

**Durable Objects.** Объект с состоянием и собственным SQLite: координация, WebSocket, агенты. SQLite-вариант доступен на Free: 100 000 запросов в сутки, 13 000 ГБ-секунд в сутки, 5 млн прочитанных и 100 000 записанных строк в сутки, 5 ГБ, [DO pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/), [limits](https://developers.cloudflare.com/durable-objects/platform/limits/). WebSocket с гибернацией экономит деньги на простое, [WebSockets](https://developers.cloudflare.com/durable-objects/best-practices/websockets/). Статус: Available. Нам: управление сессиями демо (счётчик одновременных посетителей), в варианте B серверная часть совместной правки. Привязка к вендору высокая.

**Workflows.** Долгие пошаговые процессы с повторами и ожиданием событий. Free: шаги 3000 в сутки, 100 одновременных экземпляров, хранение завершённых экземпляров 3 дня, [pricing](https://developers.cloudflare.com/workflows/reference/pricing/), [limits](https://developers.cloudflare.com/workflows/reference/limits/). Статус: Available. Нам пока ни к чему: у нас нет долгих фоновых процессов; интересен только как тема статьи про надёжное исполнение агентов.

**Queues.** Очередь сообщений между Workers. Free: 10 000 операций в сутки, хранение 24 часа, [pricing](https://developers.cloudflare.com/queues/platform/pricing/). Нам пока ни к чему.

**Workers for Platforms.** Запуск кода ваших клиентов; 25 долларов в месяц, 20 млн запросов, 1000 скриптов, [pricing](https://developers.cloudflare.com/cloudflare-for-platforms/workers-for-platforms/reference/pricing/). Нам пока ни к чему (мы не платформа для чужого кода; для песочниц хватит Dynamic Workers или Sandbox SDK).

**Cron Triggers и Workers Builds.** Cron на Free: 5 триггеров на аккаунт (лимиты Workers). Сборка из Git (Workers Builds) описана на [странице](https://developers.cloudflare.com/workers/ci-cd/builds/); лимиты сборок на Free я не нашёл: непроверено. Нам: можно собирать превью из CI GitHub Actions командой деплоя и не зависеть от встроенной сборки.

### 3.2. Хранилище и данные

**R2.** Объектное хранилище с S3-совместимым API, бесплатный исходящий трафик. Бесплатно в месяц: 10 ГБ-месяц хранения, 1 млн операций класса A, 10 млн класса B; дальше 0,015 доллара за ГБ-месяц, [R2 pricing](https://developers.cloudflare.com/r2/pricing/). Нужна активация подписки и платёжные данные (раздел 2). Статус: Available. Нам: хранение картинок для статей (CDN), архивы демо, бэкапы. Привязка низкая (S3 API).

**D1.** Управляемая SQLite. Free: 5 млн прочитанных строк и 100 000 записанных строк в сутки, 5 ГБ на аккаунт, 500 МБ на базу, 10 баз, Time Travel 7 дней, [pricing](https://developers.cloudflare.com/d1/platform/pricing/), [limits](https://developers.cloudflare.com/d1/platform/limits/). Статус: Available. Нам: нужен только в варианте B демо. Привязка средняя (это SQLite, выгрузка возможна).

**KV.** Хранилище ключ-значение. Free: 100 000 чтений и 1000 записей в сутки, 1 ГБ, [pricing](https://developers.cloudflare.com/kv/platform/pricing/), [limits](https://developers.cloudflare.com/kv/platform/limits/). Нам пока ни к чему.

**Hyperdrive.** Ускорение доступа Workers к внешним PostgreSQL и MySQL; доступен на Free и Paid, [overview](https://developers.cloudflare.com/hyperdrive/). Нам пока ни к чему: внешних баз для публичных демо нет и не планируется.

**Basin Pipelines и R2 SQL.** Потоковая загрузка данных в R2 и запросы к ним. Basin Pipelines в документации помечен как GA, нужен Workers Paid, [Basin Pipelines](https://developers.cloudflare.com/pipelines/). Нам пока ни к чему (нужна нагрузка аналитических данных, её нет).

**Secrets Store.** Централизованное хранение секретов аккаунта, совместим с Workers и AI Gateway. Статус: open beta, [overview](https://developers.cloudflare.com/secrets-store/). Нам: пока хватит секретов Workers; вернуться, когда Workers станет несколько. Про присоединение Varlock к Cloudflare (структурная проверка переменных окружения, 02.12.2026) см. [блог](https://blog.cloudflare.com/varlock-joins-cloudflare/): продуктовых условий там пока нет, интересно следить для темы «секреты и агенты».

### 3.3. Агенты и ИИ

**Agents SDK.** Библиотека для агентов: каждый агент это Durable Object со своим SQL, WebSocket, расписанием, подключением к MCP-серверам и каналами (чат, почта, голос, Slack, webhook), [Agents](https://developers.cloudflare.com/agents/). В документации новый цикл агента Pi помечен как экспериментальный (Pi Durable experimental, API может меняться); для рабочей области агента упоминается Cloudflare Computer, статус которого на найденных страницах не указан: непроверено. Сам SDK работает на Workers и Durable Objects, поэтому для запуска хватает Free в пределах лимитов Workers. Нам: материал и демо для статей про агентов и идентичность агента (у каждого агента своя идентичность и состояние). Привязка высокая.

**Remote MCP-серверы на Workers.** Сервер MCP по Streamable HTTP, без авторизации или с OAuth. Руководство строит сервер через `createMcpHandler` из Agents SDK: обработчик без состояния, данные хранятся в KV, D1 или Durable Object; старый `McpAgent` помечен устаревшим, есть руководство по миграции на MCP SDK v2, [Build a Remote MCP server](https://developers.cloudflare.com/agents/model-context-protocol/guides/remote-mcp-server/), [MCP](https://developers.cloudflare.com/agents/model-context-protocol/). Особенно важно для нас: linked-workspace использует `@modelcontextprotocol/server` версии 2.4.0, то есть тот же SDK v2. Лимиты те же, что у Workers. Нам: публичное демо MCP для статей и витрина linked-workspace (раздел 4).

**MCP server portals (часть Access).** Единая точка входа для нескольких MCP-серверов с политиками доступа, логами и режимом Code Mode, [MCP server portals](https://developers.cloudflare.com/cloudflare-one/access-controls/ai-controls/mcp-portals/). Требует Zero Trust. Нам позже: тема «шлюзы и MCP», сравнение с agentgateway из наших материалов.

**Workers AI.** Запуск моделей на Cloudflare, GA. Free и Paid включают 10 000 нейронов в день, дальше 0,011 доллара за 1000 нейронов; некоторые модели требуют платного способа оплаты (список перечислен на странице), [pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), [limits](https://developers.cloudflare.com/workers-ai/platform/limits/). Есть OpenAI-совместимые конечные точки `/v1/chat/completions` и `/v1/embeddings`, [OpenAI compatibility](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/). Нам: бесплатный движок для мини-демо в статьях. Для публичного демо linked-workspace общая дневная квота будет сгорать быстро, поэтому внутренний агент там выключаем.

**AI Gateway.** Прокси к провайдерам моделей с аналитикой, кэшем, лимитами запросов; доступен на всех планах, базовые функции бесплатны, [pricing](https://developers.cloudflare.com/ai-gateway/reference/pricing/), [limits](https://developers.cloudflare.com/ai-gateway/reference/limits/). Бесплатно до 10 шлюзов на аккаунт. Для аккаунтов, создавших первый шлюз с 24.09.2026, логи идут по тарифам Workers Logs (бесплатно 0,5 ГБ приёма в сутки, хранение 7 дней; тарификация с 01.12.2026, [Observability pricing](https://developers.cloudflare.com/observability/pricing/)). Guardrails оцениваются моделью на Workers AI и тарифицируются как её токены. Нам: тема «шлюзы» и практическая проба для статей; у нас уже есть собственные материалы про agentgateway, поэтому AI Gateway стоит сравнивать с ним в статье, а не заменять им стенд.

**Vectorize.** Векторная база, GA. Free: 30 млн запрошенных и 5 млн хранимых измерений, 100 индексов; до 1536 измерений на вектор, [pricing](https://developers.cloudflare.com/vectorize/platform/pricing/), [limits](https://developers.cloudflare.com/vectorize/platform/limits/). Нам пока ни к чему (поиск по нашему корпусу решается проще).

**AI Search.** Готовый поиск по документам и сайтам (приём, индексация, запросы). Доступен на всех планах; на Free 100 экземпляров, до 500 страниц сайта в сутки при обходе, включено в месяц 5 млн токенов приёма, 10 ГБ-месяц и по 1000 запросов каждого вида; тарификация началась 01.12.2026, [Limits and pricing](https://developers.cloudflare.com/ai-search/platform/limits-pricing/), [overview](https://developers.cloudflare.com/ai-search/). Что происходит на Free при превышении включённого, на странице не нашёл: непроверено. Есть и анонс «Search for Agents» (25.11.2026): один переключатель делает сайт доступным для поиска агентами, [блог](https://blog.cloudflare.com/search-for-agents/); требования к сайту (проксирование, домен) непроверены. Нам: возможный поиск для блога и документации; пока в списке интересного.

**Browser Run (прежнее название Browser Rendering).** Управляемые браузеры для скриншотов, обхода страниц и скриптов (Puppeteer, Playwright). Free: 10 минут в сутки, 3 одновременных браузера, обход (`/crawl`) 5 заданий в сутки; Paid: 10 часов в месяц, затем 0,09 доллара за час, [pricing](https://developers.cloudflare.com/browser-rendering/pricing/), [limits](https://developers.cloudflare.com/browser-rendering/limits/). Анонс 13.11.2026: экспериментальный браузерный движок для агентов Kitesurf открыт, можно развернуть свой экземпляр на Workers, [блог](https://blog.cloudflare.com/kitesurf-open-source/). Нам: автоматические скриншоты демо и обложки статей; материал для статей про агентов в вебе.

### 3.4. Безопасность и доступ

**Turnstile.** Замена CAPTCHA, работает без проксирования сайта через Cloudflare. План Free: до 20 виджетов, все типы виджетов, неограниченное число проверок, 10 имён хостов на виджет, аналитика 7 дней; не работает в Китае, [Plans](https://developers.cloudflare.com/turnstile/plans/), [overview](https://developers.cloudflare.com/turnstile/). Токен нужно проверять на сервере (Siteverify). Карта: нет. Нам: защита кнопки «Запустить демо» и форм.

**Правила ограничения частоты запросов (WAF rate limiting).** Для зоны на плане Free по таблице доступности: 1 правило, период 10 секунд, действие Block, счёт по IP (источник: [Rate limiting rules](https://developers.cloudflare.com/waf/rate-limiting-rules/) и пример в [Protect sensitive forms](https://developers.cloudflare.com/use-cases/solutions/protect-sensitive-forms-fraud-abuse/)). Правила действуют на проксируемые записи зоны (непроверено на странице); если записи зоны DNS-only, для демо на Workers основной инструмент следующий. Для кода Workers есть отдельный Rate Limiting binding: ограничения приблизительные и действуют отдельно в каждой точке присутствия, [Rate Limiting API](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/). Нам: ограничение создания сессий демо.

**Access и Zero Trust.** Access ставит проверку личности перед приложением или превью. План Free: до 50 пользователей (по [записи от 25.11.2026](https://developers.cloudflare.com/changelog/post/2026-11-25-activate-pay-as-you-go-cli-mcp/)), журналы Access хранятся 24 часа ([Log retention](https://developers.cloudflare.com/cloudflare-one/insights/logs/)), свои страницы входа на Free недоступны ([Changelog](https://developers.cloudflare.com/changelog/post/2026-10-27-access-custom-pages/)). Одноразовый код (OTP) по почте в новых организациях автоматически больше не добавляется, его нужно подключить вручную как провайдера идентификации, [One-time PIN](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/). Активация требует платёжных данных (раздел 2). Access можно повесить на превью Workers, [Cloudflare Access for Workers](https://developers.cloudflare.com/workers/configuration/cloudflare-access/), и на превью Pages (но политика Pages закрывает только адреса предпросмотра, не основной адрес и не свой домен), [Preview deployments](https://developers.cloudflare.com/pages/configuration/preview-deployments/). Нам: превью черновиков; позже MCP-порталы.

**Tunnel.** Исходящее зашифрованное соединение от вашего сервера к Cloudflare без публичного IP и открытых портов, доступен на всех планах, [Tunnel](https://developers.cloudflare.com/tunnel/). Для публичных адресов на Free, Pro и Business условия сервиса требуют платного сервиса для раздачи видео и больших файлов, [Tunnels FAQ](https://developers.cloudflare.com/cloudflare-one/faq/cloudflare-tunnels-faq/). Нам пока ни к чему: домашний стенд в публичную поверхность не выставляем, демо идёт на Containers.

**DNS, DNSSEC, кэш и прокси.** DNS можно оставить на Cloudflare. Включение DNSSEC двухшаговое: в Cloudflare получить DS-запись и внести её у регистратора, общая инструкция в [Registrar: DNSSEC](https://developers.cloudflare.com/registrar/get-started/enable-dnssec/). Кэш CDN на Free: до 512 МБ на объект ([Workers limits](https://developers.cloudflare.com/workers/platform/limits/)). Оранжевое облако (проксирование) на основном сайте лучше не включать. Сайт на GitHub Pages уже раздаётся их CDN; проксирование добавило бы Cloudflare в путь каждого запроса и увеличило бы привязку к вендору. Правила WAF и кэш Cloudflare относятся к проксируемым записям (проверить по документации Proxy status: непроверено).

### 3.5. Почта

**Email Routing.** Приём писем на адреса домена и пересылка на существующие ящики или обработка Worker. Бесплатно и без лимита по входящим, [Email Service](https://developers.cloudflare.com/email-service/), [pricing](https://developers.cloudflare.com/email-service/platform/pricing/). Для включения Cloudflare добавляет в корень домена MX-записи, SPF и DKIM, [Route emails](https://developers.cloudflare.com/email-service/get-started/route-emails/). Если в корне уже стоят MX и SPF другого почтового провайдера, включение Routing даст **конфликт** (подробности в разделе 5.3). Работает и на поддомене, но тогда адреса будут вида `имя@поддомен.mess.systems`, универсальные правила (catch-all) на поддоменах недоступны, [Configure subdomains](https://developers.cloudflare.com/email-routing/setup/subdomains/).

**Email Sending.** Исходящие письма из Workers, REST или SMTP. Статус Beta. На Free отправка возможна только на подтверждённые адреса получателей в вашем аккаунте; любым получателям нужен Paid: 3000 писем в месяц включено, дальше 0,35 доллара за 1000, [pricing](https://developers.cloudflare.com/email-service/platform/pricing/), [limits](https://developers.cloudflare.com/email-service/platform/limits/). Нам пока ни к чему: уведомления на свою почту можно слать и на Free.

### 3.6. Аналитика, медиа, домены

**Web Analytics.** Бесплатная аналитика посещаемости и Core Web Vitals, доступна на всех планах. Для сайтов без проксирования ставится скриптом перед закрывающим тегом body, [Get started](https://developers.cloudflare.com/web-analytics/get-started/). Скрипт не использует cookies и localStorage и не снимает отпечаток по IP или User-Agent, [Core Web Vitals: Information collected](https://developers.cloudflare.com/web-analytics/data-metrics/core-web-vitals/). Для проксируемых сайтов есть режим «без данных посетителей из ЕС», в нашем случае не применимо. Нам: страница блога и активность по статьям без баннера cookies.

**Images.** Преобразование и раздача картинок. Free: 5000 уникальных преобразований в месяц для картинок, хранящихся вне Images (например, в R2); после превышения новые преобразования дают ошибку 9422, плата не списывается, [Images pricing](https://developers.cloudflare.com/images/pricing/). Хранение в самих Images платное. Нам: возможный CDN для картинок статей вместе с R2, позже.

**Stream.** Видео: хранение и доставка. Бесплатного уровня нет: 5 долларов в месяц за каждые 1000 минут хранения плюс доставка, [Stream pricing](https://developers.cloudflare.com/stream/pricing/). Нам пока ни к чему.

**Registrar.** Покупка и продление доменов по себестоимости, [Registrar](https://developers.cloudflare.com/registrar/). Зона `.systems` присутствует в списке на странице [TLD policies](https://www.cloudflare.com/tld-policies/) (оператор Identity Digital); считать ли это подтверждением поддержки регистрации и переноса, я не проверял. Нам: переносить регистратор не предлагаю, чтобы не собирать регистратор, DNS и хостинг у одного вендора.

**Прочее.** Workers Logs и мониторинг: [Observability pricing](https://developers.cloudflare.com/observability/pricing/) (бесплатно 0,5 ГБ приёма в сутки, хранение 7 дней, при достижении дневного лимита приём останавливается до 00:00 UTC). Новый единый CLI `cf` описан в записи об изменениях от 25.11.2026. Анонсы по безопасности агентов 04-05.11.2026 ([видимость и контроль личных агентов](https://blog.cloudflare.com/personal-agents-visibility-control/), [делегирование доверия агентам](https://blog.cloudflare.com/trusted-agent-delegation/)) ложатся в тему «идентичность агентов», как материал для статей. Про постквантовую криптографию 03.12.2026 ([блог](https://blog.cloudflare.com/project-quantum-leap/)) пока нам ни к чему.

## 4. Демо linked-workspace на Cloudflare

### 4.1. Как устроен linked-workspace (по репозиторию)

Репозиторий [mess-systems/linked-workspace](https://github.com/mess-systems/linked-workspace), лицензия AGPL-3.0-only (документация CC BY 4.0). Что важно для размещения:

- **Один процесс на Bun.** `apps/workspace` отдаёт интерфейс, вики, REST API, MCP (`/mcp`, Streamable HTTP) и WebSocket синхронизации Yjs для совместной канвы. Сервер построен на `node:http` и пакете `ws`.
- **Данные лежат файлами.** Модели `.archjson` и страницы Markdown в `DATA_DIR`; предложения агента в `.proposals/<modelId>/` рядом с моделью; кэш Yjs в `PERSISTENCE_DIR` (LevelDB, одноразовый, источник истины файлы). История, комментарии, аудит тоже на файловой системе.
- **Docker-образ уже есть.** `Dockerfile` на `oven/bun`, порт 8080, пользователь без привилегий, при сборке в образ кладётся демо-модель из `tools/fixtures/workspace` (три страницы и одна модель, всего около 36 КБ). Есть `docker-compose.yml`.
- **Настройки только переменными окружения:** `AUTH_MODE` (no-auth, proxy-headers, oidc), `POLICY_MODE`, `OPEN_PROPOSAL_LIMIT` (по умолчанию 20 открытых предложений на субъекта), агент включается, только если заданы все три `AGENT_BASE_URL`, `AGENT_API_KEY`, `AGENT_MODEL`.
- **MCP.** Инструменты `canvas_snapshot` (чтение) и `canvas_act` (создаёт предложение, файл модели не меняет; принимает или отвергает только человек в панели проверки предложений). Без аутентифицированного субъекта MCP-сессия считается агентом: может предлагать, но не принимать.
- **README предупреждает:** не публиковать экземпляр в интернет, пока нет аутентификации и CORS («запланировано, не в этой версии»), и говорит, что сервиса, размещённого mess.systems, в этой версии нет. Для демо это придётся пересмотреть и исправить текст.
- **Сторона клиента.** Браузерный код обращается к нескольким группам адресов `/api/...` (модели вместе с историей, комментариями и предложениями, страницы, шаблоны, рабочее пространство, настройки агента) и к Yjs по WebSocket. Часть пакетов (ядро модели, рендер, синхронизация) уже собирается в браузерный бандл; серверная часть работает с файлами.
- **Есть нативные зависимости:** `@napi-rs/canvas` (рендер PNG), LevelDB для Yjs. На Workers они не запустятся, в контейнере работают.

### 4.2. Сравнение вариантов

Трудоёмкость дана по моей оценке в относительных единицах (малая, средняя, большая), не из источников.

| | A. Статический редактор, данные в браузере | B. Worker + D1/R2/Durable Objects | C. Containers с целым Bun-сервером | D. Удалённый MCP-сервер |
|---|---|---|---|---|
| Суть | Только клиент, хостится как статические файлы; «сервер» эмулируется в браузере | Серверная часть переписана под Workers, данные в D1, R2 и DO | Тот же Docker-образ, по контейнеру на посетителя | MCP-эндпоинт для агентов, сам по себе или вместе с C |
| План и оплата | Free, без Workers Paid | Free возможен (DO SQLite и D1 на Free); Workers Paid нужен, только если выйдем за лимиты | Только Workers Paid | Free для отдельного Worker; в связке с C уже Paid |
| Что менять в коде | Слой совместимости: подмена `/api/...` в браузере, отключение Yjs-провайдера (или локальный Yjs), режим «демо» в интерфейсе; MCP и агент недоступны | Большая переработка: замена файлового хранилища, `ws` и y-websocket на Durable Objects (для Yjs есть библиотека y-partyserver от Cloudflare), замена LevelDB и нативного рендера | Малая: Worker-обёртка (сессия, Turnstile, лимиты, проксирование), конфигурация Containers, `AUTH_MODE` и `DATA_DIR` через переменные | Малая при проксировании `/mcp` в контейнер; средняя при отдельном Worker с `createMcpHandler` (дублирование логики) |
| Сброс данных | Кнопка «Сбросить» очищает данные в браузере | Задача по расписанию или удаление DO на сессию | Автоматический: после сна диск из образа (по FAQ Containers) | Вместе с контейнером или DO |
| Изоляция посетителей | Полная: у каждого своя вкладка | Нужно проектировать: идентификатор сессии, объект на сессию | Контейнер на сессию, отдельная файловая система | Токен или адрес сессии |
| Защита от злоупотреблений | Почти не требуется (нет серверной части) | Turnstile, Rate Limiting, потолки DO | Turnstile перед запуском, не больше 3 сессий, простой 3 минуты, предел сессии 20 минут, лимит стартов с адреса, бюджет контейнер-минут | Rate Limiting, привязка к сессии |
| Совместная правка и предложения агента | Нет (или только локально) | Да, после переработки | Да, из коробки | Да |
| Риск привязки | Минимальный | Высокий (DO, D1) | Низкий: образ запускается где угодно | Низкий при C, средний при отдельном Worker |
| Стоимость | 0 | Вероятно 0 при малой нагрузке (оценка) | 5 долларов в месяц плюс использование (расчёт ниже) | 0 отдельно; в связке с C входит в её счёт |
| Трудоёмкость | Средняя | Большая | Малая | Малая (в связке) |

### 4.3. Стоимость варианта C (мой расчёт по тарифам со страницы Containers)

Исходные данные: включено в Paid в месяц 25 ГиБ-часов памяти, 200 ГБ-часов диска и 375 vCPU-минут; сверх этого память 0,0000025 доллара за ГиБ-секунду, диск 0,00000007 доллара за ГБ-секунду, CPU 0,000020 доллара за vCPU-секунду и только за активное использование ([Containers pricing](https://developers.cloudflare.com/containers/pricing/)). К ним добавляются запросы Worker и Durable Object (по тарифам Workers и DO).

- **Пример 1.** Тип `basic` (1/4 vCPU, 1 ГиБ, 4 ГБ диска), 50 часов работы контейнеров в месяц суммарно (например, 200 посетителей по 15 минут). Память: 50 минус 25 включённых равно 25 ГиБ-часов, это 25 × 3600 × 0,0000025 = 0,225 доллара. Диск: 50 × 4 = 200 ГБ-часов, укладывается во включённые. CPU: простой почти не стоит, будем считать менее 1 доллара. Итого подписка 5 долларов плюс около 0,25 доллара плюс CPU.
- **Пример 2.** Тот же тип, но контейнер всё время бодрствует весь месяц (720 часов). Память: 695 ГиБ-часов × 3600 × 0,0000025 = 6,26 доллара. Диск: (2880 минус 200) ГБ-часов × 3600 × 0,00000007 = 0,68 доллара. Итого около 12 долларов с подпиской плюс CPU. Этот случай без лимитов в коде воркера; при потолке из раздела 2 сессия не живёт дольше 20 минут, а простой 3 минуты.
- **Размер.** `basic` может быть тесным для Bun и расчёта раскладки; безопаснее проверить на `standard-1` (1/2 vCPU, 4 ГиБ, 8 ГБ): 50 часов в месяц дадут память (200 минус 25) × 3600 × 0,0000025 = 1,58 доллара, диск 0,05 доллара. Какой размер нужен, определит замер: непроверено.
- **Трафик.** 1 ТБ исходящего в месяц включён для Северной Америки и Европы; демо с канвой укладывается с запасом.

### 4.4. Защита от злоупотреблений и сессии (для варианта C)

1. **Вход.** Кнопка «Запустить демо» на странице, защищённой Turnstile; Worker проверяет токен на сервере и только потом создаёт сессию.
2. **Сессия.** Случайный идентификатор в подписанной cookie; контейнер адресуется этим идентификатором (в актуальной документации используется Durable Object Container API, старый класс `Container` помечен к миграции, точные имена методов проверить по [документации Containers](https://developers.cloudflare.com/containers/)).
3. **Потолки в коде воркера.** Не больше 3 одновременных сессий (счётчик в Admission Durable Object). Простой 3 минуты задаётся `setInactivityTimeout`, предел сессии 20 минут, дальше контейнер уничтожается по будильнику объекта. Лимит стартов с одного адреса: 3 в минуту (Rate Limiting binding, по документации приблизительный по точкам присутствия) и 10 в сутки. Месячный бюджет контейнер-минут: 6000 для `basic`, 3000 для `standard-1`. Политика планирования `durable_object` в публичной beta; `max_instances` в ней не поддерживается, предел держится кодом приложения, [Scheduling policies](https://developers.cloudflare.com/containers/configuration/scheduling-policy/), [миграция](https://developers.cloudflare.com/containers/guides/migrate-to-durable-object-scheduling-policy/), [setInactivityTimeout](https://developers.cloudflare.com/containers/api/durable-object-container/#setinactivitytimeout).
4. **Выход в сеть.** Контейнеру закрыть исходящий трафик или пропускать только нужное (в документации Containers есть раздел об обработке исходящих запросов, детали непроверены).
5. **Режим демо.** `AUTH_MODE=no-auth` допустим, потому что у каждого посетителя собственный изолированный экземпляр; общий вход без изоляции делать нельзя. Страницу настроек агента выключить, `AGENT_*` не задавать. Данные посетителя живут только в контейнере.
6. **Деньги.** Потолок 5 долларов в месяц сверх подписки. Лимиты расходов есть только у Workers и Durable Objects; память, CPU и диск контейнеров в них не входят. Budget alerts только отправляют письма. Лимит платформы не точный и срабатывает с задержкой (раздел 2). Значит, потолок держится на перечисленных лимитах в коде воркера. Оценка худшего случая около 2,1 доллара для `basic` и около 3,0 доллара для `standard-1`; это оценка, её ещё нужно проверить замером.
7. **Защита от «своих» ошибок.** Перед публикацией пройти README и docs репозитория и убрать из примеров любые адреса внутренних сервисов.

### 4.5. MCP в демо (вариант D поверх C)

Редактор уже говорит по MCP на `/mcp`. Самый дешёвый путь: Worker проксирует `/mcp` и `/mcp/<сессия>` в контейнер этой сессии. Посетитель открывает демо, копирует адрес MCP своей сессии и подключает своего агента (Claude, Cursor, любой клиент MCP); агент предлагает изменение через `canvas_act`, а человек принимает его в панели проверки предложений. Это прямое воплощение темы «агент предлагает, человек применяет» и не требует модели у нас: платит посетитель своим агентом. Лимит на число открытых предложений (`OPEN_PROPOSAL_LIMIT`) уже есть. Открытый адрес MCP без авторизации нужно закрыть по сессии и ограничить частоту запросов. Отдельный Worker на `createMcpHandler` пока не нужен, он понадобится, только если захотим публичный MCP без редактора (раздел 6.4).

### 4.6. Совместимость с AGPL-3.0-only

Раздел 13 лицензии: если вы изменили программу, ваша версия должна заметно предлагать всем пользователям, которые взаимодействуют с ней удалённо по сети, возможность получить соответствующий исходный код, с сетевого сервера и бесплатно ([текст AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.txt)). Практика для демо:

- В подвале интерфейса демо постоянная ссылка «Исходный код» на репозиторий и на тег, из которого собран образ (версия в демо и в репозитории совпадают).
- Лицензия и NOTICE остаются в образе. Знаки бренда (m., название mess.systems) NOTICE уже выделяет как не входящие в лицензию; в демо они показываются без изменений.
- Правка исходников, нужная только для демо (режим демо, отключённые настройки), живёт в том же репозитории, не в закрытой копии.
- Авторские права на код по NOTICE принадлежат mess.systems; сторонние зависимости несут свои лицензии, список остаётся в NOTICE.
- Это общая практика, а не юридическая консультация. Вопросы о вкладе сторонних авторов и о соседстве с отдельно лицензированными иконками (вендорские паки живут отдельно, см. issue про них) решать отдельно.

### 4.7. Решение и следующие шаги

**Решение.** Выбран вариант C плюс проксирование `/mcp` (D поверх C), адрес `demo.mess.systems`. Причины: минимальные изменения кода, готовый сброс данных, изоляция посетителя, полная функциональность (совместная правка, предложения, MCP), низкая привязка (образ можно запустить где угодно, Worker-обёртка небольшая и лежит отдельной папкой `deploy/cloudflare/`). Вариант B не беру: это второй сервер, который придётся сопровождать параллельно основному.

**Следующие шаги.** План Workers Paid уже подключён 06.12.2026.

1. Заложить в воркер лимиты из раздела 2: не больше 3 сессий, простой 3 минуты через `setInactivityTimeout`, предел сессии 20 минут, лимит стартов с адреса, месячный бюджет контейнер-минут. Включить budget alerts, они только отправляют письма. Лимит расходов Workers можно поставить как защиту от потока запросов, на него один не полагаться: память, CPU и диск контейнеров он не покрывает.
2. Завести поддомен `demo.mess.systems` в зоне mess.systems; DNS-запись создаст Cloudflare при подключении Worker; основной сайт и почта не затрагиваются.
3. Задача для AIR (по процессу ADR-016: требование, изменение OpenSpec, затем реализация): папка `deploy/cloudflare/` с Worker-обёрткой, конфигурацией Containers, настройками режима демо; режим «демо» в приложении (скрыть настройки агента, подвал со ссылкой на исходники).
4. Turnstile-виджет для демо-поддомена; проверка токена в Worker.
5. Проба на `standard-1`, замер памяти и времени холодного старта; выбрать тип экземпляра.
6. Обновить README (раздел о размещении) и добавить страницу «Как устроено демо» в документацию репозитория.

## 5. Остальные идеи

### 5.1. Приватные превью черновиков

Идея: превью на Cloudflare за Access с одноразовым кодом на почту. Что выяснилось:

- Нужна активация Zero Trust (платёжные данные обязательны, список в разделе 2). До неё идея не реализуется.
- OTP в новой организации не включён по умолчанию: его нужно добавить как провайдера (шаг в разделе 3.4).
- Чтобы закрыть доступ, превью лучше раздавать Workers со статическими файлами и защищать адрес превью Access, [Cloudflare Access for Workers](https://developers.cloudflare.com/workers/configuration/cloudflare-access/). Политика Pages закрывает только адреса предпросмотра, а не основной адрес Pages и не свой домен, [Preview deployments](https://developers.cloudflare.com/pages/configuration/preview-deployments/); это годится, если превью всегда идут по адресам предпросмотра.
- Репозиторий сайта публичный. Черновики в нём публичны. Сборку превью нужно вести из приватного репозитория или из приватной ветки приватной копии, иначе защита адреса не имеет смысла.
- Сборку можно вести в GitHub Actions командой деплоя (бесплатно и без зависимости от встроенных сборок Cloudflare). Лимиты Workers Builds на Free не нашёл: непроверено.
- До активации Zero Trust есть слабый вариант без Workers Paid: приватная копия, адрес превью со случайным длинным путём и запретом индексации. Такой адрес только трудно угадать, защитой он не является, и для черновиков с чувствительным содержимым не годится.

### 5.2. Аналитика сайта без cookies

Web Analytics через скрипт в шаблоне Hugo, один виджет на hostname основного сайта (раздел 3.6). Что это даёт: посещаемость и Core Web Vitals без баннера cookies, без переезда с GitHub Pages. Понадобится правка шаблона в репозитории сайта. Альтернативы вроде самостоятельного размещения аналитики в этот документ не входят.

### 5.3. Почта и Email Routing

Если MX, SPF и DKIM корня уже указывают на другого почтового провайдера, Email Routing при включении добавит в корень свои MX, SPF и DKIM ([Route emails](https://developers.cloudflare.com/email-service/get-started/route-emails/)). Два набора MX на одном корне означают, что письма попадут к тому серверу, чей MX выбрал отправитель по приоритету (это общее свойство MX, в документации Cloudflare этого нет); запись SPF придётся объединять вручную. Cloudflare в найденных страницах не описывает автоматическое сосуществование с другим провайдером (непроверено), и включать Routing на корне я не рекомендую. Варианты:

1. **Оставить текущего почтового провайдера** и создать общие адреса бренда как алиасы или группы у него. Плюсы: ничего не ломается. Вопрос: включает ли текущий план нужное число алиасов, я не проверял.
2. **Email Routing на поддомене**, корень остаётся у текущего провайдера. Минусы: адрес необычный, универсальные правила на поддомене недоступны (раздел 3.5).
3. **Перенос приёма на Cloudflare** с пересылкой на существующие ящики. Потребует переписать MX, SPF, DKIM и потеряет текущие ящики у прежнего провайдера; нет причин спешить.
4. **Исходящая почта.** Email Routing ничего не отправляет от имени адреса; для отправки нужен Email Sending (Beta, на Free только на подтверждённые адреса), поэтому ответы с общих адресов остаются у текущего провайдера.

Рекомендация: вариант 1. Копию зоны держать отдельно, MX текущего провайдера не менять.

### 5.4. Публичные демо агентов, MCP и песочниц для статей

Малые демо на Workers Free, каждое подкрепляет конкретную тему бренда:

- **MCP.** Публичный удалённый MCP-сервер из шаблона Cloudflare (без авторизации), который отдаёт, например, поиск по нашему техрадару; затем вариант с OAuth для темы «идентичность агентов». Лимиты те же, что у Workers.
- **Шлюзы.** Практика с AI Gateway и Workers AI: кэш, лимиты, аналитика; в статье сравнение с agentgateway, который мы разбирали.
- **Песочницы.** Sandbox SDK или Dynamic Workers (оба Paid) для демонстрации «агент пишет код, код выполняется в изоляции». В Paid один счёт на всё.
- **Evals.** Что-то готовое от Cloudflare для оценки качества агентов на найденных страницах я не проверял; по этой теме оставляем собственные материалы.
- Если превью MCP-портала нужно показать, это требует Zero Trust (раздел 3.3).

### 5.5. CDN для картинок

Варианты: оставить картинки в репозитории сайта (как сейчас, GitHub Pages и его CDN), либо перенести тяжёлые картинки в R2 и отдавать через преобразование Images (5000 преобразований в месяц на Free, после превышения новые преобразования дают ошибку без списания). Это имеет смысл при росте картинок и требует R2 (активация, платёжные данные). Приоритет низкий.

### 5.6. Риск привязки к вендору и как держать его низким

Принципы, уже совпадающие с решением оставить сайт на GitHub Pages:

- Сайт, почта и регистратор не в Cloudflare. DNS в Cloudflare выгружается списком записей; держать его копию отдельно.
- Всё, что есть на Cloudflare, должно запускаться и в другом месте. Демо: образ Docker, который запускается и локально. Файлы данных, а не закрытые форматы.
- Код Cloudflare-специфики (Worker, конфигурация) лежит в отдельной папке и не попадает в ядро приложения.
- Привязка по сервисам (моя оценка): низкая у статических файлов Workers, Containers с обычным образом, R2 (S3 API), Turnstile (заменяем другим сервисом проверки); средняя у D1, Queues, KV; высокая у Durable Objects, Workflows, Agents SDK. Высокую привязку берём только для демонстраций в статьях, не для основы.
- Документировать «план выхода» для каждого сервиса одной строкой в файле с решением.
- Платёж и учётка: один аккаунт на одну роль, 2FA на личной учётке владельца, лимит расходов.

## 6. Итоговая таблица

Приоритет: P1 (сделать в ближайшие недели), P2 (позже, когда будет повод), P3 (следить), «нет» (нам пока ни к чему). «Free» означает, что хватает плана Workers Free или бесплатного уровня сервиса, «Paid» требует Workers Paid (5 долларов в месяц) или платного сервиса. Где нужны платёжные данные, это сказано в столбце «Free или Paid».

| Сервис | Для чего нам | Free или Paid | Приоритет |
|---|---|---|---|
| Containers | Демо linked-workspace на `demo.mess.systems`, вариант C, один контейнер на сессию | Paid (подключён 06.12.2026) | P1 |
| Workers | Обёртка демо, проверка Turnstile, MCP, превью | Free (Paid для Containers) | P1 |
| Turnstile | Защита запуска демо и форм | Free | P1 |
| Потолок расходов | 5 долларов сверх подписки держится в коде воркера (не больше 3 сессий, простой 3 минуты, сессия 20 минут, лимит стартов, бюджет контейнер-минут); лимиты платформы есть только у Workers и Durable Objects и не точные; budget alerts только отправляют письма | Paid | P1 |
| Web Analytics | Посещаемость блога без cookies | Free | P1 |
| DNSSEC | Защита DNS (шаг у регистратора) | Free | P1 |
| Access и Zero Trust | Приватные превью черновиков | Free-план, но платёжные данные | P2 |
| Статические файлы Workers | Превью и демо A | Free | P2 |
| Remote MCP на Workers | Публичные демо MCP для статей | Free | P2 |
| Workers AI | Мини-демо в статьях | Free (10 000 нейронов в сутки) | P2 |
| AI Gateway | Тема «шлюзы», сравнение с agentgateway | Free | P2 |
| Durable Objects | Счётчик сессий демо, темы про агентов | Free (SQLite) | P2 |
| Rate Limiting (Workers binding, 1 правило WAF) | Ограничение создания сессий | Free | P2 |
| Sandbox SDK и Dynamic Workers | Песочницы и Code Mode в статьях | Paid | P3 |
| Agents SDK (Pi экспериментальный) | Демо агентов, тема идентичности | Free в пределах Workers | P3 |
| R2 | Картинки, архивы демо, бэкапы | Free-уровень, но активация и платёжные данные | P3 |
| Images | CDN-преобразования картинок | Free (5000 в месяц) | P3 |
| Browser Run | Скриншоты демо, обложки | Free (10 минут в сутки) | P3 |
| AI Search, Vectorize | Поиск по блогу и документации | Free в пределах включённого | P3 |
| MCP server portals | Шлюз для MCP | Требует Zero Trust | P3 |
| Email Routing | Общие адреса бренда | Free, но конфликт с текущим почтовым провайдером | «нет» на корне; P3 на поддомене |
| Email Sending | Отправка писем | Beta, на Free только на свои адреса | «нет» |
| D1, KV, Queues, Workflows | Вариант B демо и фоновые процессы | Free | «нет» |
| Hyperdrive, Basin Pipelines, R2 SQL | Внешние базы и аналитика данных | Free или Paid | «нет» |
| Secrets Store (open beta) | Секреты нескольких Workers | Beta | P3 |
| Tunnel | Публикация собственного сервера | Free | «нет» |
| Stream | Видео | Paid | «нет» |
| Registrar | Перенос домена | по себестоимости | «нет» |
| Workers for Platforms | Хостинг чужого кода | 25 долларов в месяц | «нет» |

## 7. Решения

### 7.1. Принятые 06.12.2026

1. **Workers Paid.** План Workers Paid (5 долларов в месяц) подключён 06.12.2026.
2. **Демо linked-workspace.** Будет на `demo.mess.systems`, выбран вариант C: Containers, один контейнер на сессию, внутренний агент выключен, вход через Turnstile. Политика планирования `durable_object` (публичная beta).
3. **Потолок расходов.** 5 долларов в месяц сверх подписки. Лимиты расходов есть только у Workers и Durable Objects, память, CPU и диск контейнеров в них не входят, [Spending limits and alerts](https://developers.cloudflare.com/billing/manage/spend-management/), [Workers spending limits](https://developers.cloudflare.com/workers/platform/spend-management/), [Durable Objects spending limits](https://developers.cloudflare.com/durable-objects/platform/spend-management/). Эти лимиты не дают точного потолка и срабатывают с задержкой. Budget alerts только отправляют письма, [Budget alerts](https://developers.cloudflare.com/billing/manage/budget-alerts/). Значит, потолок держится в коде воркера: не больше 3 одновременных сессий, простой 3 минуты через `setInactivityTimeout`, предел сессии 20 минут, лимит стартов с одного адреса, месячный бюджет контейнер-минут (6000 для `basic`, 3000 для `standard-1`). Политика `durable_object` в публичной beta, `max_instances` в ней не поддерживается, [Scheduling policies](https://developers.cloudflare.com/containers/configuration/scheduling-policy/), [setInactivityTimeout](https://developers.cloudflare.com/containers/api/durable-object-container/#setinactivitytimeout). Оценка худшего случая около 2,1 доллара для `basic` и около 3,0 доллара для `standard-1`, с запасом не меньше 2 долларов из пяти на прочее; это оценка, её ещё нужно проверить замером, [Containers pricing](https://developers.cloudflare.com/containers/pricing/).

### 7.2. Ещё открыто

1. **Отдельный адрес для публичного MCP**, если понадобится помимо `demo.mess.systems`.
2. **Zero Trust.** Когда активировать для превью черновиков (платёжные данные обязательны, на Free по документации ничего не списывается).
3. **Web Analytics.** Ставить ли скрипт на основной сайт (правка шаблона Hugo).
4. **Почта.** Оставить текущего провайдера и завести общие адреса как алиасы, или рассмотреть Email Routing на поддомене.
5. **Регистратор и DNSSEC.** Домен оставить у текущего регистратора; DNSSEC включать вместе с шагом у регистратора.
6. **Публикация демо.** Подвал со ссылкой на исходники и правка README (сейчас он говорит «не публиковать в интернет» и «сервиса нет»).
7. **2FA и роли.** 2FA на учётке владельца и принудительная 2FA на уровне аккаунта; нужен ли отдельный участник для агентов с минимальными правами.

## 8. Что ещё стоит проверить

- Лимиты Workers Builds на Free. Попадает ли стоимость Containers в budget alerts, на странице Budget alerts прямо не сказано: там речь об «account-wide usage-based spend».
- Статус Dynamic Workers и Cloudflare Computer (метка на найденных страницах отсутствует).
- Какие требования у «Search for Agents» (проксирование, домен).
- Что случается на Free при превышении включённых 1000 запросов AI Search.
- Подходит ли `standard-1` или хватит `basic` (нужен замер) и размер образа linked-workspace.
- Ответ на вопрос «поддерживает ли Cloudflare .systems для регистрации и переноса» (домен в списке политик TLD, но смысл списка не проверен).

## 9. Источники

Документация и страницы Cloudflare, открытые 06.12.2026 (Москва): [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), [Spending limits](https://developers.cloudflare.com/workers/platform/spend-management/), [Durable Objects spending limits](https://developers.cloudflare.com/durable-objects/platform/spend-management/), [Spending limits and alerts](https://developers.cloudflare.com/billing/manage/spend-management/), [Budget alerts](https://developers.cloudflare.com/billing/manage/budget-alerts/), [Scheduling policies](https://developers.cloudflare.com/containers/configuration/scheduling-policy/), [миграция на durable_object](https://developers.cloudflare.com/containers/guides/migrate-to-durable-object-scheduling-policy/), [setInactivityTimeout](https://developers.cloudflare.com/containers/api/durable-object-container/#setinactivitytimeout), [Static assets billing](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/), [Pages](https://developers.cloudflare.com/pages/), [Pages limits](https://developers.cloudflare.com/pages/platform/limits/), [Preview deployments](https://developers.cloudflare.com/pages/configuration/preview-deployments/), [D1 pricing](https://developers.cloudflare.com/d1/platform/pricing/), [D1 limits](https://developers.cloudflare.com/d1/platform/limits/), [R2 pricing](https://developers.cloudflare.com/r2/pricing/), [KV pricing](https://developers.cloudflare.com/kv/platform/pricing/), [Durable Objects pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/), [Queues pricing](https://developers.cloudflare.com/queues/platform/pricing/), [Workflows pricing](https://developers.cloudflare.com/workflows/reference/pricing/), [Containers](https://developers.cloudflare.com/containers/), [Containers pricing](https://developers.cloudflare.com/containers/pricing/), [Containers limits](https://developers.cloudflare.com/containers/platform-details/limits/), [Containers FAQ](https://developers.cloudflare.com/containers/faq/), [Containers и Sandboxes GA](https://developers.cloudflare.com/changelog/post/2026-04-13-containers-sandbox-ga/), [Sandboxes](https://developers.cloudflare.com/sandbox/), [Dynamic Workers](https://developers.cloudflare.com/dynamic-workers/), [Dynamic Workers pricing](https://developers.cloudflare.com/dynamic-workers/pricing/), [Agents](https://developers.cloudflare.com/agents/), [Remote MCP server](https://developers.cloudflare.com/agents/model-context-protocol/guides/remote-mcp-server/), [MCP portals](https://developers.cloudflare.com/cloudflare-one/access-controls/ai-controls/mcp-portals/), [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), [AI Gateway pricing](https://developers.cloudflare.com/ai-gateway/reference/pricing/), [Vectorize pricing](https://developers.cloudflare.com/vectorize/platform/pricing/), [AI Search limits and pricing](https://developers.cloudflare.com/ai-search/platform/limits-pricing/), [Browser Run pricing](https://developers.cloudflare.com/browser-rendering/pricing/), [Email Service](https://developers.cloudflare.com/email-service/), [Email pricing](https://developers.cloudflare.com/email-service/platform/pricing/), [Turnstile plans](https://developers.cloudflare.com/turnstile/plans/), [Rate limiting rules](https://developers.cloudflare.com/waf/rate-limiting-rules/), [Zero Trust setup](https://developers.cloudflare.com/cloudflare-one/setup/), [Access for Workers](https://developers.cloudflare.com/workers/configuration/cloudflare-access/), [Web Analytics](https://developers.cloudflare.com/web-analytics/get-started/), [Images pricing](https://developers.cloudflare.com/images/pricing/), [Stream pricing](https://developers.cloudflare.com/stream/pricing/), [Billing policy](https://developers.cloudflare.com/billing/understand/billing-policy/), [Observability pricing](https://developers.cloudflare.com/observability/pricing/), [Changelog 25.11.2026](https://developers.cloudflare.com/changelog/post/2026-11-25-activate-pay-as-you-go-cli-mcp/). Блог Cloudflare: [Spend Management](https://blog.cloudflare.com/spend-management/), [Search for Agents](https://blog.cloudflare.com/search-for-agents/), [Kitesurf](https://blog.cloudflare.com/kitesurf-open-source/), [Varlock](https://blog.cloudflare.com/varlock-joins-cloudflare/). Репозиторий [linked-workspace](https://github.com/mess-systems/linked-workspace) (README, Dockerfile, docs/deployment.md, код сервера, состояние на 06.12.2026), [текст AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.txt).
