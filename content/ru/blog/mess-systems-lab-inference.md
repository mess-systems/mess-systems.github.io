---
title: "Инференс в mess.systems lab на 2 декабря 2026: два шлюза и одна RTX 4090"
date: 2026-12-02T22:30:00+03:00
lastmod: 2026-12-02T23:02:00+03:00
weight: 10
description: "Как у меня устроен инференс в mess.systems lab на 2 декабря 2026: NetBird Agent Network, центральный agentgateway, второй шлюз с llama.cpp на одной RTX 4090 и облако за тем же шлюзом."
---

**Лид:** Это технический обзор того, как у меня устроен инференс в mess.systems lab на 2 декабря 2026. mess.systems lab это общая лаборатория mess.systems, собранная из нескольких площадок. Всё описанное ниже так устроено у меня в лаборатории, у вас контур может выглядеть иначе. Агенты приходят через NetBird Agent Network в центральный agentgateway. Дальше запрос идёт на второй шлюз с одной RTX 4090, где llama.cpp держит Qwen3.8-27B или Inkling 2 Mini, либо в облако. Цифры в тексте это замеры на моих машинах за 2 декабря, а всё сказанное о моделях и программах я подкрепил ссылками на первоисточники.

*Обновлено 2 декабря 2026.*

Контур небольшой, поэтому его удобно показать целиком. Слева агенты, например OpenCode. Они ходят через NetBird Agent Network в центральный agentgateway. Из него запросы расходятся на второй шлюз с llama.cpp на одной карте и в облако. Журнал запросов собирает Langfuse, а ключ для обращения к узлу с картой лежит в OpenBao.

![Схема инференса в mess.systems lab на 2 декабря 2026: агенты, например OpenCode, через NetBird Agent Network попадают в центральный agentgateway; в нём Keycloak SSO, ключи API по ролям и OpenAI-совместимые провайдеры; ключ для узла хранится в OpenBao, трейсы уходят в Langfuse по OpenTelemetry; по HTTPS с собственным корневым CA (step-ca) центральный шлюз обращается ко второму agentgateway на узле с одной RTX 4090, где llama.cpp в контейнере держит Qwen3.8-27B или Inkling 2 Mini, переключение пресетами, один чекпойнт за раз; отдельная ветка ведёт к облачному GPU-инференсу с почасовой оплатой и к облачным моделям через OpenAI-совместимый API](/blog/mess-systems-lab-inference-scheme.svg)

*Схема на 2 декабря 2026. Подписи на схеме английские, она одна для всех языков.*

Как с таким шлюзом работает Codex в JetBrains Air, я описывал в посте [«Codex в JetBrains Air без подписки OpenAI»](https://mess.systems/ru/blog/codex-in-air/). Общую картину того, как дать людям и агентам доступ к моделям, инструментам MCP и друг к другу, я веду в черновике типовой архитектуры [ai-enablement](https://github.com/mess-systems/blueprints/tree/main/ai-enablement) (пока только на русском).

## Агенты приходят на один адрес через NetBird Agent Network

Agent Network это продукт NetBird. В [документации от 19 ноября 2026](https://docs.netbird.io/agent-network/quickstart) он назван бетой, открытым и доступным в NetBird Cloud или на своём сервере. По [документации провайдеров](https://docs.netbird.io/agent-network/providers) ключ провайдера хранится на стороне NetBird, адрес доступен только по оверлею, и на устройстве агента ключа нет.

Центральный шлюз я опубликовал в NetBird как провайдера. В каталоге провайдеров agentgateway назван среди [AI Gateways](https://docs.netbird.io/agent-network/providers). Модели я добавляю вручную: в документации это [ввод идентификатора модели в поле Model](https://docs.netbird.io/agent-network/providers). На 2 декабря в этом провайдере 31 модель. Цены в NetBird задаются за 1k токенов на вход и на выход и [нужны для оценки стоимости в Usage и Logs](https://docs.netbird.io/agent-network/providers). У локальных моделей цены 0/0, потому что они ничего не стоят. Облачным моделям я ставлю реальную цену.

Через Agent Network у меня в лаборатории работает не только OpenCode, но и [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness). Отдельного публичного описания этой связки я не нашёл, это то, что работает у меня.

Я подписался на community agentgateway, и на одной из встреч, 29 июля 2026, мне пришла мысль рассказать о своём кейсе использования NetBird. Я видел, что туда уже добавили такие шлюзы, как LiteLLM, и подумал, что там точно нужен agentgateway. Предложил это, и это реализовали. После этого завели [issue #6970](https://github.com/netbirdio/netbird/issues/6970), и сейчас это часть платформы. В NetBird agentgateway появился в каталоге провайдеров в [v0.78.0](https://github.com/netbirdio/netbird/releases/tag/v0.78.0) ([PR #7274](https://github.com/netbirdio/netbird/pull/7274)), для него есть [руководство по интеграции](https://docs.netbird.io/agent-network/integrations/agentgateway). В agentgateway появились [документация](https://agentgateway.dev/docs/standalone/latest/integrations/netbird/) и примеры ([PR #3111](https://github.com/agentgateway/agentgateway/pull/3111), в релизе [v1.6.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.6.0)). Приятно видеть, как быстро community подхватило это и реализовало и в agentgateway, и в NetBird. Немного даже горжусь собой.

## Центральный agentgateway отвечает за вход, ключи и журнал

Центральный шлюз это agentgateway [v1.7.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.7.0), релиз от 27 октября 2026. Он стоит на виртуальной машине в mess.systems lab и делает четыре вещи.

- Пускает людей через Keycloak (SSO). В документации agentgateway для этого есть [политика OIDC](https://agentgateway.dev/docs/standalone/latest/documentation/configuration/security/authentication/oidc/), она принимает и вход из браузера, и запросы с Bearer-токеном, а [отдельная страница про Keycloak](https://agentgateway.dev/docs/standalone/latest/integrations/auth/keycloak) описывает защиту MCP-серверов.
- Пускает агентов по ключам API с ролью. У ключа в [метаданных](https://agentgateway.dev/docs/standalone/main/documentation/configuration/security/authentication/apikey-authn/) хранится роль, а по ней строятся [правила доступа на CEL](https://agentgateway.dev/docs/kubernetes/latest/llm/rbac/).
- Отправляет трейсы в Langfuse. [Документация](https://agentgateway.dev/docs/standalone/latest/integrations/llm/observability/langfuse/) описывает экспорт по OpenTelemetry через OTLP по HTTP.
- Подключает модели как [OpenAI-совместимые провайдеры](https://agentgateway.dev/docs/kubernetes/main/llm/providers/openai-compatible). Для llama.cpp отдельного встроенного движка нет, он идёт тем же путём, как обычный OpenAI-совместимый backend.

## Второй шлюз стоит на узле с одной RTX 4090

Отдельный узел с одной RTX 4090 на 24 ГБ. На нём тоже agentgateway, рядом llama.cpp в контейнере, образы закреплены по тегу и digest. Одна карта держит один чекпойнт за раз, а между Qwen3.8-27B и Inkling 2 Mini я переключаюсь пресетами.

Образы llama.cpp у моделей разные. Qwen3.8-27B я запускаю в образе `server-cuda-b10603`. Inkling 2 Mini я запускаю в образе `ghcr.io/ggml-org/llama.cpp:server-cuda-b12921`, тег [b12921](https://github.com/ggml-org/llama.cpp/releases/tag/b12921) от 2 декабря 2026, помеченный как pre-release. Поддержка Inkling 2 Mini появилась раньше, в PR [#32694](https://github.com/ggml-org/llama.cpp/pull/32694), влитом сразу после выхода модели, так что этот тег её уже содержит.

**Inkling 2 Mini** от Thinking Machines Lab выходит под Apache 2.0. По [карточке модели](https://thinkingmachines.ai/model-card/inkling-2-mini/) в ней 26.4B параметров, на один проход приходится 3.4B активных, а средние 12 слоёв модель прогоняет трижды, поэтому эффективно получается 5.4B на токен. Это looped MoE, она принимает текст и картинки, а глубина рассуждений задаётся параметром reasoning_effort ([карточка GGUF](https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF)). Я запускаю веса `Inkling-2-Mini-IQ4_NL.gguf` из [репозитория ggml-org](https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF) (квант IQ4_NL, 17.6 GB) и проектор [mmproj-Inkling-2-Mini-Q8_0.gguf](https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF/blob/main/mmproj-Inkling-2-Mini-Q8_0.gguf). Для Inkling ещё заданы ubatch 512 и mmproj.

**Qwen3.8-27B** по [карточке](https://huggingface.co/Qwen/Qwen3.8-27B) это модель с визуальным энкодером, нативный контекст у неё 262 144 токена. Я запускаю файл `Qwen3.8-27B-UD-Q4_K_M.gguf` (Unsloth Dynamic) из [репозитория unsloth](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF), без mmproj, поэтому у меня она работает только с текстом, хотя сама модель vision-language. Вызовы инструментов (tool calls) проверены. У Qwen ещё включён spec-type draft-mtp. Qwen3.8-27B у меня следующий на очереди для дальнейшей проверки.

## Обе модели я запускаю с контекстом 128K

Параметры запуска у обеих моделей одинаковые: `-c 131072`, `--parallel 1`, `cache-type-k` и `cache-type-v` в q8_0, flash-attn включён, `n-gpu-layers 99`. Это моя настройка: я запускаю обе модели с контекстом 128K. Паспорт у моделей другой: у Inkling до 1M токенов ([карточка модели](https://thinkingmachines.ai/model-card/inkling-2-mini/)), у Qwen3.8-27B 262 144 нативно и до 1 000 000 с масштабированием.

Замеры на этой 4090 за 2 декабря: Inkling 2 Mini при 128K и q8_0 для KV занимает около 20.6 ГиБ VRAM и выдаёт около 95 токенов в секунду. Инструменты, vision и reasoning_effort я проверил. Для исходного чекпойнта (около 20 GB в NVFP4 и MXFP8) авторы [рекомендуют 32 GB VRAM и больше](https://thinkingmachines.ai/model-card/inkling-2-mini/). Квантованный GGUF на 17.6 GB вместе с KV-кэшем на 24 ГБ помещается, это видно по тем же 20.6 ГиБ.

Inkling 2 Mini у меня также работает в [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness): там она рисует презентации через плагин для презентаций. Харнесс показывает около 83 токенов в секунду. Это отдельный замер на 2 декабря, не те же примерно 95 ток/с в llama.cpp.

## Шлюзы разговаривают по HTTPS с собственным корневым CA

Центральный шлюз ходит ко второму по HTTPS. Сертификаты выпускает внутренний CA на [step-ca](https://smallstep.com/docs/step-ca/). В настройках модели на центральном шлюзе указан свой корневой CA. В agentgateway такой корневой сертификат [заменяет системный набор только для этого backend](https://agentgateway.dev/docs/standalone/latest/configuration/security/backend-tls/), поэтому системное хранилище доверия я не трогаю. Ключ для узла лежит в OpenBao.

## Облако подключено за тем же центральным шлюзом

За центральным шлюзом стоят ещё две ветки: облачный GPU-инференс с почасовой оплатой, который сам останавливается, когда запросов нет, и облачные модели через OpenAI-совместимый API. Для агентов это тот же адрес в NetBird Agent Network.

## Inkling 2 Mini на 4090 идёт через llama.cpp

Inkling 2 Mini на 4090 я запускаю через llama.cpp. vLLM на этой карте я не пробовал: карта занята llama.cpp.

Day-0 образ vLLM для Inkling 2 Mini, `vllm/vllm-openai:inkling-2-mini` от 20 ноября, по [блогу vLLM](https://vllm.ai/blog/2026-11-20-inkling2-mini) рассчитан на Blackwell, Hopper и DGX Spark. 27 ноября в main влит [PR #69165](https://github.com/vllm-project/vllm/pull/69165): он добавляет Inkling 2 на Ampere и Ada. В образ от 20 ноября и в релиз это не вошло. Последний релиз vLLM на момент проверки это [v0.34.0 от 16 ноября](https://github.com/vllm-project/vllm/releases), поэтому эту поддержку можно взять в nightly после 27 ноября. Я её не проверял.

## У каждого должна быть своя лаборатория

В наше время у каждого должна быть своя лаборатория, потому что из лабораторий потом вырастают масштабируемые проекты. Всех призываю строить лаборатории, которые повторяют контур проектов, то есть со всей корпоративной обвязкой: SSO, логирование, трейсы, бэкапы и всё остальное.

## Пока так

Я знаю, что два шлюза работают, что на одной 4090 по одному чекпойнту за раз идут Qwen3.8-27B и Inkling 2 Mini, и что цифры выше это замеры 2 декабря. А какой у вас опыт с Inkling 2 Mini?

Для компании это значит, что вход, ключи и журнал запросов собраны в одном месте, а модели за ним можно менять без смены адреса для агентов.
