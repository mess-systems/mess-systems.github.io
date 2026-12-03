---
title: "Новые функции NetBird 0.81-0.84: почему я считаю этот проект очень крутым"
date: 2026-12-03T23:25:00+03:00
weight: 10
description: "Что появилось в NetBird с 0.81 по 0.84: Agent Network, MCP-сервер управления, VNC из браузера, private services, peer auth, Draft Mode и соседние функции, которые я уже проверяю в mess.systems lab."
---

**Лид:** С октября по начало декабря 2026 года NetBird выпустил линейку с 0.81.0 по 0.84.1. Я хочу показать новые функции, которые уже смотрю и частично включаю в mess.systems lab, и сказать прямо: я считаю NetBird очень крутым проектом.

## Для агентов есть слой доступа к моделям и MCP-сервер управления сетью

[Agent Network](https://docs.netbird.io/agent-network/how-it-works) появился летом, в [0.74.0](https://github.com/netbirdio/netbird/releases/tag/v0.74.0) 1 июля 2026. В окне 0.81-0.84 вокруг него добавились дублирование политик, более понятные причины отказа в журнале и метрики по токенам. Это слой доступа агентов к LLM API и внутренним ресурсам по туннелю: у агента один endpoint в сети NetBird, ключ провайдера он не держит, доступ решают политики и идентичность пира или пользователя. В [каталоге провайдеров](https://docs.netbird.io/agent-network/providers) рядом с облачными API стоят и шлюзы, в том числе agentgateway. В mess.systems lab запросы к моделям как раз идут через Agent Network к agentgateway: агент ходит в сеть NetBird, а ключи провайдеров остаются за шлюзом. Документация этой связки: [agentgateway](https://docs.netbird.io/agent-network/integrations/agentgateway).

29 июля 2026 года на встрече сообщества agentgateway я предложил добавить поддержку NetBird, увидев, что туда уже добавляют шлюзы вроде LiteLLM. Сообщество завело задачи, и поддержка потом вошла и в agentgateway, и в NetBird. Для меня это ещё и ответ на вопрос, почему проект крутой: NetBird очень отзывчивый, и они даже реализовали поддержку agentgateway, как я просил. Открытые следы этой работы: [задача в NetBird](https://github.com/netbirdio/netbird/issues/6970) и [задача в agentgateway](https://github.com/agentgateway/agentgateway/issues/2757) от того же дня, [PR в NetBird](https://github.com/netbirdio/netbird/pull/7274), вошедший в [релиз 0.78.0](https://github.com/netbirdio/netbird/releases/tag/v0.78.0), [пример интеграции](https://github.com/agentgateway/agentgateway/pull/3111) в репозитории agentgateway и уже упомянутая [документация](https://docs.netbird.io/agent-network/integrations/agentgateway).

В [0.83.0](https://github.com/netbirdio/netbird/releases/tag/v0.83.0) у management появился ещё и [MCP-сервер](https://docs.netbird.io/manage/mcp-server) на `/api/mcp`. Agent Network возит запросы к моделям. MCP даёт агенту доступ к самой сети: пиры, группы, политики, DNS, те же операции, что и Management API. На self-hosted он выключен, пока не задашь `NB_MCP_ENABLED=true`; список инструментов можно сузить переменной `NB_MCP_TOOLS`. На странице согласия «Make changes» по умолчанию снят, соединение получается только на чтение. Так я его и включил в лаборатории: только чтение, запись не отдаю. Для своей установки есть отдельная [страница](https://docs.netbird.io/selfhosted/maintenance/mcp-server).

## Экран пира открывается из браузера, а сервисы можно оставить только своей сети

В клиенте [0.84.0](https://github.com/netbirdio/netbird/releases/tag/v0.84.0) и в [Dashboard v2.100.0](https://github.com/netbirdio/dashboard/releases/tag/v2.100.0) появился встроенный VNC: экран пира смотрят из браузерного просмотрщика Dashboard, порт в интернет для этого открывать не нужно. По умолчанию сервер выключен, на пире его включают в Settings, пункт VNC, или командой `netbird up --allow-server-vnc`. На Android и iOS встроенного сервера нет. Документация: [VNC Access](https://docs.netbird.io/manage/peers/vnc). В лаборатории сессия из Dashboard на серверной ВМ уже открывается. На macOS ещё нужны локальные разрешения Screen Recording и Accessibility, это следующий шаг.

С [0.81.0](https://github.com/netbirdio/netbird/releases/tag/v0.81.0) у HTTP-целей Reverse Proxy можно задать действие на путь: оставить аутентификацию сервиса, обойти её для выбранного префикса или закрыть путь целиком. Для сервисов NetBird-Only, то есть private services, обход аутентификации недоступен: доступ остаётся только у пиров сети. Документация: [аутентификация Reverse Proxy](https://docs.netbird.io/manage/reverse-proxy/authentication).

Тогда же появился [certificate posture check](https://docs.netbird.io/manage/access-control/posture-checks/device-certificates): политика может потребовать сертификат вашей CA и доказательство, что ключ всё ещё у устройства. iOS и Android эту проверку не проходят, для них нужна отдельная политика. Проверку в лаборатории я уже создал, к политикам пока не привязывал.

## Изменения можно собрать в черновике, а пиры могут доказать себя Signal и Relay

[Draft Mode](https://docs.netbird.io/manage/control-center/draft-mode) в Control Center позволяет набросать группы, политики и сети, посмотреть список изменений и выложить их пакетом. Пока черновик живёт во вкладке браузера. Функция в бете, есть и на self-hosted. В лаборатории она уже доступна.

В том же [0.84.0](https://github.com/netbirdio/netbird/releases/tag/v0.84.0) появилась [аутентификация пиров](https://docs.netbird.io/selfhosted/maintenance/peer-authentication) на Signal и Relay. Management подписывает короткоживущий токен ключом Ed25519, а Signal и Relay проверяют его по публичным ключам, без обращения к management. По умолчанию это выключено, в том числе на новых установках. Включать можно ступенчато: сначала совместимый режим, затем, когда все пиры на подходящей версии, строгий. В лаборатории я пока оставил совместимый режим.

Рядом с этим, ещё с [0.82.0](https://github.com/netbirdio/netbird/releases/tag/v0.82.0), в HA-группе маршрутизирующих пиров выбор идёт по сглаженной задержке, с порогом и удержанием, чтобы реже рвать длинные сессии. Документация: [high availability](https://docs.netbird.io/manage/networks/how-routing-peers-work#high-availability). Проверю это, когда в лаборатории появится второй такой пир.

И две клиентские вещи, которые стоит знать, даже если ими пока только читаешь документацию. [nblink](https://docs.netbird.io/client/nblink) из 0.81.0: отдельный бинарник, который пробрасывает HTTP в сеть без root и без TUN, с настоящей идентичностью пира. Он рассчитан на места, где обычный клиент с TUN неудобен: ноутбук без прав администратора, rootless-контейнер, задача в CI. [Владение профилями](https://docs.netbird.io/client/profile-ownership) из 0.83.0: у профиля есть владелец (uid или SID), демон пускает к нему только его. На клиентах 0.83 и новее это уже работает само; в лаборатории я пока только описал, как с этим жить, включая `netbird profile list --show-owner` и `netbird profile claim`.

## Поэтому я считаю этот проект очень крутым

Скажу это спокойно. За несколько месяцев в открытом self-hosted продукте появились слой для агентов, управление сетью через MCP, экран пира из браузера, сервисы только для своей сети, черновик изменений и доказательства пиров на Signal и Relay. Это функции, которые я могу включить на своей self-hosted установке и проверить руками в лаборатории. Вместе с тем, как они отозвались на просьбу про agentgateway, для меня сейчас этого достаточно, чтобы сказать: NetBird я считаю очень крутым проектом.

Дальше в лаборатории донастраиваю то, что уже заведено: VNC на macOS, привязку certificate posture к политикам, строгий режим peer auth, когда пиры будут готовы, и HA-маршрутизацию со вторым узлом. Если вы тоже смотрите эти релизы, напишите, какие из новых функций уже включили у себя и что из этого оказалось полезнее всего.
