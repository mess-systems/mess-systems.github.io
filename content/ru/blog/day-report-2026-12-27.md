---
title: "Итоги 26–27 декабря: имена, доступ, DevSecOps и V100"
date: 2026-12-27
draft: false
description: "Что было запланировано на 26–27 декабря, что сделано в стандарте именования, linked-workspace, DevSecOps-пайплайне и на V100, какие результаты получились и что осталось проверить."
---

Меня очень вдохновляет возможность сделать на mess.systems полноценный продукт с авторизацией, чтобы люди могли пользоваться, с биллингом и так далее, и чтобы всё это развивалось как [app-factory](https://github.com/mess-systems/app-factory). Хочется развивать и Mess Harness, и всё это на примере выдуманной организации. Мне кажется, это хороший опыт.

Поэтому 26 и 27 декабря много работы ушло на то, без чего такой продукт не запустить: имена для входа, API и внутренних сервисов, правило о том, что видно из интернета, и проверки безопасности для репозиториев. Параллельно на домашней лаборатории шла работа с локальными моделями на Tesla V100 16 ГБ.

## План

На эти два дня были такие направления:

1. Довести стандарт именования [naming-standard](https://github.com/mess-systems/naming-standard) до состояния, в котором он описывает вход покупателей, API продуктов и внутренние имена сотрудников, и согласовать с ним ADR в [linked-workspace](https://github.com/mess-systems/linked-workspace).
2. Собрать каркас типовой архитектуры B2C AI-платформы: аккаунт, общие модели через agentgateway, учёт токенов, квоты, биллинг.
3. Сделать свой DevSecOps-пайплайн на открытых инструментах и записать требования к нему по опубликованной методике Лаборатории DevSecOps «Инфосистемы Джет».
4. Подобрать модели для V100 16 ГБ под пробелы стенда: reranker, распознавание и синтез речи, картинки, автодополнение, coding-агент.
5. Запустить [Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) с контекстом 500K на V100 через [форк llama.cpp от JetBrains](https://github.com/JetBrains-Hardware/llama.cpp/tree/inkling2-mini-500k) и провести пилот Mess Harness как оператора homelab.

## Что сделали

### Блог 26 декабря

26 декабря вышли две записи. [«Mess Harness как оператор Enterprise Homelab: план пилота»](https://mess.systems/ru/blog/mess-harness-homelab-operator-plan-2026/) описывает, как рутинные проверки и изменения в homelab описываются навыками в git, а агент выполняет их по шагам. В той же записи разобран пробел в [NORA](https://github.com/getnora-io/nora): реестр не реализует OCI 1.1 Referrers API. [«COBIT 7 и модель жизнеспособной системы: что я нашёл в одной сноске»](https://mess.systems/ru/blog/cobit7-viable-system-2026/) разбирает сноску в COBIT 7 на доклад о применении VSM к IT governance. В тот же день для нескольких прежних записей вышли переводы на английский и китайский, а английские и китайские версии стали ссылаться на переводы, а не на русские тексты.

Рано утром 26 декабря, в 02:15 МСК, вышла запись [«Mess Harness на Linux, подписанные навыки и WeKnora: сквозная связка за один день»](https://mess.systems/ru/blog/mess-harness-skills-weknora-stack-2026/). Перед ней, около 01:51 МСК, были слиты [mess-harness PR #17](https://github.com/mess-systems/mess-harness/pull/17) с Linux-клиентом и [skills-registry PR #18](https://github.com/mess-systems/skills-registry/pull/18) с плагином каталога навыков. После этого 26 и 27 декабря в skills-registry новых изменений не было.

### NORA: Referrers API

Локальная проверка на NORA 1.4.15 показала, что запасной путь через тег работает: ORAS в обычном режиме находит вложение, cosign подписывает артефакт и проверяет подпись. Клиент, которому нужен именно Referrers API, получает ошибку, а манифест с `subject`, записанный напрямую без обновления тега, другие клиенты не видят.

26 декабря в 14:18 МСК от аккаунта PavelMessSystems открыто design issue [getnora-io/nora#1424](https://github.com/getnora-io/nora/issues/1424) «Design proposal for OCI 1.1 referrers in hosted Docker repositories». В нём предложено отдавать OCI image index на `GET /v2/<name>/referrers/<digest>`, поддерживать фильтр по `artifactType` и возвращать `OCI-Subject` при загрузке манифеста. Задание открыть issue было подготовлено для Codex. На момент проверки issue открыто, комментариев нет.

### Стандарт именования

Работа началась с имён для B2C AI-платформы. Были собраны три исследования имён: от бота mess.systems, Mistral и Perplexity. Codex сделал независимое ревью и предложил отделить вход компании от витрины X.

Первая версия [PR #9](https://github.com/mess-systems/naming-standard/pull/9) была открыта 26 декабря в 16:18 МСК от аккаунта PavelMessSystems. Она резервирует поверхности платформы `www`, `api`, `docs`, `status` на уровне `x.mess.systems` и закрепляет API за продуктом: у каждого продукта свой API, а шлюз остаётся внутренней реализацией и в публичное имя не входит. PR #9 слит 26 декабря в 23:36 МСК.

Вечером 26 декабря и ночью 27 декабря в PR #9 и затем в [PR #11](https://github.com/mess-systems/naming-standard/pull/11) вошли решения по входу и доступу:

- Вход покупателей — `auth.mess.systems`, это единственный issuer покупателей и RP ID для passkey. `auth.x.mess.systems` и `account.x.mess.systems` зарезервированы.
- Продукт доступа к моделям получил код `model-access`, его API — `https://api.model-access.x.mess.systems/v1`.
- Закрытый пилот работает прямо на `auth.mess.systems` по приглашению или списку допущенных, без отдельного стенда. `auth.stg.x.mess.systems` признан недопустимым.
- Короткие ссылки сотрудников записываются полным HTTPS-адресом `https://go.svc.mess.systems/<слово>`. Голое `go/<слово>` в стандарт не входит и отложено до отдельного пилота. Список слов хранится в [`catalog/go.yaml`](https://github.com/mess-systems/naming-standard/blob/main/catalog/go.yaml).
- Из интернета не доступно ничего, кроме продуктов и нескольких сервисов доступа к сети. Публичный DNS обслуживает только production: имена продуктов под `x.mess.systems`, сайт бренда, почтовые записи и сервисы доступа `auth.mess.systems` и `vpn.mess.systems`. У стендов `stg`, `tst`, `dev`, `sbx` нет публичных имён.
- Split-horizon: публичный DNS отвечает `NXDOMAIN` на `svc.mess.systems`, `mgmt.mess.systems` и все имена под ними. Внутри это две зоны без дальнейшего делегирования. Сертификаты для внутренних имён выпускает только внутренний УЦ: публичный ACME записал бы внутреннее имя в журналы [Certificate Transparency](https://www.rfc-editor.org/rfc/rfc9162).
- Портал с плитками для сотрудников перенесён внутрь сети, `work.mess.systems` больше не публикуется. Демо-портал тоже без публичного имени.

Перед этими правками правила DNS были сверены с первоисточниками: RFC 6761, 6762, 8375, 9162, решением Совета ICANN о `.internal`, рекомендациями Microsoft по выбору имени домена и документами SSAC. Обоснование отказа от `.internal` обновлено: ICANN зарезервировала этот домен для частного использования, но поддомен зарегистрированного домена остаётся выбором стандарта.

В PR #11 добавлен навык [`skills/apply-naming-standard`](https://github.com/mess-systems/naming-standard/blob/main/skills/apply-naming-standard/SKILL.md): он применяет стандарт к продукту и помечает каждое предложение как предложение, пока человек не решит. PR #11 слит 27 декабря в 02:31 МСК. [PR #10](https://github.com/mess-systems/naming-standard/pull/10) подключил к naming-standard базовую проверку DevSecOps ступени 1 и слит в 02:32 МСК. Все изменения записаны в журнал версии v2.7, русская и китайская версии синхронизированы.

### linked-workspace: ADR и демо

[PR #138](https://github.com/mess-systems/linked-workspace/pull/138) привёл ADR-002 и ADR-004 в соответствие со стандартом после PR #9: закрытый пилот на `auth.mess.systems`, сотрудники подключаются через `vpn.mess.systems` и открывают портал с плитками внутри частной сети. PR #138 слит 27 декабря в 02:22 МСК. В нём осталось открытым публичное демо `demo.mess.systems` в ADR-002, ADR-004 и ADR-020.

27 декабря в 02:21 решено, что у демо linked-workspace нет публичного адреса, оно живёт только внутри частной сети. Эта правка вынесена в отдельный [PR #139](https://github.com/mess-systems/linked-workspace/pull/139): обновлены ADR-002, ADR-004, ADR-020, README, runbook демо, записи OpenSpec и подписи интерфейса. Как развернуть демо на Cloudflare так, чтобы оно было доступно только из частной сети, пока не решено, и это отмечено в ADR-020. PR #139 открыт, проверка `build-test` прошла.

### Короткие ссылки go/

Черновик статьи «Длинные внутренние имена и короткие ссылки go/» разбирает, как в Google устроены ссылки `go/` по главе [Knowledge Sharing](https://abseil.io/resources/swe-book/html/ch03.html) книги *Software Engineering at Google*, и сравнивает короткие ссылки с плитками, закладками браузера, поиском и лаунчерами. Черновик ждёт ревью. После решения о портале сотрудников его текст нужно сверить со стандартом: в черновике портал ещё назван публичным `work.mess.systems`.

### Типовая архитектура B2C AI-платформы

Собран каркас черновика типовой архитектуры `b2c-ai-platform`: аккаунт `auth.mess.systems` с OIDC и PKCE, passkey или GitHub, общие модели через agentgateway, учёт токенов и стоимости по пользователю, квоты, права по тарифу, оплата и защита от злоупотреблений. Первый клиент — [Mess Harness](https://github.com/mess-systems/mess-harness). Имена в черновике приведены к стандарту после PR #9, продукт назван `model-access`. Полный текст разделов ещё не написан, черновик не опубликован.

### DevSecOps-пайплайн

Задача была сделать проекты mess.systems enterprise-ready и определить, из каких компонентов собрать свой SAST. За основу взята открытая методика тестирования, опубликованная [Лабораторией DevSecOps «Инфосистемы Джет»](https://dso.jet.su/).

В [devsecops-pipeline](https://github.com/mess-systems/devsecops-pipeline) собрана ступень 1: [Opengrep](https://github.com/opengrep/opengrep) 2.2.0 (LGPL-2.1) с правилами [AikidoSec/opengrep-rules](https://github.com/AikidoSec/opengrep-rules) (MIT), [betterleaks](https://github.com/betterleaks/betterleaks) 2.0.3 (MIT) и [Trivy](https://github.com/aquasecurity/trivy) 0.77.0 (Apache-2.0). Все отчёты сводятся в SARIF, решение принимает один гейт без зависимостей, одинаковый для GitHub Actions и Forgejo Actions. betterleaks v2 больше не выдаёт SARIF, поэтому написан конвертер из его JSON.

[PR #1](https://github.com/mess-systems/devsecops-pipeline/pull/1) добавил ступень 2 для TypeScript, IaC и workflow: [hadolint](https://github.com/hadolint/hadolint) 2.17.0, [ShellCheck](https://github.com/koalaman/shellcheck) 0.12.0, [zizmor](https://github.com/zizmorcore/zizmor) 1.33.1 и [osv-scanner](https://github.com/google/osv-scanner) 2.8.1. Сканеры для JVM, Python и Go ([SpotBugs](https://github.com/spotbugs/spotbugs) с [Find Security Bugs](https://github.com/find-sec-bugs/find-sec-bugs), [Bandit](https://github.com/PyCQA/bandit), [gosec](https://github.com/securego/gosec)) отложены до проверки на репозиториях с этими языками. PR #1 слит 27 декабря в 02:20 МСК.

Ступень 2 локально прогнали на linked-workspace. Ступень 1 проходила гейт с двумя предупреждениями. Ступень 2 гейт не прошла: 10 блокирующих находок и 18 предупреждений. osv-scanner нашёл HIGH-уязвимость `CVE-2023-54404` в прямой зависимости `zod@3.25.76`, которую Trivy 0.77.0 не показал. Trivy с `--include-dev-deps` нашёл две CRITICAL-уязвимости в `tinypool@1.1.1` из dev-зависимостей. Для исправления открыто одно сводное issue [linked-workspace#137](https://github.com/mess-systems/linked-workspace/issues/137).

Требования записаны в [`docs/requirements.md`](https://github.com/mess-systems/devsecops-pipeline/blob/main/docs/requirements.md) и в английской версии `docs/requirements.en.md`. Структура взята из методики Джет, каждое требование переписано своими словами, методика указана только ссылкой. Требования попали в `main` через [PR #3](https://github.com/mess-systems/devsecops-pipeline/pull/3), слитый в 02:22 МСК: [PR #2](https://github.com/mess-systems/devsecops-pipeline/pull/2) был слит в ветку ступени 2 уже после того, как она попала в `main`.

Покрытие требований на момент записи: из 148 функциональных требований 19 покрыты, 30 покрыты частично, 63 — пробелы, 36 не применяются к пайплайну, который работает только в CI. Отдельно записаны 8 требований к качеству анализа: 1 покрыто, 1 частично, 6 — пробелы. Главный пробел — Kotlin: из 41 требования к языкам не покрыто ни одно, Kotlin отмечен как обязательный.

Лицензии проверялись и у движков, и у наборов правил. Не используются правила Semgrep (лицензия запрещает распространение), [opengrep/opengrep-rules](https://github.com/opengrep/opengrep-rules) (LGPL-2.1 + Commons Clause), CodeQL (не open source), встроенные анализаторы SonarQube Community Build (source-available) и Bearer (ELv2). Здесь легко перепутать два набора: правила AikidoSec, которые стоят в пайплайне, выпущены под MIT, а LGPL-2.1 + Commons Clause относится к набору самого проекта Opengrep.

Для следующих ступеней предложен такой состав: [Syft](https://github.com/anchore/syft) вместе с [Grype](https://github.com/anchore/grype) или osv-scanner, [Dependency-Track](https://github.com/DependencyTrack/dependency-track), [Checkov](https://github.com/bridgecrewio/checkov) или [KICS](https://github.com/Checkmarx/kics), [DefectDojo](https://github.com/DefectDojo/django-DefectDojo), подпись через [minisign](https://github.com/jedisct1/minisign) и [cosign](https://github.com/sigstore/cosign). Позже — триаж находок локальной моделью, решение остаётся за человеком.

### Модели для V100 16 ГБ

<!-- Раздел по материалам techstack. -->

Из моих ссылок, в том числе из закладок X, подбирались кандидаты на пробелы стенда: reranker, распознавание речи, синтез речи, картинки, предсказание следующей правки и coding-агент. Условие одно: модель должна запускаться на 16 ГБ у V100 (sm_70, без BF16 и FP8). Карточки моделей сверены на Hugging Face 26 декабря.

| # | Модель | Направление | Размер на диске | Лицензия |
|---|---|---|---|---|
| 1 | [zerank-2-reranker](https://huggingface.co/zeroentropy/zerank-2-reranker), GGUF [seamon67/Zerank-2-GGUF](https://huggingface.co/seamon67/Zerank-2-GGUF) | reranker | Q4_K_M 2,50 ГБ | Apache-2.0 |
| 2 | [Qwen3-ASR-1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B) | распознавание речи | Q8_0 2,17 ГБ + mmproj 0,36 ГБ | Apache-2.0 |
| 3 | [Qwen3-TTS-12Hz-1.7B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) | синтез речи | GGUF Base Q8_0 1,85 ГБ + 0,45 ГБ | Apache-2.0 |
| 4 | [MOSS-Image-SFT](https://huggingface.co/OpenMOSS-Team/MOSS-Image-SFT) | картинки | DiT 5B, GGUF Q8_0 5,71 ГБ | Apache-2.0 |
| 5 | [Zeta 2](https://huggingface.co/zed-industries/zeta-2) | следующая правка | 8B, Q4_K_M 5,22 ГБ | Apache-2.0 |
| 6 | [Sweep Next-Edit 0.5B](https://huggingface.co/sweepai/sweep-next-edit-0.5B) | следующая правка | Q8_0 0,53 ГБ | Apache-2.0 |
| 7 | [Qwen3-Coder-Next](https://huggingface.co/Qwen/Qwen3-Coder-Next) | coding-агент | MoE 80B / 3B активных, UD-IQ2_XXS 23,31 ГБ | Apache-2.0 |
| 8 | [Devstral Small 2 24B](https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512) | coding-агент | IQ4_XS 12,78 ГБ | Apache-2.0 |
| 9 | [Loyal 6GB](https://huggingface.co/LoyalAI/loyal-6gb) | tool calling | тернарная 26,9B, 6,16 ГБ | Apache-2.0 |
| 10 | [Nemotron-Labs-Dory2.0-4B](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF) | reasoning/coding | только BF16, 8,24 ГБ | OpenMDW-1.1 |
| +1 | [Qwen-Image-2.1](https://huggingface.co/Qwen/Qwen-Image-2.1) | картинки | DiT Q8_0 7,59 ГБ + Qwen3-VL-8B Q4_K_M 5,03 ГБ + VAE 0,68 ГБ ≈ 13,3 ГБ | Qwen Research License, некоммерческая |

Несколько оговорок из карточек. У zerank-2 большинство community-GGUF дают мусорные оценки, потому что в них нет classification head, поэтому взят исправленный GGUF. Qwen3-ASR поддерживает русский, но в llama.cpp ему нужна сборка с [PR #32571](https://github.com/ggml-org/llama.cpp/pull/32571). У Qwen3-TTS есть русский язык и `llama-tts`. MOSS-Image-SFT запускается через [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) с выгрузкой энкодера. Qwen3-Coder-Next помещается только с выгрузкой экспертов в RAM. В карточке Loyal 6GB заявлен результат BFCL v4 75.0. Qwen-Image-2.1 сначала была отсеяна из-за некоммерческой лицензии, потом возвращена, потому что для homelab такая лицензия подходит, и поставлена первой в этапе картинок.

### V100: Inkling с контекстом 500K

<!-- Раздел по материалам Homelab. -->

[Форк llama.cpp от JetBrains](https://github.com/JetBrains-Hardware/llama.cpp/tree/inkling2-mini-500k) на Volta не работал как задумано: attention с relative-position bias и KVQ-декод требовали инструкций Turing или Ampere, и внимание считалось на процессоре. Патч в ветке [volta-sm70](https://github.com/PavelMessSystems/llama.cpp/tree/volta-sm70) добавил путь для sm_70, пути для sm_80 и новее не тронуты. Изменение заняло 4 файла, +139/−24. Ход работы записан в issues [форка](https://github.com/PavelMessSystems/llama.cpp/issues/1) ([#1](https://github.com/PavelMessSystems/llama.cpp/issues/1)–[#5](https://github.com/PavelMessSystems/llama.cpp/issues/5)).

27 декабря вышло [обновление заметки о результатах на V100](https://mess.systems/ru/blog/local-inference-v100-results/) на русском, английском и китайском. Под статьёй JetBrains об Inkling-2-Mini оставлен комментарий.

Inkling KVQ проверен в OpenCode с профилями на 128K и 500K. Проверка агентом с вызовами инструментов — чтение файла, shell, правка, проверка — прошла. Отдельно модели была дана задача «опиши машину и её назначение».

[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) в форке llama.cpp не загружается: нужен индексатор block-sparse attention ([issue #3](https://github.com/PavelMessSystems/llama.cpp/issues/3)).

По набору моделей: для распознавания речи остаётся [GigaAM-v4](https://huggingface.co/ai-sage/GigaAM-v4), reranker проверен, синтез речи на середине. Докачано 11 моделей.

## Результаты

### Именование и доступ

| Изменение | Где | Состояние |
|---|---|---|
| Поверхности платформы X, API за продуктами | [naming-standard PR #9](https://github.com/mess-systems/naming-standard/pull/9) | слит 26.12, 23:36 МСК |
| Навык применения стандарта, пилот на `auth.mess.systems`, только продукты и сервисы доступа публичны | [naming-standard PR #11](https://github.com/mess-systems/naming-standard/pull/11) | слит 27.12, 02:31 МСК |
| Базовая проверка DevSecOps ступени 1 | [naming-standard PR #10](https://github.com/mess-systems/naming-standard/pull/10) | слит 27.12, 02:32 МСК |
| ADR-002 и ADR-004 по стандарту | [linked-workspace PR #138](https://github.com/mess-systems/linked-workspace/pull/138) | слит 27.12, 02:22 МСК |
| Демо только внутри частной сети | [linked-workspace PR #139](https://github.com/mess-systems/linked-workspace/pull/139) | открыт, CI прошёл |

### DevSecOps

| Ступень | Инструменты | linked-workspace, локально |
|---|---|---|
| 1 | Opengrep 2.2.0, betterleaks 2.0.3, Trivy 0.77.0 | PASS, 0 блокирующих, 2 предупреждения |
| 2 | + hadolint 2.17.0, ShellCheck 0.12.0, zizmor 1.33.1, osv-scanner 2.8.1 | FAIL, 10 блокирующих, 18 предупреждений |

| Требования | Всего | Покрыто | Частично | Пробел | Не применяется |
|---|---:|---:|---:|---:|---:|
| Функциональные | 148 | 19 | 30 | 63 | 36 |
| Качество анализа | 8 | 1 | 1 | 6 | 0 |

Время прогона на linked-workspace выросло с 4,74 с на ступени 1 до 6,65 с на ступени 2. Модульные тесты пайплайна: 22 из 22.

### Inkling-2-Mini на V100

Без KVQ, глубина 32K:

| Сборка | pp512, ток/с | tg128, ток/с |
|---|---:|---:|
| Исходный форк JetBrains | 10,67 | 3,87 |
| Обычный llama.cpp | 762,85 | 52,53 |
| Патч volta-sm70 | 964,62 | 53,23 |

С KVQ:

| Глубина | Prefill, ток/с | Decode, ток/с | Пик VRAM |
|---|---:|---:|---:|
| 32K | 1438 | 35,4 | 14,4 ГБ |
| 128K | 1119 | 23,0 | 14,4 ГБ |
| 384K | 709 | 13,4 | 14,7 ГБ |
| 500K | 617 | 11,1 | 15,1 ГБ, около 11,8 ГБ RAM хоста |

Prefill на 500K занял 13,5 минуты. Needle-тест пройден на всех глубинах, потерянных строк кэша нет. Тесты: 291 из 291 для relative-bias, 84 из 84 для LSE, KVQ на CPU и GPU совпадает для голов 128 и 256.

В OpenCode: первый токен первого запроса через 5,5 с на 7,2K токенов, повторного — через 0,46 с благодаря кэшу префикса, генерация около 28 ток/с, пик VRAM 14,3 ГБ. Задача «опиши машину и её назначение» заняла 7 вызовов инструментов и около 3 минут при 29 ток/с. Модель хорошо собирает факты, но опирается на устаревший отчёт на диске вместо живой проверки. Моя оценка: «не очень быстро, но терпимо».

Сравнение KV-кэша q8_0 и f16 почти не даёт скорости: на Qwen4 +3,9% только на пустом кэше и меньше 1% на 8K и 32K.

## Выводы

Имена, вход и доступ оказались одной задачей. Чтобы продукт с авторизацией и биллингом можно было развивать как app-factory, сначала нужно решить, где живёт вход, какие имена видит покупатель и какие остаются внутри сети. Правило «из интернета доступно только то, что нужно продуктам и доступу к сети» убрало из публичного DNS стенды, портал сотрудников и демо.

Проверка linked-workspace ступенью 2 показала, зачем нужны несколько сканеров зависимостей: osv-scanner нашёл уязвимость, которую Trivy пропустил. Требования показали, где пайплайн ещё пустой: языки, и прежде всего Kotlin.

По моделям для V100: на Volta надёжнее пути через GGUF ([llama.cpp](https://github.com/ggml-org/llama.cpp), stable-diffusion.cpp) в fp16, потому что Python-примеры почти везде рассчитаны на bf16 и FlashAttention 2. 9 из 11 моделей в списке под Apache-2.0, ни одна не gated. Отдельной сильной модели для Kotlin нет, Kotlin закрывают общие coding-агенты Qwen3-Coder-Next и Devstral Small 2. Отсеяны ByteDance Lance (нужно не меньше 40 ГБ) и Zyphra ZONOS3-Small (61B MoE, нужен H100).

По Inkling главный выигрыш не в скорости на коротком контексте, там патч просто сравнялся с обычным llama.cpp, а в контексте 500K на старой карте 16 ГБ, где форк вообще не работал. Старое железо отрезают проверки архитектуры в коде, и точечный путь для sm_70 вернул всё. JetBrains тем временем выпустили [статью о Qwen4 и Inkling на 12 ГБ через свой форк Strata](https://blog.jetbrains.com/junie/2026/12/qwen4-35b-junie-local/). На оригинальной Strata Qwen4 давала около 162 ток/с против около 54 на llama.cpp. Решение: сделать форк Strata и патч под V100, опираясь на то, что стало понятно в llama.cpp.

## Что проверить дальше

- linked-workspace PR #139 и issue #137.
- Черновик статьи о go/ ссылках: ревью и сверка с решением о портале сотрудников. Затем главы о DNS как источники, схема, переводы.
- Полный текст типовой архитектуры B2C AI-платформы.
- DevSecOps: ступень 3 для Kotlin, taint и межфайловый анализ Opengrep на Kotlin, Go и Java, покрытие Kotlin в правилах Aikido, поддержка Nix в Trivy, Checkov и KICS, SARIF у SpotBugs без обёрток. Тексты ГОСТ Р 71207-2024 и приказа ФСТЭК № 117 пока сверены только по названиям.
- Реальные запуски, скорость и качество моделей из списка на V100. VAE у Qwen-Image-2.1 в bf16: нужен fp16 или CPU. Kotlin-задачи для Qwen3-Coder-Next и Devstral Small 2. BF16-веса Dory.
- [Qwen3.8-3.6-27B-blend](https://huggingface.co/JetBrains/Qwen3.8-3.6-27B-blend) с KVQ на V100: максимальный контекст с KVQ и без, needle, профиль OpenCode.
- Контроль без регрессий на RTX 4080 (sm_89): `test-backend-ops`, `llama-bench`, perplexity, 500K ([issue #4](https://github.com/PavelMessSystems/llama.cpp/issues/4)).
- Strata под V100: Qwen4 UD-Q3_K_XL + DFlash2, Inkling, проверка с OpenCode.
- Подготовка PR в JetBrains: ревью кода, perplexity до и после на V100.
- Набор моделей: синтез речи, картинки, аудио, Kotlin, автодополнение, Strata 0.2.44. Перенос профилей OpenCode в Ansible.
