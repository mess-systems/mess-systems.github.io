---
title: "Mess Harness на Linux, подписанные навыки и WeKnora: сквозная связка за один день"
date: 2026-12-26T02:15:00+03:00
weight: 34
description: "Практическая техническая заметка: Linux-клиент Mess Harness на базе DeepSeek Harness 0.4.0-alpha.1, подписанный каталог skills-registry внутри клиента через DSH-плагин, трассировка в Langfuse, расхождения диалектов OpenAI-compatible API на примере Mistral 5 и живой пилот WeKnora с локальными эмбеддингами Total-Recall-8B 4096d на V100: pgvector против Qdrant и лимит токенов для reasoning-моделей в RAG."
---

Я решил за один день собрать и прогнать вживую одну сквозную связку для агентской разработки и базы знаний: Linux-клиент [Mess Harness](https://github.com/mess-systems/mess-harness), подписанный каталог навыков [skills-registry](https://github.com/mess-systems/skills-registry) прямо внутри этого клиента, шлюз [agentgateway](https://github.com/agentgateway/agentgateway) перед облачными моделями, трассировку в [Langfuse](https://github.com/langfuse/langfuse) и базу знаний [Tencent/WeKnora](https://github.com/Tencent/WeKnora) на локальных эмбеддингах [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B). По отдельности почти все части уже были, хотелось увидеть, как они работают вместе, и записать, где связка спотыкается.

Ниже устройство связки, что пришлось поправить в клиенте и плагине, и три технические находки дня. Код клиента вошёл в [PR #17](https://github.com/mess-systems/mess-harness/pull/17), плагин и команда поиска в CLI — в [PR #18](https://github.com/mess-systems/skills-registry/pull/18). Про эмбеддер на V100 я писал раньше в заметке [«V100 16 ГБ: роутер SenseNova-Decision-4B и эмбеддер Total-Recall-8B на одной карте»](https://mess.systems/ru/blog/v100-router-embedder-2026/), про сам реестр навыков — в [«skills-registry: жизненный цикл навыков агентов в компании»](https://mess.systems/ru/blog/skills-registry-lifecycle-2026/), про WeKnora — в [«Корпоративная память людей и агентов: WeKnora, Onyx и права доступа через OpenFGA»](https://mess.systems/ru/blog/weknora-vs-onyx-company-brain-2026/).

![Сквозная архитектура связки: Mess Harness на Linux с DSH-плагином skills-registry, agentgateway, облачные LLM DeepSeek V4 и Mistral 5, WeKnora на Qdrant с Total-Recall-8B и Langfuse](/images/blog/mess-harness-skills-weknora-stack-2026/01-harness-stack-architecture-light.png "Mess Harness с DSH-плагином skills-registry ходит к моделям через agentgateway. Облачные LLM и WeKnora стоят за шлюзом, трейсы Mess Harness уходят в Langfuse по OTLP.")

## Linux-клиент Mess Harness

[Mess Harness](https://github.com/mess-systems/mess-harness) — форк [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) в стиле mess.systems. Первым шагом я синхронизировал форк с upstream: [master на коммите `e018ed8b99`](https://github.com/deepseek-ai/deepseek-harness/commit/e018ed8b99eca2bef24dcd5299146e4e9ab002c4), версия `0.4.0-alpha.1`. При слиянии сохранились три вещи, которые отличают форк от upstream: брендинг mess.systems, вход по API-ключу как основное действие на стартовом экране (вход через аккаунт DeepSeek остаётся вторым вариантом) и телеметрия, выключенная по умолчанию и включаемая только явно.

В `0.4.0-alpha.1` upstream сам собирает desktop-приложение на Electron под Linux x64, поэтому отдельная оболочка не понадобилась. Сборка `pnpm run package:desktop:linux` даёт `linux-unpacked` и AppImage. Для пункта в меню приложений выбран `linux-unpacked`: AppImage упёрся в FUSE. Скрипт `apps/desktop/scripts/install-linux-local.sh` копирует распакованное приложение и ставит пользовательский `.desktop`, а лаунчер `launch-linux.sh` запускает его. Клиент проверен вживую на Wayland и X11: оболочка выбирает Wayland, если он доступен, иначе X11, а явный `--ozone-platform` имеет приоритет.

Ещё одна мелочь для внутренних HTTPS-сервисов: лаунчер подставляет системный CA-бандл в `NODE_EXTRA_CA_CERTS` и `SSL_CERT_FILE`, если эти переменные не заданы. Он ищет первый доступный из `/etc/ssl/certs/ca-certificates.crt`, `/etc/pki/tls/certs/ca-bundle.crt` и `/etc/ssl/cert.pem`.

### Трассировка в Langfuse

Для сквозной наблюдаемости Mess Harness передаёт шлюзу заголовки `x-session-id` и `x-user-id`, когда задан свой base URL. Идентификатор пользователя берётся из `MESS_HARNESS_USER_ID`, а если её нет — из `LANGFUSE_USER_ID`. Эти заголовки работают и без трассировки.

Сам экспорт трейсов включается отдельно, через `MESS_HARNESS_TRACING=1` и ключи Langfuse в окружении. Приложение отправляет OTLP в `/api/public/otel/v1/traces` и работает в режиме fail-open: при перегрузке, остановке или ошибке транспорта спаны могут теряться, но работа агента не прерывается. В Langfuse приходят деревья `Mess Harness → Turn → Chat completion` и склеенные `Sessions`. В спаны попадают расход токенов и превью видимых сообщений, аргументов и результатов инструментов до 2048 символов, с фильтрацией по маркерам учётных данных. Фильтр не может распознать каждый секрет, поэтому экспорт стоит включать только для сессий, содержимое которых можно отправить в этот проект Langfuse.

## Подписанный каталог навыков внутри Mess Harness

Вторая часть — каталог навыков [skills-registry](https://github.com/mess-systems/skills-registry) внутри клиента. В [релизе v0.2.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.2.0) появился локальный установщик `mess-skills`: команды `add`, `install`, `list` и `remove`, хранилище `.mess-skills/store/`, ссылка или копия в `.agents/skills/` и детерминированный `skills-lock.json`. Каждая установка проверяет подпись релиза по `trust.json` и SHA-256 и отклоняет отозванные, yanked и неподписанные релизы.

### Почему не SkillHub как есть

Для плагина DeepSeek Harness уже есть готовый вариант: [Tencent/skillhub](https://github.com/Tencent/skillhub), каталог `dsh-plugin`, лицензия MIT. Я посмотрел его код и не стал брать как есть по трём причинам:

- плагин запрашивает сведения о подписи навыка, но при установке криптографически её не проверяет, а если запрос подписи не удался, просто продолжает без неё;
- навыки распаковываются из `zip`, тогда как skills-registry выпускает `tar+gzip`;
- при установке плагинов из git, если pnpm блокирует скрипт `prepare`, код записывает в профиль `dangerouslyAllowAllBuilds: true` и повторяет установку.

Для каталога, где главное — проверить, кто подписал навык и не отозван ли он, первые два пункта решающие.

### Тонкий DSH-плагин поверх CLI

Поэтому выбран вариант A: тонкий DSH-плагин в [`skills-registry/integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh). Плагин сам ничего не проверяет и не распаковывает. Он вызывает `mess-skills ... --json` через `execFile` с фиксированным списком аргументов и `shell: false`, с таймаутом и ограничением вывода. Проверка подписей, `trust.json` и `skills-lock.json` остаются в CLI.

Что вошло в [PR #18](https://github.com/mess-systems/skills-registry/pull/18):

- в CLI добавлена команда `search --json`: в бинарнике `v0.2.0` поиска ещё не было, поэтому плагин пока рассчитан на CLI, собранный из этого репозитория;
- агент получает 4 чат-инструмента: `mess_skills_search`, `mess_skills_add`, `mess_skills_list` и `mess_skills_remove`, причём изменения требуют подтверждения;
- в боковой панели появился каталог навыков, а настройки плагина переведены на слот `settings.section`, который в DSH 0.4 заменил прежний `settings.plugin.item`;
- каталог навыков для проверки, видит ли агент установленный навык, читается в области пресета агента: в DSH 0.4 навыки привязаны к пресету.

Аргументы инструментов не могут задать исполняемый файл, реестр, политику доверия или область установки. По [PR #18](https://github.com/mess-systems/skills-registry/pull/18) прошло 151 тест, `check:all` и пороги.

### Живой прогон

В живом окне Electron на Wayland и X11 из каталога найден и установлен подписанный навык `platform/review-requirements@1.2.0`, после чего проверена запись в lock-файле. Отдельно прогнан навык `editorial/research-visuals@1.0.0` из того же релиза на [`deepseek-v4-flash`](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash): агент сделал 3 графика в HTML, SVG и PNG 2x, скорость генерации была `301 tok/s`, попадание в кэш `98%`.

### Пилот v0.2.0 в песочнице

Отдельно `v0.2.0` прогнали в песочнице. Бинарник `mess-skills-linux-x64` сверен по `SHA256SUMS.txt`, локальный демо-реестр собран через `./demo.sh`. Полный цикл прошёл чисто: `add`, затем `list`, затем удаление `.agents/` и `.mess-skills/`, затем `install` из `skills-lock.json`, затем `remove` и снова `add`.

Все 5 негативных тестов целостности и отзыва были отклонены с кодом выхода `2`:

| Проверка | Результат |
|---|---|
| подмена архива | отклонено, код `2` |
| подмена подписи | отклонено, код `2` |
| нет `trust.json` | отклонено, код `2` |
| чужой ключ | отклонено, код `2` |
| установка навыка со статусом `revoked` | отклонено, код `2` |

Пилот показал и четыре шероховатости, которые стоит поправить:

1. Локальный `--registry` записывается в `skills-lock.json` абсолютным путём, поэтому lock-файл не переносится между машинами. Для командного репозитория нужен HTTPS- или Git-адрес реестра либо переопределение через конфиг или переменную окружения.
2. По умолчанию создаётся абсолютная символическая ссылка из `.agents/skills/` в `.mess-skills/store/`, и она ломается при переносе каталога. Обходной путь — `--copy`, но правильнее перейти на относительную ссылку.
3. Установщик не обновляет `.gitignore` и не предупреждает, что `.mess-skills/` и `.agents/skills/` остаются неотслеживаемыми рядом с `skills-lock.json`.
4. У бинарника нет флага `--version`, а у подкоманд нет отдельного `--help`.

## Когда «OpenAI-compatible» означает разные диалекты

Mess Harness подключён к облачным моделям через [agentgateway](https://github.com/agentgateway/agentgateway). На [Mistral 5](https://mistral.ai/news/mistral-5/) вживую поймались три несовместимости, хотя API считается OpenAI-compatible:

1. `422` на поле `store`, которое есть только у OpenAI.
2. Массивы объектов в `delta.content` и `message.content` вместо строки. Они ломали стриминг с ошибкой `text-delta text must be a string` и давали `[object Object]` в заголовках.
3. На втором ходу диалога `422 extra_forbidden` из-за поля DeepSeek `messages[].reasoning_content` в истории.

В Mess Harness это исправлено в адаптере `packages/llm/llm-pi-ai`. Поле `store` удаляется из запросов к своим Chat Completions endpoint. Если `content` пришёл массивом, текстовые части собираются в строку, а части типа `thinking` и `reasoning` уходят в `reasoning_content`, так что structured reasoning отделён от видимого текста и заголовков. Поле `reasoning_content` в истории ответов ассистента удаляется для строгих провайдеров и сохраняется для DeepSeek и моделей, которые его требуют; для моделей Mistral оно удаляется всегда. По описанию [PR #17](https://github.com/mess-systems/mess-harness/pull/17) прошли все 10 стадий сборки upstream, typecheck, 455 тестов и git hooks.

Исправления сделаны на стороне клиента, но один клиент не закроет всех. В перспективе нормализацию диалектов провайдеров логично держать и на уровне [agentgateway](https://github.com/agentgateway/agentgateway): тогда любой клиент за шлюзом получит одинаковое поведение.

![Три находки дня: pgvector halfvec выше 4000d против Qdrant 4096d HNSW, лимит max_completion_tokens у Mistral 5 Flash в RAG и нормализация диалектов OpenAI-compatible API](/images/blog/mess-harness-skills-weknora-stack-2026/02-rag-and-api-findings-light.png "Три находки дня: pgvector пропускает HNSW для halfvec выше 4000d и отвечает за 110–307 ms, Qdrant с 4096d HNSW за 76–117 ms; Mistral 5 Flash с max_completion_tokens 2048 обрывает ответ, с 16384 даёт чистый EN↔RU ответ; поля store, content[] и reasoning_content нормализованы в Mess Harness.")

## WeKnora на локальных эмбеддингах 4096d

Третья часть — живой пилот базы знаний [Tencent/WeKnora](https://github.com/Tencent/WeKnora). Стек: WeKnora, [ParadeDB](https://github.com/paradedb/paradedb), [Qdrant](https://github.com/qdrant/qdrant), [Redis](https://github.com/redis/redis) и docreader, плюс локальный [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B) в кванте [Q4_K_M](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF) на [llama.cpp](https://github.com/ggml-org/llama.cpp). Эмбеддер даёт векторы размерности 4096 и занимает около 6,5–6,6 GiB видеопамяти на V100. Весь стек занимает около 4,4 GiB RAM и около 6,5–6,6 GiB VRAM. Облачные модели для ответов подключены через [agentgateway](https://github.com/agentgateway/agentgateway): `deepseek-v4-pro`, `deepseek-v4-flash`, `deepseek-v4-flash-vision-exp`, `mistral/mistral-5-flash` и `mistral/mistral-medium-latest`.

### pgvector и Qdrant на 4096d

[pgvector](https://github.com/pgvector/pgvector) принимает 4096 измерений в типе `halfvec` и не падает. Но HNSW-индекс для `halfvec` строится только до 4000 измерений, поэтому для 4096d индекс тихо пропускается, в логе остаётся `No HNSW index for 4096-dim embeddings`, и поиск уходит в sequential scan. Гибридный поиск в этом режиме занимал `110–307 ms`.

После переключения WeKnora на `--profile qdrant` векторы 4096d индексируются нативным HNSW, и латентность гибридного поиска снизилась до `76–117 ms`.

| Хранилище векторов | Индекс для 4096d | Гибридный поиск |
|---|---|---:|
| pgvector, `halfvec` | HNSW пропущен, sequential scan | `110–307 ms` |
| Qdrant, `--profile qdrant` | нативный HNSW | `76–117 ms` |

### Reasoning-модели в RAG

У [Mistral 5 Flash](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview) скрытые рассуждения и видимый ответ делят общий `max_completion_tokens`. С лимитом по умолчанию `2048` рассуждения съедали весь бюджет, и ответ обрывался до первого слова. После поднятия лимита до `16384` кросс-язычный RAG EN↔RU по документам заработал чисто, со ссылками на источники.

### Поиск без префиксов

В прошлой заметке про Total-Recall-8B я писал, что префиксы `query: ` и `passage: ` обязательны: без них одна из 10 пар переворачивалась. WeKnora через generic OpenAI-compatible embeddings отправляет сырой текст без этих префиксов. При этом гибридный и векторный поиск всё равно стабильно вытягивали документы на английском, на русском и кросс-язычные EN↔RU в top-3. На этом наборе документов отсутствие префиксов не помешало, но вывод прошлой проверки остаётся в силе: с префиксами разделение правильного и трудного неправильного фрагмента было лучше.

## Что получилось

За один день связка заработала целиком: Linux-клиент Mess Harness на Wayland и X11, подписанные навыки из skills-registry внутри клиента, облачные модели через agentgateway, трейсы в Langfuse и WeKnora на локальных эмбеддингах 4096d. Для 4096d в WeKnora подходит Qdrant, а не pgvector с `halfvec`. Для reasoning-моделей в RAG лимит `max_completion_tokens` нужно задавать с запасом на скрытые рассуждения. Различия диалектов OpenAI-compatible API пока закрыты в клиенте, а четыре шероховатости установщика `v0.2.0` записаны в работу.

## Источники и проекты

- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness), [PR #17](https://github.com/mess-systems/mess-harness/pull/17)
- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness), [`0.4.0-alpha.1`, коммит `e018ed8b99`](https://github.com/deepseek-ai/deepseek-harness/commit/e018ed8b99eca2bef24dcd5299146e4e9ab002c4)
- [mess-systems/brand](https://github.com/mess-systems/brand)
- [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry), [релиз v0.2.0](https://github.com/mess-systems/skills-registry/releases/tag/v0.2.0), [PR #18](https://github.com/mess-systems/skills-registry/pull/18), [`integrations/dsh/`](https://github.com/mess-systems/skills-registry/tree/main/integrations/dsh)
- [Tencent/skillhub](https://github.com/Tencent/skillhub), `dsh-plugin`
- [agentgateway/agentgateway](https://github.com/agentgateway/agentgateway)
- [langfuse/langfuse](https://github.com/langfuse/langfuse)
- [Tencent/WeKnora](https://github.com/Tencent/WeKnora)
- [paradedb/paradedb](https://github.com/paradedb/paradedb)
- [qdrant/qdrant](https://github.com/qdrant/qdrant)
- [redis/redis](https://github.com/redis/redis)
- [pgvector/pgvector](https://github.com/pgvector/pgvector)
- [minimodels-ai/Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)
- [mradermacher/Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF)
- [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)
- [DeepSeek V4](https://api-docs.deepseek.com/news/news260424/), [deepseek-ai/DeepSeek-V4-Flash](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash)
- [Mistral 5](https://mistral.ai/news/mistral-5/), [Mistral 5 Flash](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview)
