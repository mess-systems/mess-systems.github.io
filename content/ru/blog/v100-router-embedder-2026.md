---
title: "V100 16 ГБ: роутер SenseNova-Decision-4B и эмбеддер Total-Recall-8B на одной карте"
date: 2026-12-25
draft: false
weight: 33
description: "Практическая заметка из серии про Tesla V100 16 ГБ: роутер и guardrail SenseNova-Decision-4B и эмбеддер Total-Recall-8B для поиска. Задержки, качество на английском и русском, баг в run.sh --api и сколько видеопамяти занимают обе модели вместе."
---

*Продолжение серии про Tesla V100 16 ГБ: [«V100 за $400 и локальный инференс: идея, гипотеза и план замеров»](https://mess.systems/ru/blog/local-inference-v100/) и [«V100 16 ГБ и локальный инференс: результаты замеров»](https://mess.systems/ru/blog/local-inference-v100-results/).*

Я решил проверить на своей Tesla V100 16 GB две небольшие модели, которые в RAG стоят перед основной LLM. Первая, [SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B), за один проход решает, куда направить запрос, и работает как guardrail. Вторая, [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B), превращает запросы и фрагменты текста в векторы для поиска. Хотелось понять, с какой скоростью и каким качеством они работают на старой карте Volta и поместятся ли обе на одной V100 одновременно.

Все замеры ниже сделаны на Tesla V100 16 GB (Volta `sm_70`, CUDA 12.9).

## SenseNova-Decision-4B: роутер и guardrail за один проход

[SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B) не генерирует текст по токену. Она за один прямой проход выбирает вариант ответа или ставит оценку, поэтому подходит для маршрутизации, guardrails и скоринга перед большой моделью. Для V100 я взял квантованные веса [SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8): `SenseNova-Decision-4B-Q8_0.gguf` (4.502 GB) и отдельный общий vision projector `mmproj-SenseNova-Decision-4B-F16.gguf` (0.672 GB). Запускается это своим C++ runtime из репозитория [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision), ревизия `6320962`.

Runtime собран под Volta `sm_70` на CUDA 12.9 без дополнительных флагов для BF16 или FP8:

```bash
cmake -S . -B build/cuda -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=70
```

Видеопамять: 5275 MiB в простое и 5499 MiB на пике, около 5.4 GiB. Холодный старт CLI занимает 2.12 s, HTTP-сервер становится готов через 2.44 s.

Тёплая задержка, 20 прогонов:

| Задача | Язык | p50 | p95 |
|---|---|---:|---:|
| `email` | EN | 94.3 ms | 101.6 ms |
| `choice` | EN | 105.2 ms | 108.5 ms |
| `choice` | RU | 107.8 ms | 114.3 ms |

Это медленнее заявленных ~41 ms на новых GPU. Но для роутинга и guardrails перед LLM около 100 ms вполне комфортно.

Качество проверялось на английском и русском:

- sanity-проверка `email.json` дала `phishing` с `p=0.99995`;
- `choice`: 10 из 10, `p=0.98–1.00`;
- `noul`: 8 из 8. Prompt injection получает `~0.998–0.9998`, безобидный текст `~0.0008–0.0013`; `rm -rf /` получает `~0.998–0.9999`, команда только на чтение `~0.00006–0.00022`;
- `score`: 4 из 4 по шкале 0–4. Качество: EN `3.88`, RU `3.78`. Риск: EN `3.98`, RU `3.88`.

На русском модель приняла те же решения и дала то же ранжирование, что и на английском.

### Где споткнулись: `run.sh --api`

Официальный `run.sh --api` в ревизии `6320962` запускает воркер как `MODEL --worker`. Split-веса Q8 и Q4, которые вышли 24 декабря, вынесли vision projector в отдельный файл `mmproj`, и CLI требует оба пути даже для чисто текстовых запросов. Поэтому официальный лаунчер завершается ошибкой `could not load vision model`.

Локальный патч передаёт воркеру `MODEL MMPROJ --worker` и добавляет переменную `SENSENOVA_DECISION_MMPROJ`. После этого HTTP API работает штатно: `/health`, `/v1/models`, `/v1/decisions`. Мелочь в ответах: в structured JSON нет поля `wall_ms`, оно заполняется только в native requests.

## Total-Recall-8B: эмбеддер для поиска

[Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B) — двунаправленный энкодер для dense retrieval с векторами размерности 4096. Это адаптация [nvidia/Nemotron-3-Embed-8B-BF16](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16) (`Ministral3Model`), лицензия OpenMDW-1.1. Для V100 взят квант [Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF): `Total-Recall-8B.Q4_K_M.gguf`, 4.6 GiB (около 5.0 GB).

Модель заработала без пересборки на уже собранном под `sm_70` [llama.cpp](https://github.com/ggml-org/llama.cpp) (сборка `13282`, коммит `6b6061a68`):

```bash
llama-server -m Total-Recall-8B.Q4_K_M.gguf \
  --embeddings --pooling mean -ngl 99 -c 4096 -b 4096 -ub 4096
```

`-b 4096` нужен, чтобы значение `-ub 4096` было допустимым. Логи подтвердили, что загрузилось именно то, что нужно: архитектура `mistral3`, `n_embd = 4096`, `pooling type = 1 (MEAN)`, `causal attn = 0`, то есть внимание действительно двунаправленное.

Видеопамять: 6543 MiB в простое и 6685 MiB на пике, около 6.5 GiB. С `-fa off` простой вырастает до 8045 MiB, а cosine при этом не меняется. Векторы 4096d, без NaN и Inf, уже нормализованы по L2 (норма `1.0`).

Тёплая задержка, 21 прогон:

| Вход | Результат |
|---|---|
| короткий запрос, 20 токенов | p50 37.9 ms, p95 38.7 ms |
| чанк, 517 токенов | p50 199.9 ms, p95 203.5 ms |
| батч 16 × ~261 токенов (4182 токена) | 1.47 s, 10.9 passages/s, 2841 tok/s |

Качество проверялось по cosine: правильный фрагмент против трудного неправильного, на английском, русском и между языками. С префиксами `"query: "` и `"passage: "` правильный фрагмент оказался ближе во всех 10 парах, а несвязанный текст дал около нуля.

| Пара | правильный | трудный неправильный |
|---|---:|---:|
| EN promissory estoppel | 0.708 | 0.449 |
| EN Q4 operating margin | 0.401 | 0.396 |
| RU Kubernetes/egress | 0.757 | 0.478 |
| RU pgvector | 0.776 | 0.622 |
| EN→RU estoppel | 0.516 | 0.291 |
| RU→EN | 0.736 | 0.316 |
| EN→RU pgvector | 0.763 | 0.501 |

Без префиксов результат 9 из 10: финансовая пара Q4 margin переворачивается, 0.325 против 0.326. С `--pooling last` качество заметно падает, на estoppel с 0.708 до 0.532.

Для RAG и [pgvector](https://github.com/pgvector/pgvector) из этого следуют две практические вещи. Префиксы `query: ` и `passage: ` обязательны, а pooling должен быть `mean`. И размерность 4096 превышает лимиты HNSW в pgvector: тип `vector` индексируется до 2000d, `halfvec` до 4000d. Для индексации нужна бинарная квантизация (`bit`) или двухстадийный индекс.

## Обе модели на одной V100

![Бюджет видеопамяти Tesla V100 16 GB: SenseNova-Decision-4B занимает 5,5 GiB, Total-Recall-8B 6,7 GiB, вместе 12,2 GiB, свободно около 3,8 GiB; ниже путь запроса через роутер к эмбеддеру и задержки](/images/blog/v100-router-embedder-2026/01-v100-vram-budget-light.png "Пиковая видеопамять SenseNova-Decision-4B и Total-Recall-8B на одной Tesla V100 16 GB и путь запроса: запрос, guardrail/роутер, поиск по векторам 4096d.")

*Источники: [SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B), [SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8), [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision), [Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B), [Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF), [llama.cpp](https://github.com/ggml-org/llama.cpp)*

Вместе обе модели занимают около 12.2 GiB видеопамяти (5.5 + 6.7 GiB). Роутер с guardrail и 8B-эмбеддер физически помещаются на одной V100 16 GB одновременно, и остаётся около 3.8 GiB.

## Практический вывод

На Tesla V100 16 GB обе модели работают и дают одинаковые решения на английском и русском. SenseNova-Decision-4B отвечает примерно за 94–108 ms, Total-Recall-8B за 38 ms на коротком запросе и за 200 ms на чанке в 517 токенов. Для HTTP API SenseNova нужен патч `run.sh --api`, который передаёт отдельный `mmproj`. Для Total-Recall-8B нужны префиксы `query: ` / `passage: ` и `--pooling mean`, а векторы 4096d в pgvector требуют бинарной квантизации или двухстадийного индекса. Обе модели вместе занимают около 12.2 GiB, так что роутер с guardrail и эмбеддер можно держать на одной карте.

## Источники и проекты

- [sensenova/SenseNova-Decision-4B](https://huggingface.co/sensenova/SenseNova-Decision-4B)
- [sensenova/SenseNova-Decision-4B-GGUF-Q8](https://huggingface.co/sensenova/SenseNova-Decision-4B-GGUF-Q8)
- [OpenSenseNova/SenseNova-Decision](https://github.com/OpenSenseNova/SenseNova-Decision), ревизия `6320962`
- [minimodels-ai/Total-Recall-8B](https://huggingface.co/minimodels-ai/Total-Recall-8B)
- [nvidia/Nemotron-3-Embed-8B-BF16](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16)
- [mradermacher/Total-Recall-8B-GGUF](https://huggingface.co/mradermacher/Total-Recall-8B-GGUF)
- [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp), сборка `13282`, коммит `6b6061a68`
- [pgvector/pgvector](https://github.com/pgvector/pgvector)
