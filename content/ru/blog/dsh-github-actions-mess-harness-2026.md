---
title: "Как DeepSeek Harness проверяет и выпускает код: GitHub Actions и что оставляет себе Mess Harness"
date: 2026-12-30T00:51:00+03:00
weight: 45
draft: false
description: "Вторая статья серии о DeepSeek Harness и Mess Harness. Разбор 44 workflow GitHub Actions, унаследованных форком от upstream: основной CI на pull request, резервные runners, e2e с настоящими API, боты ревью и issue, превью в Cloudflare и релизы пакетов и Desktop. Почему Actions в форке выключены и как Mess Harness оставляет себе только адаптированный ci.yml."
---

*Это вторая статья серии из трёх о DeepSeek Harness и Mess Harness. Первая: [«DeepSeek Harness изнутри: Cordis, плагины и подтверждение команд»](https://mess.systems/ru/blog/dsh-inside-cordis-plugins-2026/). Третья: [«Mess Harness как корпоративный harness: секреты, аудит и подписанные Skills»](https://mess.systems/ru/blog/mess-harness-corporate-harness-2026/).*

## Почему в нашем pull request не запустился CI

Когда в [Mess Harness](https://github.com/mess-systems/mess-harness) появился [PR #20](https://github.com/mess-systems/mess-harness/pull/20) с секретами по имени, рядом с ним не было ни одной проверки GitHub Actions. Причина простая: в форке Actions выключены, пока у нас нет своего CI. Это записано в [`docs/mess-harness/CHANGES.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/CHANGES.md). Поэтому все проверки PR #20 выполнялись локально, а их результаты записаны в описании PR.

Так мы дошли до каталога [`.github/workflows/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows). В нём 44 файла, унаследованных от [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness). Те же 44 файла по именам есть в [коммите upstream](https://github.com/deepseek-ai/deepseek-harness/tree/e018ed8b99eca2bef24dcd5299146e4e9ab002c4/.github/workflows), который влит в форк. В текущем `master` upstream их уже 49. Мы разобрали все 44, чтобы понять, как upstream проверяет и выпускает такой большой репозиторий и что из этого нужно нашему форку.

## Что проверяется до push

Часть проверок в DSH выполняется ещё на машине разработчика. Git hooks на [lefthook](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/lefthook.yml) намеренно узкие: pre-commit исправляет lint изменённых файлов, проверяет пробелы и следит за метаданными встроенных пакетов, а pre-push запускает только инкрементальную проверку типов. Полное покрытие и матрица платформ остаются за CI. Это описано в skill [`dsh-pre-push-checks`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.agents/skills/dsh-pre-push-checks/SKILL.md): перед push выбираются самые узкие тесты, которые покрывают исходящие изменения.

Snapshot-тесты работают без ключей API: `pnpm run test:snapshot` воспроизводит записанные сессии ([`docs/testing.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/testing.md)). В нашем форке к этому добавлено правило из [issue #19](https://github.com/mess-systems/mess-harness/issues/19): во время этапа выполняются только быстрые целевые тесты, а полный прогон, `pnpm run check:all` и e2e — один раз в конце.

## Основной CI на pull request

Главный workflow — [`ci.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci.yml). Он запускается на любой pull request и по вызову из другого workflow. В нём 13 jobs, Node 24, права только на чтение репозитория (`contents: read`). Устаревшие запуски для того же PR отменяются.

Параллельно стартуют:

- `node 24 / static` — проверка пробелов в изменениях и статические проверки `pnpm run check:ci:static`;
- `node 24 / coverage` — тесты с покрытием в двух shards на отдельных runners, после них `coverage report` объединяет результаты и проверяет пороги;
- `node 24 / lint` — `pnpm run typecheck` и lint;
- `node 24 / build` — единственная сборка Linux, её артефакты потом используют другие jobs;
- `publisher-isolated` — проверка, что Desktop publisher ставится и загружается без зависимостей Desktop, на Linux и macOS;
- `node-compat` — проверки на минимальной поддерживаемой версии Node 24.22.3 и на Node 26.

После сборки запускаются `node 24 / snapshots and artifacts` (consumers), `node 24 / web snapshots` в двух shards, `node 24 / benchmarks` в двух shards и `node 24 / typecheck (other TypeScript major)` — перекрёстная проверка другим мажорным TypeScript. Итог собирает job `all checks passed`: он завершается ошибкой, если нужный job упал, был отменён или пропущен.

![Jobs ci.yml на pull request: статические проверки, coverage, lint и сборка идут параллельно, после сборки идут snapshots, web snapshots, benchmarks и перекрёстная проверка TypeScript, всё сходится в all checks passed](/images/blog/dsh-github-actions-mess-harness-2026/01-pull-request-ci-light.png "Основной CI upstream на pull request по файлу ci.yml. Красным выделен итоговый job all checks passed.")

Рядом работают ещё два workflow на pull request: [`ci-windows.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci-windows.yml) проверяет нативную Windows и заканчивается итогом `windows checks passed`, а [`ci-python.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci-python.yml) проверяет Python SDK без ключа API и собирает runtime. После push в `master` [`ci-master.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci-master.yml) вызывает все три и дополнительно гоняет проверки Windows через Wine. Правила для этих workflow описаны в [`.github/AGENTS.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/AGENTS.md).

## Runners и резервные пулы

Большая часть jobs `ci.yml` по умолчанию идёт на крупные runners с метками вида `dsh-ubuntu-24-04-16core` и `dsh-ubuntu-24-04-8core`. В комментариях к файлу описано переключение: переменная репозитория `DSH_CI_FAILOVER_LINUX` со значением `selfhosted` переводит jobs на внутренний пул `vm-backup`, а значение `blacksmith` — на hosted runners Blacksmith нужного размера. Для Windows в [`ci-windows.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci-windows.yml) есть отдельная переменная `DSH_CI_FAILOVER_WINDOWS`. [`ci-standby.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci-standby.yml) дважды в день, в 10:00 и 22:00 МСК, прогоняет полные проверки на резервных self-hosted runners Linux и Windows.

## Тесты с настоящими API и sandbox

Обычный CI работает без ключей. Тесты с настоящими API вынесены отдельно. [`e2e.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/e2e.yml) запускает e2e с настоящим API DeepSeek на pull request, push в `main` и `master`, раз в день и вручную. GitHub не передаёт секреты репозитория в pull request из форков и от Dependabot, поэтому такие PR пропускаются, а workflow не использует `pull_request_target`, чтобы недоверенный код не получил ключ. [`pi-ai-provider-e2e.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/pi-ai-provider-e2e.yml) запускается вручную и проверяет настоящие API Azure OpenAI и Anthropic.

[`sandbox.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/sandbox.yml) запускается при push в `master` и проверяет изоляцию процессов средствами ядра Linux (bubblewrap, Landlock). [`node-addon-system.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/node-addon-system.yml) собирает нативный модуль и проверяет готовые бинарники на нескольких версиях Node и на musl, когда меняется `native/system/`.

## Ревью и правила слияния

Десять workflow обслуживают ревью, правила для PR и issue. Самый интересный из них — взвешенное одобрение, [`weighted-approval-machine.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/weighted-approval-machine.yml). Правила описаны в [`.github/review-ownership/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/review-ownership/README.md):

- для одобрения нужно 2 балла;
- ревьюер по умолчанию даёт 1 балл, а если по Git blame он автор изменяемых строк, получает `min(2, 1 + 4 × ownedLines / totalLines)`; 25% таких строк дают 2 балла;
- автор PR получает небольшой бонус за свои предыдущие смёрдженные PR, но сам этот бонус порог не закрывает;
- запрос изменений от ревьюера блокирует одобрение, а для части путей нужны отдельные одобрения команд Tech и Product;
- баллы можно передать комментарием `/delegate @username`.

Когда порог набран, одобрение ставит сервисный аккаунт. Рядом работают [`weighted-approval.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/weighted-approval.yml) для делегирования и [`weighted-approval-review-event.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/weighted-approval-review-event.yml), который фиксирует событие review.

Три workflow `pr-check-*` ([`pr-check-on-head-branch.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/pr-check-on-head-branch.yml), [`pr-check-after-approve.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/pr-check-after-approve.yml), [`pr-check-on-base-branch.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/pr-check-on-base-branch.yml)) проверяют PR в `master` и release-ветки, в том числе файлы, изменённые после одобрения. Каждый читает свой режим из переменной репозитория: `off`, `report` или `block`. Они вызывают внешний action `deepseek-harness/deepseek-harness-check`.

Остальные боты: [`issue-policy.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/issue-policy.yml) проверяет, что PR ссылается на issue и имеет нужные метки; [`issue-lifecycle.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/issue-lifecycle.yml) меняет статусы issue в GitHub Projects; [`stale-pull-requests.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/stale-pull-requests.yml) напоминает о PR без активности через 7 и 14 дней и закрывает его через 21 день; [`review-workbench.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/review-workbench.yml) определяет ревьюеров и публикует HTML-отчёт по PR. В [`.github/issue-management/config.json`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/issue-management/config.json) указаны организация `deepseek-harness` и Project upstream. Вся эта автоматизация рассчитана на команды, аккаунты и процессы upstream.

## Превью каждого pull request

[`build-preview-cloudflare.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/build-preview-cloudflare.yml) при открытии и обновлении PR собирает web-приложение, загружает его в Cloudflare Pages за Cloudflare Access и оставляет в PR ссылку. Для этого workflow нужны секреты Cloudflare. Выбор размера runner для этой сборки описан в [`.github/preview-sizing/README.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/preview-sizing/README.md). Ещё два workflow, [`plugin-compat.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/plugin-compat.yml) и [`plugin-compat-publish.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/plugin-compat-publish.yml), запускают неблокирующий анализ совместимости плагинов тем же внешним action и публикуют результат.

## Как выходит релиз

Релиз в upstream разделён на репетицию и публикацию. [`release.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/release.yml) и [`release-vendor.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/release-vendor.yml) на каждом PR проверяют версию, собирают и упаковывают npm-пакеты, делают пробную установку и ничего не публикуют. Публикация запускается вручную: [`release-publish.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/release-publish.yml) собирает CUA helper для macOS и Windows, упаковывает и проверяет пакеты и публикует их в npm через environment `npm-publish`. По желанию он же запускает [`python-release.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/python-release.yml), который публикует wheels в PyPI через OIDC, и [`docs-pages.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/docs-pages.yml), который публикует документацию на GitHub Pages.

Desktop выпускается отдельно. Для каждой платформы есть свой ручной workflow сборки: [`linux-package.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/linux-package.yml), [`macos-package.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/macos-package.yml), [`macos-intel-package.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/macos-intel-package.yml), [`windows-package.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/windows-package.yml) и [`windows-arm64-package.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/windows-arm64-package.yml). Затем [`desktop-publish.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/desktop-publish.yml) находит ранее собранный пакет, проверяет его и публикует в каналы обновлений `stable`, `develop` и `nightly`. Публикация проходит через environments, часть из которых требует одобрения проверяющих. [`desktop-rollout.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/desktop-rollout.yml) меняет долю пользователей, которые получают уже опубликованное обновление.

![Релизный конвейер upstream: ручной запуск на теге, сборка CUA helpers, упаковка и проверка, публикация в npm, необязательные Python-релиз в PyPI и документация на GitHub Pages; отдельно сборка Desktop, проверка сохранённой сборки, environment с одобрением и канал обновлений](/images/blog/dsh-github-actions-mess-harness-2026/02-release-pipeline-light.png "Публикация пакетов и Desktop в upstream запускается вручную. Красным выделен environment с одобрением проверяющих при публикации Desktop.")

Кроме этого есть внутренние релизы upstream: [`dsh-internal-release.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/dsh-internal-release.yml) и [`dsh-linux-arm-runtime.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/dsh-linux-arm-runtime.yml), а также публикация встроенного Cordis [`release-vendor-publish.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/release-vendor-publish.yml).

## Все 44 workflow по группам

| Группа | Сколько | Примеры |
|---|---|---|
| Проверки кода и тесты | 10 | `ci.yml`, `ci-master.yml`, `ci-windows.yml`, `ci-python.yml`, `ci-standby.yml`, `e2e.yml`, `sandbox.yml` |
| Ревью, правила для PR и автоматизация issue | 10 | `weighted-approval-machine.yml`, `pr-check-on-head-branch.yml`, `issue-policy.yml`, `stale-pull-requests.yml` |
| Превью и совместимость плагинов | 3 | `build-preview-cloudflare.yml`, `plugin-compat.yml`, `plugin-compat-publish.yml` |
| Релизы пакетов и вспомогательных компонентов | 14 | `release.yml`, `release-publish.yml`, `python-release.yml`, `docs-pages.yml` |
| Desktop-приложения | 7 | `linux-package.yml`, `macos-package.yml`, `windows-package.yml`, `desktop-publish.yml`, `desktop-rollout.yml` |

## Как в этом процессе участвуют coding agents

В [`.agents/skills/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.agents/skills) лежит 23 skills для разработки самого репозитория: ревью кода, описание PR, ненадёжные тесты, документация, перевод документации. Постоянные решения записываются в Agent Notes в [`.agents/notes/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.agents/notes). Эти skills нужны тем, кто меняет код DSH. Skills, которые компания раздаёт сотрудникам, — другая тема, о ней третья статья.

В нашем форке в [`AGENTS.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/AGENTS.md) добавлено правило о языке ([коммит b4e695e](https://github.com/mess-systems/mess-harness/commit/b4e695ea814423671d9fca9914ee34565ede79b2)): issues, заголовки и описания pull request, сообщения коммитов, комментарии в коде и ревью пишутся на английском, а двуязычные пары документации upstream EN/ZH остаются как есть.

## Что оставляет себе Mess Harness

Сейчас все 44 файла upstream остаются в репозитории, а Actions выключены. Просто включить их нельзя. Jobs `ci.yml` по умолчанию рассчитаны на крупные runners upstream. `ci-master.yml` и `sandbox.yml` слушают `master`, а основная ветка форка — `main`. Часть workflow вызывает внешний action, self-hosted runners, секреты npm, PyPI и Cloudflare или GitHub Apps upstream. Поэтому после включения часть workflow запустилась бы, часть пропустилась бы по условиям, а часть упала бы без нужных секретов и runners.

Мы решили оставить в Mess Harness только адаптированный [`ci.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci.yml), а остальные 43 workflow удалить. Адаптация означает:

- стандартные hosted runners GitHub вместо крупных runners upstream и без переключения `DSH_CI_FAILOVER_LINUX`;
- запуск на pull request и на push в `main` вместо условий с `master`;
- без `workflow_call`, потому что вызывавший его `ci-master.yml` удаляется;
- без публикации пакетов, ботов ревью и issue и превью upstream.

![План CI для Mess Harness: из 44 workflow upstream остаётся адаптированный ci.yml, остальные 43 удаляются](/images/blog/dsh-github-actions-mess-harness-2026/03-mess-harness-ci-plan-light.png "Решение: оставить только адаптированный ci.yml. Actions остаются выключенными, пока pull request с очисткой не смёрджен.")

Actions остаются выключенными, пока pull request с этой очисткой не будет смёрджен, и включаются после этого. Вместе с workflow придётся обновить тесты, которые читают удаляемые файлы, например [`scripts/ci-workflow.spec.ts`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/scripts/ci-workflow.spec.ts).

В корне форка есть ещё [`.gitlab-ci.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.gitlab-ci.yml) из upstream. Он запускается только на тегах `python-v*` и собирает Python SDK.

## Проверка модели, дообученной под DSH

*Обновлено 30 декабря 2026.*

CI проверяет код самого harness, а поведение модели внутри него нужно проверять на задачах. Для [адаптера Qwen4-35B-A3B под DSH](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted) от harness-hub это сделали на Terminal-Bench 2.1 и SWE-bench Pro, сравнивая адаптер с базовой моделью в одной и той же версии DSH. Мы планируем пилот, в котором дадим базовой модели и адаптеру одинаковые задачи в DSH. Затем мы хотим взять этот рецепт за образец для адаптера под Mess Harness. Подробнее — в разделе [«Адаптер модели под DeepSeek Harness»](https://mess.systems/ru/blog/mess-harness-corporate-harness-2026/#dsh-adapter) третьей статьи.

## Будущие сборки Linux

По [`docs/mess-harness/CHANGES.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/CHANGES.md) уже есть локальная сборка неподписанного AppImage для Linux x64. Оставшаяся часть — обычные пакеты для дистрибутивов, свой канал обновлений, подпись сборок — ведётся в [issue #1 про Linux Desktop](https://github.com/mess-systems/mess-harness/issues/1). До публикации любого артефакта нужно заменить или отключить автообновление Desktop из upstream, которое ходит на `download.deepseek.com` ([`docs/mess-harness/TELEMETRY-AUDIT.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/docs/mess-harness/TELEMETRY-AUDIT.md)).

В следующей статье — [Mess Harness как корпоративный harness](https://mess.systems/ru/blog/mess-harness-corporate-harness-2026/): секреты по имени, план с OpenBao и Wazuh и подписанные Skills.

## Источники и проекты

- [mess-systems/mess-harness](https://github.com/mess-systems/mess-harness), [`.github/workflows/`](https://github.com/mess-systems/mess-harness/tree/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows), [`.github/AGENTS.md`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/AGENTS.md)
- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)
- [`ci.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/ci.yml), [`release-publish.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/release-publish.yml), [`desktop-publish.yml`](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/workflows/desktop-publish.yml)
- [review-ownership](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/review-ownership/README.md), [issue-management](https://github.com/mess-systems/mess-harness/blob/e67dc4c970979aaea31f2ae5b709ebd6f5656538/.github/issue-management/README.md)
- [PR #20](https://github.com/mess-systems/mess-harness/pull/20), [issue #19](https://github.com/mess-systems/mess-harness/issues/19), [issue #1](https://github.com/mess-systems/mess-harness/issues/1)
- [GitHub Actions](https://docs.github.com/en/actions)
