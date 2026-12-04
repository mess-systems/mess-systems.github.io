---
title: "HTTP 413 в цепочке agentgateway: лимит тела запроса задают на каждом звене"
date: 2026-12-04T16:46:00+03:00
weight: 17
description: "Разбор HTTP 413 «LLM request body exceeded the buffer limit» в цепочке agentgateway: лимит тела запроса задают на каждом звене, ответ формирует шлюз, когда тело не помещается в буфер."
---

**Лид:** Столкнулся с такой проблемой: DeepSeek Harness с плагином презентаций и моделью inkling-2-mini ходил через agentgateway и получал HTTP 413 с текстом «LLM request body exceeded the buffer limit». Ответ формирует шлюз: тело не поместилось в буфер, в который agentgateway читает LLM-запрос. Разбираю, на каких уровнях задаётся лимит, как он ведёт себя в цепочке шлюзов и какие значения я выставляю на каждом звене. Хосты в тексте вымышленные: `gateway.example.com` и `inference.example.com`.

## Схема

Контур такой:

1. Клиент: DeepSeek Harness с плагином презентаций, модель inkling-2-mini.
2. Основной agentgateway (`gateway.example.com`).
3. Дальше два разных пути. Один ведёт к вложенному agentgateway на inference-хосте, а за ним стоит llama.cpp. Другой ведёт к облачному провайдеру моделей.

Тело запроса раздувают картинки: они уходят в base64 и копятся в истории диалога. В [документации Hetzner Inference API](https://docs.hetzner.com/ai/inference-api/troubleshooting/error-codes/) (этот API тоже построен на agentgateway) для той же ошибки 413 сказано, что в base64 изображение примерно на треть больше исходного файла.

## Текст 413 указывает на буфер шлюза

Сообщение, которое я получил:

```text
LLM request body exceeded the buffer limit
```

Статус HTTP 413. Этот текст задан в исходниках agentgateway, в функции `request_body_too_large_response` ([`model_router.rs` тега v1.8.1](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/model_router.rs)): статус `PAYLOAD_TOO_LARGE`, сообщение именно такое. Тот же текст приводит документация Hetzner как пример ответа 413, с пометкой, что формулировки могут меняться.

У маршрутной политики буфера другой текст. Если включена `policies.buffer` и `failureMode` равен `failClosed`, шлюз при слишком большом теле отвечает 413 и строкой `request body too large`. Это описано на странице [Body buffering](https://agentgateway.dev/docs/standalone/latest/configuration/traffic-management/buffer/).

Два текста полезно различать: они указывают на разные механизмы одного продукта. Свой ответ провайдера, например «Payload Too Large», к настройкам своего шлюза уже не относится.

## Два уровня: глобальный maxBufferSize и маршрутный maxBytes

Глобальный лимит задаётся в `frontendPolicies.http.maxBufferSize`, в байтах. В схеме конфигурации и на странице Body buffering сказано: по умолчанию 2 MiB, а для запросов, которые входят в LLM-обработку, 32 MiB.

Маршрутный лимит задаётся в `policies.buffer.request.maxBytes`. Если значение не указано, берётся глобальный буфер. Рядом стоит `failureMode`: `failClosed` (по умолчанию, отвергнуть тело) или `failOpen` (буферизовать до лимита и стримить остаток).

Это два разных механизма. Политика `policies.buffer` по умолчанию выключена: шлюз стримит тела. `maxBufferSize` задаёт общий потолок для политик, которым буфер нужен, и для LLM-обработки.

## Явное значение заменяет дефолт 32 MiB

Дефолт 32 MiB для LLM появился в [v1.6.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.6.0) (2 октября 2026): раньше был 2 MiB, его подняли «for long-context prompts». Меняется поле `frontendPolicies.http.maxBufferSize`. В [v1.7.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.7.0) (27 октября 2026) этот дефолт начали применять до request-политик. До этой версии он применялся после них.

Если значение задать явно, оно заменяет оба дефолта, в том числе 32 MiB для LLM. Значение меньше 32 MiB лимит для LLM снижает. Так прямо написано в [About guardrails](https://agentgateway.dev/docs/standalone/latest/documentation/llm/prompt-guards/overview/) и в [Buffering](https://agentgateway.dev/docs/kubernetes/latest/documentation/traffic-management/buffering/) для Kubernetes. На странице Body buffering этой фразы нет.

В коде тега v1.8.1 это видно так: общий дефолт равен `2_097_152` байтам, LLM-дефолт равен `32 * 1024 * 1024`. Явный `maxBufferSize` записывается в запрос при приёме соединения. Дефолт 32 MiB подставляется, только если лимит ещё не задан.

## В цепочке каждое звено держит свой лимит

На основном шлюзе я выставил оба уровня в 134217728 байт (128 MiB) на маршруте большого тела. Запрос около 40 MiB через этот шлюз проходит.

Дальше в пути к своей модели стоит второй agentgateway: он вложен на inference-хосте перед llama.cpp. У этого звена свой буфер. Если лимит не задан, действует дефолт. В лабораторном замере отклонение начиналось примерно с 2-2,5 MiB. Это совпадает с общим дефолтом 2 MiB; дефолт 32 MiB включается, когда запрос входит в LLM-обработку. Сам llama.cpp такие тела принимает.

Иначе говоря, правка только на входном шлюзе сдвигает 413 на следующее звено. Поэтому те же 128 MiB я ставлю и на шлюзе inference-хоста.

## Что выставлять на каждом звене

На основном шлюзе и на вложенном шлюзе inference-хоста я использую одну и ту же пару полей. Хосты ниже вымышленные.

```yaml
# yaml-language-server: $schema=https://agentgateway.dev/schema/config
# Пример по документации Body buffering и frontendPolicies.http.maxBufferSize.
# 134217728 байт = 128 MiB.
frontendPolicies:
  http:
    maxBufferSize: 134217728

gateways:
  default:
    port: 8443

# Маршрут большого LLM-тела (llm-large-body).
routes:
- backends:
  - host: inference.example.com:8080
  policies:
    buffer:
      request:
        maxBytes: 134217728
        failureMode: failClosed
```

На шлюзе inference-хоста тот же фрагмент, только `host` указывает на локальный llama.cpp.

128 MiB это значение, с которым запрос 40 MiB у меня проходит. Универсальной нормой на любой контур я его не считаю.

## Облачный провайдер моделей отвечает своим лимитом

В пути к облачному провайдеру моделей я встречал ответ «Payload Too Large». Этот лимит задаёт провайдер, настройкой своего шлюза его не снять.

Публичный ориентир того же порядка: у Hetzner Inference API жёсткий лимит 32 MiB и тот же текст 413. Там решение из документации: уменьшить изображения или разнести их по нескольким запросам.

## Как понять, какое звено вернуло 413

Сначала текст ответа: `LLM request body exceeded the buffer limit`, `request body too large` или формулировка провайдера. Затем лог запросов самого agentgateway: поля `endpoint` и `http.status`. По ним видно, к какому адресу ушёл запрос и какой статус записал этот экземпляр шлюза.

Пример строки, значения вымышленные:

```text
info request gateway=default/default listener=llm route=llm-large-body endpoint=inference.example.com:8080 http.status=413 protocol=llm
```

В цепочке смотрят лог каждого звена. Строка с `http.status=413` показывает, какой экземпляр остановил запрос, а `endpoint` указывает, куда этот экземпляр его отправил.

## Буфер и ретраи бьют по памяти

С [v1.8.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.8.0) (1 декабря 2026) тела буферизуются и ретраятся вплоть до `maxBufferSize`. Раньше ретраи покрывали только тела до 64 KiB. В заметках к релизу прямо сказано, что это увеличивает расход памяти на маршрутах с ретраями, и что лимит можно снизить, чтобы расход ограничить. То же повторяет раздел [Retry requests with large bodies](https://agentgateway.dev/docs/standalone/latest/documentation/configuration/resiliency/retries/#large-bodies).

Документация по буферу добавляет ещё одно: лимит действует на каждый буферизуемый запрос, поэтому худший расход примерно равен лимиту, умноженному на число одновременных таких запросов.

Поэтому буфер я поднимаю только до рабочего значения. Картинки уменьшаю до отправки и чищу историю диалога. 128 MiB оставляю потолком для тех маршрутов, где большое тело всё же нужно.

## Что я знаю и чего нет

Знаю: 413 с этим текстом формирует agentgateway, когда тело не помещается в буфер LLM-запроса; лимит задаётся на двух уровнях; явное значение заменяет дефолт 32 MiB; в цепочке его нужно выставить на каждом звене; 128 MiB на шлюзе пропускает запрос около 40 MiB; ретраи с v1.8.0 делают большой буфер дороже по памяти.

Не сверял построчно боевой конфиг каждого экземпляра с этим текстом и не утверждаю версию шлюза на своём контуре: поведение описал по документации и по релизам v1.6.0, v1.7.0 и v1.8.0.

Как вы задаёте лимит тела, когда до модели стоит несколько шлюзов, и чем ограничиваете рост истории с картинками?

## Ссылки

- [Body buffering (standalone)](https://agentgateway.dev/docs/standalone/latest/configuration/traffic-management/buffer/)
- [Retries: large bodies](https://agentgateway.dev/docs/standalone/latest/documentation/configuration/resiliency/retries/#large-bodies)
- [About guardrails](https://agentgateway.dev/docs/standalone/latest/documentation/llm/prompt-guards/overview/)
- [Buffering (Kubernetes)](https://agentgateway.dev/docs/kubernetes/latest/documentation/traffic-management/buffering/)
- Релизы agentgateway: [v1.6.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.6.0), [v1.7.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.7.0), [v1.8.0](https://github.com/agentgateway/agentgateway/releases/tag/v1.8.0)
- Исходники v1.8.1: [`model_router.rs`](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/model_router.rs), [`llm/mod.rs`](https://github.com/agentgateway/agentgateway/blob/v1.8.1/crates/agentgateway/src/llm/mod.rs)
- [Hetzner Inference API: error codes](https://docs.hetzner.com/ai/inference-api/troubleshooting/error-codes/)
