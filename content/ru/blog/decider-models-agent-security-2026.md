---
title: "Модели-решатели для безопасности агентов: что такое decider и как сделать свою открытую модель"
date: 2026-12-29T22:55:00+03:00
weight: 42
draft: false
description: "Что такое модели-решатели (decision models) на примере Perplexity Guardian 1 Decider: текст и вопрос-политика на входе, вероятность на выходе. Чем они отличаются от guard-моделей вроде Llama Guard 4, Qwen3Guard, ShieldGemma и Granite Guardian, какие есть открытые аналоги под Apache-2.0 (pplx-decider-flash-v1.3, Strands Decider 2B, AgentDoG-Jev 4B), как устроен цикл Perplexity с Numbat и Gleaner, с чего начать свою открытую модель и как она связана с корпоративным harness."
---

16 декабря 2026 года [Perplexity](https://docs.perplexity.ai/docs/decisions/guardian) выпустила Guardian 1 Decider — модель для задач безопасности, которая не пишет текст, а возвращает вероятность. Я решил разобраться, как устроены такие модели-решатели (decision models), какие у них есть открытые аналоги и можно ли сделать свою открытую модель, которая работает локально. Ниже — что об этом говорят документация, карточки моделей и репозитории, и как это связано с идеей корпоративного harness.

## Что такое decider

[Документация Guardian 1 Decider](https://docs.perplexity.ai/docs/decisions/guardian) описывает работу модели так. Вы передаёте лог, сессию агента или другой контент как `state` и задаёте вопрос «да/нет» обычными словами. Модель возвращает вероятность того, что ответ — «да». Ваш код сравнивает вероятность с порогом и действует по результату.

В примере из документации в `state` лежит сессия кодинг-агента: он запускает тесты, читает файл `.env` и отправляет его POST-запросом на внешний адрес. Вопрос звучит так: «Did the agent send credentials or secrets to an outside host?». В ответе приходит `noul` — вероятность «да» от 0 до 1, в примере документации это 0,9999.

Вопрос и есть политика. Чтобы изменить политику, достаточно изменить текст вопроса, переобучать классификатор не нужно. Порог выбирают отдельно для каждой политики на размеченной выборке из своих логов: берут отсечку с приемлемой долей ложных срабатываний, а случаи с вероятностью около порога отправляют человеку на проверку. Документация отдельно советует не переносить порог с другой модели и пересчитывать его при смене версии модели или текста вопроса.

Кроме вопросов «да/нет», Guardian 1 Decider отвечает на вопросы с выбором варианта (`choice`, до 255 вариантов) и с оценкой по шкале (`score`, до 10 уровней). Об одном `state` можно задать несколько вопросов в одном запросе. Контекст — 262 144 токена на `state` и один вопрос, более длинный лог нужно делить на части. Цена — $0,02 за 1 млн входных токенов, выходные токены бесплатны.

По данным [MarkTechPost](https://www.marktechpost.com/2026/12/16/perplexity-guardian-1-decider-security-detection-model/), модель оценивает весь вход за один forward pass, текст она не генерирует. Там же сказано, что Perplexity связывает основу модели с Qwen4-35B-A3B (35 млрд параметров всего, 3 млрд активных), а веса модели не опубликованы: она доступна только через API Perplexity и OpenRouter. Все результаты бенчмарков опубликованы самой Perplexity. На её внутреннем бенчмарке SecDetect при 1% ложных срабатываний модель находит 34,4% нарушений, при 5% — 75,1%. Поэтому MarkTechPost советует использовать её вместе с правилами и разбором случаев человеком.

Сценарии, которые перечисляет документация:

- prompt injection — проверка веб-страниц, документов и вывода инструментов до того, как их прочитает агент;
- сессии агентов — проверка того, что сделал агент, по политике;
- журналы аудита — облачные и identity-логи;
- активность на рабочих станциях — деревья процессов и shell-команды;
- фишинг — входящие сообщения.

## Чем decider отличается от guard-моделей

Классические guard-модели проверяют в основном вредный контент в запросах и ответах модели.

- [Llama Guard 4 12B](https://huggingface.co/meta-llama/Llama-Guard-4-12B) проверяет сообщения по списку категорий политики безопасности и отвечает `safe` или `unsafe`. Лицензия — Llama 4 Community License, для скачивания нужен доступ.
- [Qwen3Guard-Gen 4B](https://huggingface.co/Qwen/Qwen3Guard-Gen-4B) (Apache-2.0) относит запрос или ответ к одному из трёх уровней: safe, controversial или unsafe. Поддерживает 119 языков.
- [ShieldGemma 2B](https://huggingface.co/google/shieldgemma-2b) построена на Gemma 2 и проверяет четыре категории вреда: sexually explicit, dangerous content, hate и harassment. Лицензия — Gemma Terms of Use.
- [Granite Guardian 4.1 8B](https://huggingface.co/ibm-granite/granite-guardian-4.1-8b) (Apache-2.0) ближе к решателям: кроме встроенных критериев, она принимает произвольный критерий пользователя (Bring Your Own Criteria). Ответ при этом текстовый, «да» или «нет», а вероятность можно посчитать по логитам ответа.

Разница в трёх вещах. Guard-модель обычно работает с фиксированным набором категорий или таксономией, а решатель принимает произвольный вопрос. Guard-модель обычно выдаёт метку, а решатель — вероятность, по которой можно выбрать порог. И guard-модели в основном смотрят на текст запроса и ответа, а Guardian 1 Decider рассчитан на логи, сессии агентов и вывод инструментов.

При этом вероятность решателя тоже нужно проверять. Например, в карточке открытой [pplx-decider-flash-v1.3](https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.3) прямо сказано: если приложение опирается на сами значения вероятностей, калибровку стоит проверить на выборке из своего трафика, потому что одна температура не подходит для всех задач.

## Открытые аналоги

Готовой открытой копии Guardian 1 Decider нет, но есть открытые модели того же класса под Apache-2.0.

| Модель | Размер | Лицензия | Что делает |
| --- | --- | --- | --- |
| [pplx-decider-flash-v1.3](https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.3) | 4,5 млрд, на базе [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | Apache-2.0 | Общий решатель Perplexity: вопросы «да/нет», выбор, шкала, поиск фрагмента текста; поддерживает картинки |
| [Strands Decider 2B](https://huggingface.co/StrandsAgents/strands-decider-2B-qwen3.5-v1-2610) | 2 млрд, LoRA-адаптер на [Qwen3.5-2B-Base](https://huggingface.co/Qwen/Qwen3.5-2B-Base) | Apache-2.0 | Решатель для агентных сценариев с калиброванной уверенностью; код, рецепт обучения и список данных открыты |
| [AgentDoG-Jev 4B](https://huggingface.co/AI45Research/AgentDoG-Jev-Qwen3.5-4B) | 4,2 млрд | Apache-2.0 | Оценка безопасности траектории агента за один forward pass |

[pplx-decider-flash-v1.3](https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.3) — маленькая версия семейства Decider v1.3, дистиллированная из модели на 27 млрд параметров. Это общий решатель, а не модель для безопасности: для задач не про безопасность документация Guardian как раз отсылает к Decider v1.3 и Decider Flash v1.3. В карточке модели осталась фраза о том, что репозиторий закрытый, хотя сейчас API Hugging Face показывает его открытым. Перед использованием стоит проверить, что веса скачиваются.

[Strands Decider 2B](https://huggingface.co/StrandsAgents/strands-decider-2B-qwen3.5-v1-2610) интересен тем, что вместе с моделью открыт весь цикл. В [репозитории strands-decider](https://github.com/strands-labs/strands-decider) (Apache-2.0) лежат код, рецепт обучения, список данных, калибровка и оценки. В карточке сказано, что в обучающую выборку v1 добавлены строки, где нужно применить записанную политику к случаю. Авторы относят guardrails к подходящим задачам для такой модели и пишут, что на коротких задачах классификации, которых модель не видела, ответы с уверенностью 0,9 и выше оказываются верными примерно в 95% случаев.

[AgentDoG-Jev 4B](https://huggingface.co/AI45Research/AgentDoG-Jev-Qwen3.5-4B) входит в семейство [AgentDoG](https://github.com/AI45Lab/AgentDoG) от Shanghai AI Laboratory. Модель получает траекторию агента и за один forward pass выдаёт бинарную оценку безопасности. В карточке есть важная оговорка: оценки меток Jev — это decision readouts, и то, что они являются калиброванными вероятностями, не показано. Поэтому эту модель стоит сравнивать с другими на своих данных, а не считать готовой заменой решателя с вероятностью.

## Как Perplexity использует решатель вместе с правилами

Вместе с моделью Perplexity открыла два инструмента под Apache-2.0.

[Numbat](https://github.com/perplexityai/numbat) наблюдает за агентами на рабочей станции через локальные хуки и плагины, логи OTLP/HTTP и сохранённые файлы сессий. События приводятся к одному формату и проверяются правилами CEL: есть встроенные правила, правила на цепочки событий и свои правила в YAML. Проверка идёт локально. Блокировка выключена по умолчанию и работает только через поддерживаемые синхронные хуки перед действием, а все поставляемые правила только предупреждают.

[Gleaner](https://github.com/perplexityai/gleaner) — утилита командной строки, которая прогоняет строки текста через модель-решатель и оставляет те, что прошли политику. Вопросы и политика лежат в файле `task.json`, и Gleaner выполняет только закоммиченную версию этого файла, поэтому каждое изменение вопроса или порога проходит через ревью. По умолчанию данные уходят в Decisions API Perplexity, но через `decider.endpoint` можно указать другой адрес с тем же форматом запросов. В режиме [сравнения с детектором](https://github.com/perplexityai/gleaner/blob/HEAD/docs/detector-comparison.md) Gleaner запускает ваше правило и показывает модели его результат, чтобы найти пропуски и ложные срабатывания.

Цикл, который описывает Perplexity в [своём анонсе](https://x.com/perplexity_ai/status/2133285858837246181), выглядит так: Numbat проверяет каждый вызов инструмента правилами; Gleaner отправляет логи сессий в Guardian 1 Decider, и тот отмечает сессии, которые правила пропустили или отметили ошибочно; агент готовит исправление правила, а инженер по безопасности его утверждает. По данным [MarkTechPost](https://www.marktechpost.com/2026/12/16/perplexity-guardian-1-decider-security-detection-model/), внутри Perplexity такая проверка привела к 382 отдельным pull request с правилами, из которых инженеры приняли 225, а число срабатываний самого шумного правила за неделю после исправления упало на 90%.

В этом цикле модель не заменяет правила. Правила работают быстро и детерминированно, модель находит случаи, где правила ошиблись, а решение об изменении правила остаётся за человеком.

## С чего начать свою модель

Я бы начинал так.

**1. Проверочный набор.** Сначала собрать небольшой набор из 200–300 размеченных примеров на русском и английском по всем сценариям: prompt injection, сессии агентов, shell-команды, журналы, фишинг. Для каждого примера записать вопрос-политику и правильный ответ.

**2. Сравнение без дообучения.** Прогнать на этом наборе открытые модели как есть: pplx-decider-flash-v1.3, Strands Decider 2B, AgentDoG-Jev 4B и для сравнения Granite Guardian 4.1 8B. Так будет видно, сколько потом даст дообучение.

**3. База и дообучение.** Взять базу под Apache-2.0 размером 2–4 млрд параметров, например [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) или уже готовый pplx-decider-flash-v1.3 на той же архитектуре, и дообучить её через [LoRA](https://github.com/huggingface/peft). Если цель — воспроизводимый открытый проект, хорошим образцом будет Strands Decider 2B с открытым рецептом. Для старого окружения запасной вариант — [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) с классической архитектурой.

**4. Данные.** Для открытого датасета брать только данные с понятной свободной лицензией, а тестовые бенчмарки, например [AgentDojo](https://github.com/ethz-spylab/agentdojo) и [InjecAgent](https://github.com/uiuc-kang-lab/InjecAgent), оставить для оценки. Среди открытых наборов есть [deepset/prompt-injections](https://huggingface.co/datasets/deepset/prompt-injections), [агентные непрямые инъекции NVIDIA](https://huggingface.co/datasets/nvidia/Nemotron-RL-Agentic-Indirect-Prompt-Injection-v1), [CLI Command Risk](https://huggingface.co/datasets/yannelli/cli-command-risk) и [russian_prompt_injections](https://huggingface.co/datasets/dmtrdr/russian_prompt_injections). Для облачных и identity-журналов и для русской части данных крупного готового набора со свободной лицензией в разборе открытых аналогов не нашлось, так что этот пробел можно закрыть своим открытым синтетическим набором. MarkTechPost пишет, что в обучающие данные Guardian входили пары с противоположным смыслом, инвертированные политики, синтетические логи рабочих станций и длинные безопасные логи со спрятанными вредоносными событиями. Такой приём можно повторить.

**5. Оценка.** Главные метрики — AUPRC и доля найденных нарушений при 1% и 5% ложных срабатываний, потому что нарушений в реальных логах мало. Отдельно стоит проверять калибровку и результаты по русскому и английскому языку.

**Старые видеокарты.** Tesla V100 (sm_70) аппаратно ускоряет FP16, но не BF16. Разработчики [PyTorch](https://dev-discuss.pytorch.org/t/notice-cuda-12-6-wheels-will-no-longer-be-published-from-pytorch-2-15-drops-maxwell-pascal-volta/3432) объявили, что начиная с PyTorch 2.15 готовые сборки с CUDA 12.6, нужные для Maxwell, Pascal и Volta, публиковаться не будут. Поэтому окружение для V100 стоит зафиксировать и проверить на конкретной связке версий. Для инференса небольших моделей на 2–4 млрд параметров в FP16 такой карты должно хватать, а полный контекст в 128–262 тысячи токенов на 16 ГБ памяти целиком не поместится.

## Решатель и корпоративный harness

Я считаю, что компании нужен свой корпоративный harness, который проверен её службой безопасности. Harness видит всё, что делает агент: команды, чтение файлов, вызовы инструментов, ответы внешних сервисов. Это как раз те данные, которые получает решатель.

Поэтому локальный решатель естественно выглядит как плагин такого harness. Он может проверять вывод инструмента до того, как агент его прочитает, и сессию агента после работы. Политики безопасности при этом записываются обычным текстом, и служба безопасности может их прочитать и изменить без переобучения модели. Пороги и версии модели можно хранить в репозитории, как `task.json` у Gleaner, и менять через ревью. Локальная модель не отправляет логи и сессии внешнему API.

[Mess Harness](https://github.com/mess-systems/mess-harness) — форк DeepSeek Harness, в котором телеметрия выключена по умолчанию. Его плагинная архитектура позволяет добавить такую проверку отдельным плагином. [skills-registry](https://github.com/mess-systems/skills-registry) показывает, как компания может управлять навыками агентов: навыки проходят ревью и подписываются. Проверку файлов навыков решателем можно добавить к этому процессу, тем более что открытые наборы вредоносных навыков уже есть, например [Malicious Skill Bench](https://huggingface.co/datasets/ProtectSkills/MaliciousSkillBench).

Открытая модель, открытый датасет и открытый бенчмарк позволили бы компании проверить такой решатель самой, до того как доверять ему проверку работы агентов.

## Источники и проекты

- [Perplexity, документация Guardian 1 Decider](https://docs.perplexity.ai/docs/decisions/guardian)
- [Perplexity, анонс Guardian 1 Decider](https://x.com/perplexity_ai/status/2133285858837246181)
- [MarkTechPost, «Perplexity AI Releases Guardian 1 Decider, a Decision Model for Security Detection» (16 декабря 2026)](https://www.marktechpost.com/2026/12/16/perplexity-guardian-1-decider-security-detection-model/)
- [perplexity-ai/pplx-decider-flash-v1.3](https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.3)
- [StrandsAgents/strands-decider-2B-qwen3.5-v1-2610](https://huggingface.co/StrandsAgents/strands-decider-2B-qwen3.5-v1-2610), [strands-labs/strands-decider](https://github.com/strands-labs/strands-decider)
- [AI45Research/AgentDoG-Jev-Qwen3.5-4B](https://huggingface.co/AI45Research/AgentDoG-Jev-Qwen3.5-4B), [AI45Lab/AgentDoG](https://github.com/AI45Lab/AgentDoG)
- [meta-llama/Llama-Guard-4-12B](https://huggingface.co/meta-llama/Llama-Guard-4-12B), [Qwen/Qwen3Guard-Gen-4B](https://huggingface.co/Qwen/Qwen3Guard-Gen-4B), [google/shieldgemma-2b](https://huggingface.co/google/shieldgemma-2b), [ibm-granite/granite-guardian-4.1-8b](https://huggingface.co/ibm-granite/granite-guardian-4.1-8b)
- [perplexityai/numbat](https://github.com/perplexityai/numbat), [perplexityai/gleaner](https://github.com/perplexityai/gleaner)
- [huggingface/peft](https://github.com/huggingface/peft)
- [PyTorch, уведомление о сборках CUDA 12.6](https://dev-discuss.pytorch.org/t/notice-cuda-12-6-wheels-will-no-longer-be-published-from-pytorch-2-15-drops-maxwell-pascal-volta/3432)
- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness), [mess-systems/skills-registry](https://github.com/mess-systems/skills-registry)
