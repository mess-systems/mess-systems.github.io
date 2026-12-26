---
title: "V100 16 ГБ и локальный инференс: результаты замеров"
date: 2026-12-16T14:00:00+03:00
weight: 25
description: "Техническая заметка: скорость современных открытых моделей на подержанной Tesla V100 16 ГБ, влияние движка, размещения в памяти, черновиков и второй карты по сети."
---

*Продолжение заметки [«V100 за $400 и локальный инференс: идея, гипотеза и план замеров»](https://mess.systems/ru/blog/local-inference-v100/) от 11 декабря 2026 года. Там были расчёты, гипотеза и план. Здесь результаты замеров.*

## Обновление от 27 декабря 2026 года

В комментарии к [статье JetBrains о Inkling-2-Mini с контекстом 500k на видеокарте 16 ГБ](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/) была ссылка на эту заметку и сказано, что [форк llama.cpp от JetBrains](https://github.com/JetBrains-Hardware/llama.cpp) в сборке под sm_70 на V100 медленнее обычного [llama.cpp](https://github.com/ggml-org/llama.cpp). Причина описана ниже, в разделе «Другие движки»: ядра в сборке есть, но на Volta не выбираются, и внимание считается на процессоре. Дальше описано, что было сделано после этого.

Работа шла в [форке PavelMessSystems/llama.cpp](https://github.com/PavelMessSystems/llama.cpp), задача [Volta (sm_70) support for KVQ decode and Inkling relative-bias flash attention](https://github.com/PavelMessSystems/llama.cpp/issues/1). Причина там записана так: [Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) передаёт в flash attention смещение относительной позиции (relative-position bias) даже при выключенном KVQ. Выбор ядра flash attention требовал для этого MMA архитектуры Turing (`fattn.cu`), а бэкенд KVQ отвергал любую видеокарту без MMA архитектуры Ampere (`kvq-attn.cu`).

Патч добавляет путь KVQ для Volta и направляет Inkling на ядра Volta (vec и MMA-f16). Пути для Turing и более новых архитектур не менялись. Изменение заняло 4 файла, +139/−24. В `test-backend-ops` добавлены более длинные CUDA-тесты: прежние останавливались на 2048 ключах, ниже порога decode в 4096 ключей. Прошли 291/291 случаев relative-bias и 84/84 случаев LSE, эквивалентность KVQ на CPU и GPU прошла для голов размерности 128 и 256. Итоговые числа записаны в [комментарии к issue #1](https://github.com/PavelMessSystems/llama.cpp/issues/1#issuecomment-8105075844). Код лежит в ветке [`volta-sm70`](https://github.com/PavelMessSystems/llama.cpp/tree/volta-sm70), изменения видны в [сравнении с веткой `inkling2-mini-500k`](https://github.com/PavelMessSystems/llama.cpp/compare/inkling2-mini-500k...volta-sm70).

Без KVQ, Inkling-2-Mini UD-Q3_K_XL, глубина 32 768, KV-кэш q8_0:

| Сборка | pp512, ток/с | tg128, ток/с |
|---|---:|---:|
| Базовый форк, внимание на процессоре | 10,67 | 3,87 |
| Обычный llama.cpp, более ранний записанный прогон | 762,85 | 52,53 |
| `volta-sm70`, итоговая сборка | 964,62 | 53,23 |

С включённым `--kvq` на V100 16 ГБ, та же модель, полные промпты, 128 сгенерированных токенов ([issue #5](https://github.com/PavelMessSystems/llama.cpp/issues/5) и [комментарий с результатами](https://github.com/PavelMessSystems/llama.cpp/issues/5#issuecomment-8105076582)):

| Глубина | Prefill, ток/с | Decode, ток/с | Пик VRAM, МиБ | Пик RSS на хосте, МиБ | Needle |
|---|---:|---:|---:|---:|---|
| 32 768 | 1 437,88 | 35,35 | 14 393 | 2 182 | найден |
| 131 072 | 1 118,85 | 22,97 | 14 407 | 4 207 | найден |
| 393 216 | 709,40 | 13,37 | 14 743 | 9 614 | найден |
| 500 000 | 617,09 | 11,10 | 15 107 | 11 817 | найден |

Needle здесь случайный шестизначный код, помещённый в середину промпта. На глубине 500 000 prefill занял 13 мин 30 с, RSS на хосте около 12 ГБ. Needle показывает, что код на этих глубинах находится; качество рассуждения на длинном контексте этим не проверялось.

Обычный llama.cpp на этой карте быстрый, но без двухуровневого кэша контекст 393 216 не поместился: не хватило около 6,5 ГБ под кэш (раздел «Длинный контекст» ниже). С двухуровневым кэшем и путём для Volta на V100 16 ГБ работает контекст 500 000 токенов.

Пока не сделано: сравнение perplexity до и после патча, `skills/code-review/SKILL.md` и локальный CI (чек-лист в [issue #1](https://github.com/PavelMessSystems/llama.cpp/issues/1)), контрольный прогон на Ampere, пока проверена только V100 ([issue #4](https://github.com/PavelMessSystems/llama.cpp/issues/4)). Проверка модели для KVQ не пропускает Qwen4-35B-A3B: она принимает только архитектуры `qwen35` и `inkling2` ([issue #3](https://github.com/PavelMessSystems/llama.cpp/issues/3)).

## Условия

Замеры шли на домашнем сервере: два Xeon E5-2696 v3, 128 ГБ DDR4 ECC, два узла памяти (NUMA), Tesla V100 SXM2 16 ГБ на плате-переходнике PCIe 3.0 x16, подключённая к узлу 1. Ubuntu 24.04.5, драйвер NVIDIA 580.196.07, CUDA 12.9. Основной движок llama.cpp сборки 6b6061a68, собранный под sm_70. Кроме него проверялись ik_llama.cpp 294604fa, форк llama.cpp от JetBrains 77ca8d5 и Strata 16d6fc8, все в сборке под sm_70. Вторая карта в сетевых опытах: RTX 4080 16 ГБ на отдельной машине, около 2,9 ГиБ её памяти занимает рабочий стол.

![Схема замеров](/blog/v100-measurement-setup.png)

План замеров был расписан на девять этапов. Все этапы выполнены за три календарных дня, 14-16 декабря 2026 года.

Скорость измерялась в основном программой llama-bench: pp означает обработку запроса (prompt processing), tg означает генерацию токенов. Ответ проверялся одной задачей: модель пишет на Python функцию, которая переводит длительность в формате ISO 8601 (например, «P3DT4H5M») в секунды, и код запускается на нескольких примерах. Это одна задача, поэтому её результат говорит о скорости и о прохождении этой задачи, а качество модели в целом по нему не оценивается.

## Что измерялось относительно плана

| Фаза плана | Что получилось в замерах |
|---|---|
| A. V100 одна: Qwen4 и Inkling UD-Q3_K_XL | Выполнено. Qwen4 измерялся в кванте UD-IQ4_XS с частью экспертов в оперативной памяти. Кроме них измерялись другие скачанные модели |
| B. 4080 одна | В этих замерах отдельного прогона на 4080 нет. Прежний замер на 4080 приведён в [первой заметке](https://mess.systems/ru/blog/local-inference-v100/) |
| C. Пара карт, разбиение по слоям | Пара собрана по сети через RPC-бэкенд llama.cpp: V100 в сервере, 4080 в основной машине. Разбиение по слоям между двумя картами в одной машине не измерялось |
| D. Качество на фиксированном наборе задач | Набор задач не собирался. Ответы проверялись одной задачей разбора длительности ISO 8601 |

## Модели на одной V100

| Модель | Квант и размещение | pp512 / tg128, ток/с | Проверочная задача |
|---|---|---|---|
| Inkling-2-Mini | UD-Q3_K_XL, целиком на GPU | 1297 / 64,9 | прошла |
| Qwen4-35B-A3B | UD-IQ4_XS, эксперты 12 слоёв в RAM | 628 / 53,6 | прошла |
| Qwen4-35B-A3B на ik_llama.cpp | то же | 638 / 58,6 | прошла |
| Inkling-2-Mini | UD-Q4_K_XL, эксперты 4 слоёв в RAM | 717 / 43,5 | не прошла и при лимите 24576: функция отвергает «P1W» |
| Qwen3.8-3.6-27B blend | IQ4_XS, целиком на GPU | 835 / 41,6 | прошла |
| Gemma 4 26B-A4B | UD-IQ4_XS, целиком на GPU | 3262 / 112,8 | при лимите 3000 ответ оборвался; при 24576 прошла |
| Nemotron-3.5-Lightning | IQ4_XS, эксперты 8 слоёв в RAM | 1062 / 98,8 | при лимите 3000 кода не было; при 24576 прошла |
| Mellum2.1 Thinking | Q4_K_M, целиком на GPU | 3949 / 211,7 | функция отвергает недели («P1W») |
| Hy4-flash (219B) | IQ2_XXS, эксперты в RAM | 94 / 8,3 | за 3000 токенов функция не собрана |

Ожидание из первой заметки для одной V100 было около 40-50 ток/с для Qwen4 в Q4_K_XL с MTP и около 40-60 ток/с для Inkling Q3. Измерено 53,6 ток/с для Qwen4 в UD-IQ4_XS без черновиков и 64,9 ток/с для Inkling Q3. Кванты и условия отличаются от расчётных, поэтому это сравнение порядка величин.

На этапе 4 девять моделей проверялись с лимитом 3000 токенов, и у семи из них ответ оборвался на этом лимите. При повторе с лимитом 24576 Gemma 4 26B, Sage-A1.5 и Lightning дошли до конца и прошли задачу. Самые быстрые маленькие модели (Mellum около 212 ток/с, Nano около 199, Agents-A1 около 175) в этой задаче ошиблись в разборе длительности. Результат одной задачи, особенно с коротким лимитом токенов, мало говорит о качестве модели, поэтому решения по моделям по этим проверкам здесь не приводятся.

## Спекулятивное декодирование

Черновик (отдельная маленькая модель DSpark или DFlash либо встроенная голова MTP) ускорил генерацию в 1,1-1,7 раза там, где он поместился в память рядом с основной моделью:

| Основная модель и черновик | Без черновика → с черновиком, ток/с |
|---|---|
| Inkling Q3 + DSpark | 62,4 → 79,5 |
| 27B blend + DFlash2 | 40,9 → 58,9 |
| Qwen3.6-27B, MTP | 41,4 → 68,7 |
| GigaChat4, MTP | 35,4 → 53,4 |
| Bolt + DFlash | 109,5 → 152,6 |

У Inkling Q4 черновик не поместился рядом с самой быстрой настройкой выгрузки. При большей выгрузке он дал 32,3 ток/с, а без черновика при быстрой настройке было 41,7. У Lightning с MTP при 12 слоях экспертов в RAM вышло 84,3 ток/с, а без черновика при 8 слоях 98,8.

## Размещение в памяти NUMA

14 декабря Qwen4 с экспертами 12 слоёв в RAM на узле видеокарты давала около 42 ток/с, на другом узле около 54. В тот момент на узле видеокарты было свободно около 2,2 ГБ, и параллельно шла сборка. 15 декабря чистый повтор при свободной памяти на обоих узлах дал обратную картину: узел видеокарты, 18 потоков, 54,3 ток/с; другой узел, 18 потоков, 41,5 ток/с.

По этой матрице генерация зависит от узла, на котором работают потоки процессора, а обработка запроса от узла, где лежит память экспертов. Это рабочая гипотеза, счётчиками контроллера памяти она не проверялась. Для Qwen4 выбраны узел видеокарты и 18 потоков.

Модель 125B занимает около 52 ГиБ, а в узле видеокарты около 64 ГБ. Если разрешить памяти переходить на другой узел (режим preferred=1), генерация на обычном llama.cpp выросла примерно с 14 до 17-18 ток/с.

## Длинный контекст

Inkling Q3 с кэшем q8_0: на 32 768 токенов pp512 763 и tg128 52,5 ток/с. Контекст 131 072 загружается, но со стандартным размером пакета не хватило памяти под рабочий буфер; с пакетом 256 обработка 342 ток/с, генерация 40,8 ток/с. Контекст 393 216 не поместился: не хватило около 6,5 ГБ под кэш. У Qwen4 при экспертах 12 слоёв в RAM загружался контекст до 110 592 токенов, при 16 слоях до 208 896. Это проверка загрузки, скорость и качество на такой длине не измерялись.

## Другие движки

**Форк llama.cpp от JetBrains**, сборка 77ca8d5 под sm_70, Inkling Q3:

| Глубина | Обычный llama.cpp, pp / tg | Форк, pp / tg |
|---|---|---|
| 0 | 1294 / 59,8 | 265 / 42,9 |
| 8 192 | 1045 / 56,9 | 43,6 / 12,3 |
| 32 768 | 763 / 52,5 | 10,7 / 3,9 |

Ядра двухуровневого кэша и внимания в сборке есть, но не выбираются: двухуровневое внимание включается начиная с Ampere, а внимание с таблицей позиций этой модели начиная с Turing. Поэтому внимание считается на процессоре, и на глубине 8192 медианная загрузка GPU у форка 9%. Это относится к данной сборке под sm_70.

**ik_llama.cpp**: Qwen4 на глубине 0 даёт 58,6 ток/с против 53,4 у обычного llama.cpp в той же сессии, на 8K и 32K почти столько же (49,7 против 50,1 и 47,3 против 48,3). Inkling Q3 на ik медленнее: 52,8 против 59,7 на глубине 0 и 43,9 против 56,9 на 8K; на 32K контекст в ik не создался.

## Модель 125B и Strata

Qwen3.8-Flash-Next, UD-IQ3_XXS, 83,6 ГБ.

| Настройка | 4K | 16K | 32K |
|---|---:|---:|---:|
| Обычный llama.cpp, preferred=1, генерация, ток/с | 17,4 | 17,9 | 17,3 |
| Strata с MTP, повторяющаяся фраза, ток/с | 42,0 | 35,9 | 47,9 |
| Strata без файла MTP, только lookup, повторяющаяся фраза, ток/с | 53 | 80 | 100 |

На обычных запросах с MTP: код 36,4 ток/с (принято 52% черновиков), текст 34,5 ток/с (принято 53%). На повторяющейся фразе принимается около 95% черновиков, поэтому скорость на ней выше, чем на обычном тексте. Полностью выключить черновики у этого пакета нельзя: он требует глубину черновика не меньше 2, и долю черновиков в скорости пока не отделить. Проверочная задача на Strata: функция отвергла «P1W».

Модель 125B и движок Strata остаются в работе.

## Strata на Qwen4 Compact и Inkling

| Модель на Strata | 512 | 4K | 16K | 32K |
|---|---:|---:|---:|---:|
| Qwen4 Compact с MTP, повторяющаяся фраза | 162 | 131 | 132 | 136 |
| Qwen4 Compact без MTP, повторяющаяся фраза | 92 | 90 | 90 | 89 |
| Inkling Q3, черновики выключены | 70,6 | 67,9 | 63,9 | 59,6 |
| Inkling Q4, файл больше карты | 46,6 | 56 | 51 | 18 |

Qwen4 Compact на обычных запросах с шаблоном чата: код около 100 ток/с, текст около 84 ток/с. Strata Qwen4 Compact и наш Qwen4 UD-IQ4_XS это разные файлы и разные кванты, поэтому их скорости напрямую не сравниваются. Наш Qwen4 UD-IQ4_XS на Strata не запускался. Inkling Q3 на обычном llama.cpp давал около 64,9 ток/с на том же файле.

## Две карты по сети

**Этап 8.** Qwen4 UD-IQ4_XS, эксперты 12 слоёв в RAM, равное деление по слоям между V100 и 4080:

| | pp512 | tg128 |
|---|---:|---:|
| Одна V100 | 628 | 53,6 |
| V100 + 4080 по сети | 288,6 | 28,3 |

Причина замедления не установлена. Qwen4 помещается на одну V100 с частью экспертов в RAM, поэтому этот этап измерял цену деления.

**Этап 9.** Плотная Qwen3.8-27B Q8_0, 27,05 ГиБ:

| Настройка | pp | tg |
|---|---:|---:|
| Одна V100, все слои | не загрузилась | не загрузилась |
| Одна V100, 32 слоя на GPU | 204 | 0,98 |
| Две карты, запрос 512 | 933 | 23,3 |
| Две карты, запрос 4096 | 989 | 23,0 |

Контекст 16K и 32K на паре не поместился: на 4080 не хватило 599 и 896 МиБ. Inkling Q4 на паре при равном делении не загрузился: на V100 запрашивался один буфер на 15,49 ГиБ, который не делится между картами. Пинг между машинами был 1,17 мс на этапе 8 и 0,27 мс на этапе 9.

Общая память двух карт дала выигрыш там, где модель не помещается в одну карту: около 23 ток/с против примерно 1 ток/с, когда часть слоёв той же модели считает процессор.

## Уровень рассуждения

Qwen4, одна и та же задача, лимит 24576, temperature 0:

| Уровень | Результат задачи | Токены рассуждения | Токены ответа | Время |
|---|---|---:|---:|---:|
| low | функция отвергла сам пример «P3DT4H5M» | 1455 | 1221 | 67 с |
| high | прошла, 7 тестов | 1637 | 1035 | 67 с |

Для сравнения есть число из внутреннего бенчмарка JetBrains: Qwen4 LOW 57,0% против XHIGH 49,0%. Это их измерение, здесь оно не повторялось. Наш прогон сделан на одной задаче и на уровнях low и high, поэтому он этот результат не подтверждает и не опровергает.

## Выводы

- На одной V100 16 ГБ модели MoE работают со скоростью 50-65 ток/с: Qwen4-35B-A3B 53,6 ток/с на llama.cpp и 58,6 на ik_llama.cpp, Inkling Q3 64,9 ток/с.
- Движок и размещение в памяти заметно меняют скорость. Strata дала модели 125B 36-48 ток/с на повторяющейся фразе и 34-36 на обычных запросах против 17-18 на обычном llama.cpp. Привязка к узлу памяти для Qwen4 меняет генерацию с 41,5 до 54,3 ток/с.
- Черновики ускоряют генерацию в 1,1-1,7 раза, если помещаются в память. Доля принятых черновиков зависит от текста.
- Две карты по сети полезны для модели, которая не помещается в одну карту.
- Сборка движка под старую архитектуру может не выбрать имеющиеся ядра, как в сборке форка JetBrains под sm_70.

## Дальше

Эти замеры были первым подходом. Они показали, какие модели и движки работают на V100 и с какой скоростью. Качество при этом проверялось одной задачей, разбором длительности ISO 8601.

Дальше нужна настоящая методика оценки качества: взять готовые формальные методики оценки или собрать свою. Для этого стоит посмотреть на реальные повседневные задачи и выбрать те, которые можно превратить в бенчмарк с понятным признаком правильного результата, собрать из них повторяемый набор и прогнать на нём модели, которые показали себя хорошо по скорости. Начало уже есть: лаборатория оценки локальных моделей, заведённая 22 ноября с той же целью.

Технические вопросы остаются вторым планом, после методики: место на диске, длинный контекст на двух картах, Inkling по сети с другим делением, движки Colibri и Avalon.

## Источники и проекты

**Движки**

- [llama.cpp](https://github.com/ggml-org/llama.cpp), основной движок, сборка [6b6061a68](https://github.com/ggml-org/llama.cpp/commit/6b6061a68). Скорость измерялась программой [llama-bench](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md) из этого же проекта, две карты соединялись через [RPC-бэкенд](https://github.com/ggml-org/llama.cpp/blob/master/tools/rpc/README.md) llama.cpp. GigaChat4 запускался на сборке из [PR #32767](https://github.com/ggml-org/llama.cpp/pull/32767).
- [ik_llama.cpp](https://github.com/ikawrakow/ik_llama.cpp), сборка [294604fa](https://github.com/ikawrakow/ik_llama.cpp/commit/294604fa5941a2512d2cde14d8374103b9104eea).
- [Форк llama.cpp от JetBrains](https://github.com/JetBrains-Hardware/llama.cpp), ветка [inkling2-mini-500k](https://github.com/JetBrains-Hardware/llama.cpp/tree/inkling2-mini-500k), сборка [77ca8d5](https://github.com/JetBrains-Hardware/llama.cpp/commit/77ca8d537bdba8ef3216596e7c84bdebed858b76). Описание двухуровневого кэша: [статья JetBrains о Inkling-2-Mini с контекстом 500k на видеокарте 16 ГБ](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/).
- [Strata](https://github.com/Niko1221/Strata), сборка [16d6fc8](https://github.com/Niko1221/Strata/commit/16d6fc8).

**Модели**

| Модель в заметке | Карточка модели | Файл, который использовался |
|---|---|---|
| Inkling-2-Mini | [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) | [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF), UD-Q3_K_XL и UD-Q4_K_XL |
| DSpark для Inkling | | черновик DSpark Q8_0 из [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) |
| Qwen4-35B-A3B | [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), UD-IQ4_XS |
| Qwen4 Compact | | [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata) |
| Qwen3.8-3.6-27B blend | [JetBrains/Qwen3.8-3.6-27B-blend](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend) | [JetBrains/Qwen3.8-3.6-27B-blend-GGUF](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend-GGUF), IQ4_XS |
| DFlash2 для blend | [JetBrains/Qwen3.8-3.6-27B-blend-DFlash2](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend-DFlash2) | |
| Gemma 4 26B-A4B | [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it) | [unsloth/gemma-4-26B-A4B-it-GGUF](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF), UD-IQ4_XS |
| Nemotron-3.5-Lightning | [nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16) | [bartowski/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF](https://huggingface.co/bartowski/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF), IQ4_XS |
| Mellum2.1 Thinking | [JetBrains/Mellum2.1-12B-A2.5B-Thinking](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking) | [JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF), Q4_K_M |
| Hy4-flash | [tencent/Hy4-flash](https://huggingface.co/tencent/Hy4-flash) | [bartowski/Hy4-flash-GGUF](https://huggingface.co/bartowski/Hy4-flash-GGUF), IQ2_XXS |
| Sage-A1.5 | [InternScience/Sage-A1.5](https://huggingface.co/InternScience/Sage-A1.5) | [mradermacher/Sage-A1.5-i1-GGUF](https://huggingface.co/mradermacher/Sage-A1.5-i1-GGUF), IQ4_XS |
| Nano (Nemotron-3-Nano-4B) | [nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16) | [nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF), Q4_K_M |
| Agents-A1 | [InternScience/Agents-A1-4B](https://huggingface.co/InternScience/Agents-A1-4B) | [InternScience/Agents-A1-4B-Q4_K_M-GGUF](https://huggingface.co/InternScience/Agents-A1-4B-Q4_K_M-GGUF) |
| Qwen3.6-27B | [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B) | [unsloth/Qwen3.6-27B-MTP-GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-MTP-GGUF), Q4_K_S |
| GigaChat4 | [ai-sage/GigaChat4-37B-A4B](https://huggingface.co/ai-sage/GigaChat4-37B-A4B) | [ai-sage/GigaChat4-37B-A4B-GGUF](https://huggingface.co/ai-sage/GigaChat4-37B-A4B-GGUF), Q4_K_M |
| Bolt (Nemotron-3.5-Bolt-E4B) | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-BF16) | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB), Q4_K_M |
| DFlash для Bolt | [nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB-DFlash](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB-DFlash) | |
| Qwen3.8-Flash-Next (125B) | [Qwen/Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) | [unsloth/Qwen3.8-Flash-Next-GGUF](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF), UD-IQ3_XXS |
| Qwen3.8-27B | [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) | [unsloth/Qwen3.8-27B-GGUF](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF), Q8_0 |

**Сравнение уровня рассуждения**

Число JetBrains «Qwen4 LOW 57,0% против XHIGH 49,0%» взято из графика в [посте Ника Фролова (JetBrains) в LinkedIn](https://www.linkedin.com/posts/nfrolov_qwen4-35b-a3b-is-the-best-local-model-weve-activity-7535302689199452160-4Kxq) о внутреннем бенчмарке Junie Local на 100 задачах.

**Обновление от 27 декабря 2026 года**

- [Форк PavelMessSystems/llama.cpp](https://github.com/PavelMessSystems/llama.cpp), ветка [`volta-sm70`](https://github.com/PavelMessSystems/llama.cpp/tree/volta-sm70).
- [Issue #1: Volta (sm_70) support for KVQ decode and Inkling relative-bias flash attention](https://github.com/PavelMessSystems/llama.cpp/issues/1), [итоговые числа без KVQ](https://github.com/PavelMessSystems/llama.cpp/issues/1#issuecomment-8105075844).
- [Issue #5: 384K and 500K context on V100](https://github.com/PavelMessSystems/llama.cpp/issues/5), [результаты с KVQ](https://github.com/PavelMessSystems/llama.cpp/issues/5#issuecomment-8105076582).
- [Issue #3: Qwen4-35B-A3B (`qwen4exp`) is rejected by the KVQ model check](https://github.com/PavelMessSystems/llama.cpp/issues/3).
- [Issue #4: Ampere+ control run (no regression)](https://github.com/PavelMessSystems/llama.cpp/issues/4).
