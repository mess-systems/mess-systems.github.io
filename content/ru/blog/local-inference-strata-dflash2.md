---
title: "Qwen4-35B-A3B с DFlash2 на RTX 4080 16 ГБ: замеры Strata до 250K контекста"
date: 2026-12-18T20:00:00+03:00
weight: 26
description: "Техническая заметка: запуск Qwen4-35B-A3B в форке Strata от JetBrains со спекулятивным декодированием DFlash2 на потребительской RTX 4080 16 ГБ. Скорость prefill и decode, TTFT, needle-in-a-haystack до ~250K токенов и практическая проверка в OpenCode."
---

## Что проверял

Я запустил Qwen4-35B-A3B на одной потребительской видеокарте RTX 4080 16 ГБ через форк Strata от JetBrains со спекулятивным декодированием DFlash2. Замерил скорость на коротких задачах и на длинном контексте до ~250K токенов, проверил поиск факта в длинном тексте (needle-in-a-haystack).

## Стенд

- Видеокарта: NVIDIA GeForce RTX 4080 16 ГБ (драйвер 620.85.02, CUDA 13.5). Рабочий стол во время замеров был активен, до запуска свободно около 12.7 GiB VRAM.
- Процессор: AMD Ryzen 9 9950X (16 ядер / 32 потока).
- Системная RAM: 62 GiB.
- ОС: CachyOS Linux (ядро 7.3.9), для проверки в OpenCode использовался [Bun](https://bun.sh) 1.4.5.

## Стек

- Движок: форк [Strata](https://github.com/JetBrains-Hardware/Strata) от JetBrains, релиз [junie-0385cd90c](https://github.com/JetBrains-Hardware/Strata/releases/tag/junie-0385cd90c).
- Модель: [Qwen4-35B-A3B в GGUF от Unsloth](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), квант `UD-Q3_K_XL` (2 шарда).
- Спекулятивное декодирование: [Qwen4-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2), лаунчер подтягивает его сам.
- Пресет: `--tier 12gb --no-vision`.

Контекст от JetBrains: [статья о Qwen4-35B в Junie Local](https://blog.jetbrains.com/junie/2026/12/qwen4-35b-junie-local/), [пост «Junie Local: smarter, faster»](https://junie.jetbrains.com/blog/junie-local-smarter-faster/), [страница Junie Local](https://junie.jetbrains.com/local).

## Запуск

```bash
./run-strata.sh <path-to-UD-Q3_K_XL-dir> --dflash2 --no-vision --tier 12gb
```

Команда поднимает OpenAI-compatible API `/v1/chat/completions` на порту `19238`.

## Что включает `--tier 12gb`

| Параметр | Значение | Смысл |
|---|---|---|
| `--max-context` | 311296 | нативные 262 144 токена без YaRN плюс ~49K на ответ |
| `--kv` | int8 | 1056 байт на токен по 13 attention-слоям гибридной архитектуры, ~4 GiB pinned RAM на полные 311K контекста |
| `--kv-resident` | 16384 | свежие 16K токенов KV-кэша в VRAM, остальное в pinned RAM |
| `--resident-experts` | вкл. | то же разделение для экспертов MoE |

## Короткий контекст (холодные прогоны)

| Задача | Вход -> выход, tok | Prefill, tok/s | Decode, tok/s | TTFT, с | Acceptance DFlash2 |
|---|---|---|---|---|---|
| Парсер ISO 8601 | 68 -> 2989 | 125.4 | 257.6 | 0.56 | 0.67 |
| Кодинг | 94 -> 2048 | 371.5 | 237.7 | 0.22 | 0.62 |
| Проза | 74 -> 2048 | 339.3 | 185.5 | 0.19 | 0.45 |
| Длинный контекст 18K | 17922 -> 111 | 6365.3 | 206.7 | 2.84 | 0.53 |

- Парсер ISO 8601: все тест-кейсы пройдены.
- Кодинг: на повторе с лимитом 4096 токенов reasoning занял 3089 токенов, decode держался около 240 tok/s.
- Проза: на повторе до 2790 токенов decode 196 tok/s, acceptance 0.47.
- 18K: needle-in-a-haystack, игла найдена точно.

## Длинный контекст (needle-in-a-haystack)

| Контекст | Токены | Prefill, tok/s | TTFT, с | Decode, tok/s | Acceptance | Пик VRAM, MiB | Поиск факта |
|---|---|---|---|---|---|---|---|
| 64K (cold) | 65528 | 6294.7 | 10.45 | 150.8 | 0.60 | 15563 | exact |
| 128K | 111405 + 19659 cached | 5793.3 | 19.29 | 237.0 | 0.74 | 15632 | exact |
| ~250K | 242478 + 19659 cached | 5169.7 | 47.00 | 188.5 | 0.58 | 15721 | exact |

На ~250K запас VRAM около 272 MiB, RSS процесса 25.2 GiB, свободной RAM около 32 GiB.

## Что видно по цифрам

- Decode на всех прогонах от 150.8 до 257.6 tok/s.
- Acceptance DFlash2 выше на коде (0.62-0.67) и ниже на прозе (0.45-0.47).
- Prefill на длинном контексте от 5169.7 до 6365.3 tok/s, TTFT на ~250K составил 47 с.
- Пик VRAM на всех длинных прогонах держался в пределах 16 ГБ карты, игла найдена точно на 18K, 64K, 128K и ~250K.

## Практическая проверка в OpenCode

Локальный сервер Strata (`Qwen4-35B-A3B` `UD-Q3_K_XL` + `DFlash2`, `--tier 12gb` на RTX 4080 16 ГБ) подключил в [OpenCode](https://opencode.ai) с параметрами `context: 262144`, `output: 16384`, `tool_call: true`, `reasoning: true`.

В одной сессии на два запроса модель сначала собрала сводку по системе через параллельные shell-команды, а затем с нуля создала, запустила и проверила веб-приложение мониторинга машины на [Bun](https://bun.sh) 1.4.5 без внешних зависимостей. Шаг сборки, запуска и проверки приложения занял 1 мин 39 с при скорости 253.2 tok/s (по ощущениям при такой скорости генерации проходит меньше минуты, всё работает очень быстро и чисто).

Метрики сессии в OpenCode:

- скорость генерации на шаге Build: 253.2 tok/s;
- объём контекста к концу сессии: 43.4K токенов (17% от лимита 256K);
- попадание в кэш префикса: 99.5%.

Что получилось с первой попытки:

- сервер `server.ts` на Bun с кэшированием сбора метрик на 1 с, таймаутами и fallback для внешних утилит (`nvidia-smi`, `docker`) и проверкой path traversal (`/../server.ts` вернул 404);
- фронтенд на чистом HTML/CSS/JS (`index.html` 4.6 КБ, `style.css`, `app.js`), 8 карточек (CPU, GPU, Memory, Storage, Network, Docker, System, Top processes), опрос `/api/system` каждые 2 секунды с обновлением DOM без перерисовки полос;
- сервис поднялся на порту 3000, прошёл проверки `/api/health`, `/api/system` и статики с HTTP 200.

В агентском цикле с вызовом инструментов связка отработала быстро и стабильно, как рабочий локальный вариант для повседневных задач в OpenCode.

## Впечатления и респект команде JetBrains

Отдельная благодарность ребятам из JetBrains за [Strata](https://github.com/JetBrains-Hardware/Strata) и работу над [Junie Local](https://junie.jetbrains.com/local). Очень интересно наблюдать за тем, что у них сейчас происходит (подробности в их блоге: [статья о Qwen4-35B в Junie Local](https://blog.jetbrains.com/junie/2026/12/qwen4-35b-junie-local/) и [пост «Junie Local: smarter, faster»](https://junie.jetbrains.com/blog/junie-local-smarter-faster/)) и с какой скоростью локальные модели начинают работать на обычной десктопной видеокарте.

Параллельно тестирую их LLM [Mellum 2.1 Thinking](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF) (`Q4_K_M`) на Kotlin-проектах. В OpenCode на задаче с Kotlin/Native и WebAssembly модель отработала за 1 мин 8 с на скорости 143.9 tok/s (контекст 78.2K, cache hit 99.8%), и результат тоже очень достойный. Браво команде, буду продолжать тестировать.

## Ссылки

- [Strata](https://github.com/JetBrains-Hardware/Strata) и релиз [junie-0385cd90c](https://github.com/JetBrains-Hardware/Strata/releases/tag/junie-0385cd90c)
- [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)
- [incoai/Qwen4-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2)
- [JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF)
- [Qwen4-35B в Junie Local (блог JetBrains)](https://blog.jetbrains.com/junie/2026/12/qwen4-35b-junie-local/)
- [Junie Local: smarter, faster](https://junie.jetbrains.com/blog/junie-local-smarter-faster/)
- [Junie Local](https://junie.jetbrains.com/local)
- [OpenCode](https://opencode.ai)
- [Bun](https://bun.sh)
