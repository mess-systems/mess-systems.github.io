---
title: "Codex не входит по OAuth в MCP за agentgateway и Keycloak: три места, где живёт issuer"
date: 2026-12-04T15:00:00+03:00
weight: 16
description: "Разбор ошибки Authorization server issuer mismatch, когда Codex ходит по OAuth в MCP-сервер за agentgateway с Keycloak: что сравнивает клиент, откуда берётся расхождение и какой настройкой оно снимается."
---

**Лид:** Столкнулся с такой проблемой: Codex не завершает вход по OAuth в MCP-сервер, который стоит за agentgateway с Keycloak, а Cursor Desktop в той же схеме входит. Ошибок две, и у каждой своя причина. Разбираю, что именно сравнивает клиент и при какой настройке шлюза сравнение сходится. Хосты в тексте вымышленные: `mcp.example.com` и `auth.example.com/realms/corp`.

## Схема

Контур небольшой:

1. MCP-клиент (Codex CLI или IDE, Cursor Desktop).
2. NetBird Reverse Proxy.
3. agentgateway v1.7.0 с политикой `mcpAuthentication`.
4. Два read-only MCP-сервера за шлюзом: kubernetes-mcp-server и mcp-grafana.

Отдельно стоит Keycloak 26.x. Клиент там публичный, с PKCE (S256), вход с обязательным OTP, доступ по группе.

Шлюз отвечает за вход: отдаёт клиенту метаданные защищённого ресурса по RFC 9728, проверяет токен и пускает запрос к бэкенду.

## Первое препятствие: порт в loopback-адресе

Codex поднимает на машине пользователя локальный сервер на свободном порту и ждёт возврат из браузера на `http://127.0.0.1:<port>/callback`. В [документации Codex](https://developers.openai.com/codex/mcp) это описано так: для адреса без порта Codex подставляет порт активного слушателя, а сервер авторизации обязан принимать переменный loopback-порт по [RFC 8252, раздел 7.3](https://www.rfc-editor.org/rfc/rfc8252#section-7.3).

Keycloak это умеет, но с условием. В [руководстве Keycloak](https://www.keycloak.org/securing-apps/oidc-layers) (раздел Redirect URIs) сказано, что redirect URI `http://127.0.0.1` пропускает любой порт. В коде `RedirectUtils.verifyRedirectUri` ([исходник](https://github.com/keycloak/keycloak/blob/main/services/src/main/java/org/keycloak/protocol/oidc/utils/RedirectUtils.java)) это устроено так: если точного совпадения нет, а схема `http` и хост loopback, порт запроса заменяется на 80 и поиск повторяется. Значит, в списке разрешённых адресов запись должна быть без порта. Запись с портом, например `http://127.0.0.1:33418/`, принимает только этот порт; на такой случай есть [открытый issue Keycloak 55594](https://github.com/keycloak/keycloak/issues/55594).

Codex использует два вида callback-пути. По его документации, если сервер авторизации объявляет поддержку параметра `iss`, путь стабильный: `/callback`. Если не объявляет, к пути добавляется идентификатор сервера: `/callback/<id>`. Поэтому в клиент Keycloak внесены оба адреса:

```hcl
resource "keycloak_openid_client" "mcp_cli" {
  realm_id                   = "corp"
  client_id                  = "mcp-cli"
  access_type                = "PUBLIC"
  standard_flow_enabled      = true
  pkce_code_challenge_method = "S256"

  valid_redirect_uris = [
    "http://127.0.0.1/callback",
    "http://127.0.0.1/callback/*",
  ]
}
```

После этого браузерная часть входа проходит, и клиент возвращается на loopback. Дальше начинается вторая ошибка.

## Вторая ошибка: issuer mismatch

```text
Error: failed to handle OAuth callback

Caused by:
    Authorization server issuer mismatch: expected https://mcp.example.com/mcp, received https://auth.example.com/realms/corp
```

Фраза `Authorization server issuer mismatch` приходит из библиотеки MCP-клиента на Rust (`rmcp`), которую использует Codex. В её исходниках видно, откуда берутся оба значения. Ожидаемый issuer клиент запоминает в момент старта авторизации: это поле `issuer` из метаданных сервера авторизации, которые он прочитал при discovery. Полученное значение это параметр `iss` в адресе возврата. Сравнение строгое, с допуском только на слэш в конце корневого адреса.

## Три места, где живёт issuer

| Где | Что это | Кто читает |
|---|---|---|
| Метаданные сервера авторизации, поле `issuer` | Адрес, которым сервер называет себя при discovery ([RFC 8414](https://www.rfc-editor.org/rfc/rfc8414)) | Клиент, при старте входа |
| Параметр `iss` в ответе авторизации | Тот же идентификатор, но уже в редиректе после входа ([RFC 9207](https://www.rfc-editor.org/rfc/rfc9207)) | Клиент, на callback |
| Claim `iss` в токене | Кто выпустил токен | Шлюз, по настройке `issuer` в `mcpAuthentication` |

RFC 9207 нужен против mix-up атак: клиент сверяет, что ответ пришёл от того сервера, куда он отправил запрос. Keycloak [кладёт `iss` в ответ по умолчанию](https://github.com/keycloak/keycloak/blob/main/docs/documentation/upgrading/topics/changes/changes-23_0_0.adoc) с версии 23 и объявляет это в метаданных флагом `authorization_response_iss_parameter_supported`. По документации Codex, при объявленной поддержке отсутствие `iss` отвергает ответ, а несовпадающий `iss` отвергает его всегда. Код авторизации после этого не обменивается.

Пока все три значения указывают на Keycloak, сравнение сходится. Расходятся они тогда, когда между клиентом и Keycloak стоит шлюз, который сам отвечает на запросы метаданных.

## Откуда расхождение

У `mcpAuthentication` в agentgateway есть режим «прокси сервера авторизации», он включается полем `provider` (например `provider: {keycloak: {}}`). В [документации](https://agentgateway.dev/docs/standalone/latest/documentation/configuration/security/authentication/mcp-authn/) режим описан так: шлюз отдаёт метаданные защищённого ресурса от имени MCP-сервера и проксирует метаданные сервера авторизации и регистрацию клиентов. Для Keycloak это сделано потому, что у него нестандартный адрес ключей и закрытый по умолчанию CORS на регистрации.

Что именно шлюз пишет в метаданные, видно в исходниках `crates/agentgateway/src/mcp/auth.rs` ([тег v1.7.0](https://github.com/agentgateway/agentgateway/blob/v1.7.0/crates/agentgateway/src/mcp/auth.rs)):

- при заданном `provider` в метаданных защищённого ресурса поле `authorization_servers` указывает на адрес самого шлюза, а не на Keycloak;
- метаданные сервера авторизации шлюз берёт у Keycloak (через OIDC discovery) и заменяет в них поле `issuer` на адрес шлюза. Адреса `authorization_endpoint` и `token_endpoint` остаются Keycloak'овскими, а `registration_endpoint` переписывается на адрес шлюза: так шлюз перехватывает регистрацию клиентов.

Клиент запоминает ожидаемый issuer, равный адресу шлюза. Пользователь входит в Keycloak, Keycloak честно отвечает `iss=https://auth.example.com/realms/corp`, и сравнение падает ровно с тем сообщением, что выше. В ветке `main` на 4 декабря 2026 подмена `issuer` тоже осталась (смотрел по исходникам), так что обновление шлюза расхождение не убирает.

Оговорка о моей схеме: по симптомам режим `provider` у меня включён, но конфиг я построчно с этим текстом не сверял. В статье я описываю механизм по исходникам шлюза и по документации.

Почему Cursor Desktop входит в той же схеме, сказать точно не могу. В его исходники я не заглядывал, так что остаётся наблюдение: вход проходит.

## Соблазнительный фикс: выключить iss в Keycloak

В Keycloak у клиента есть переключатель «Exclude Issuer From Authentication Response» (атрибут `exclude.issuer.from.auth.response`). Он убирает `iss` из ответа. Но объявление `authorization_response_iss_parameter_supported: true` остаётся в метаданных, потому что метаданные относятся к realm, а переключатель к одному клиенту ([обсуждение в issue Keycloak 25419](https://github.com/keycloak/keycloak/issues/25419)). Строгий клиент видит объявленную поддержку, не находит `iss` и отказывает другим сообщением:

```text
Authorization server response missing required issuer: expected https://mcp.example.com/mcp
```

Такое же сообщение есть в [issue Codex 31573](https://github.com/openai/codex/issues/31573), хотя причина там была другая. Кроме того, переключатель выключает для клиента защиту от mix-up атак. Ослаблять проверку ради обхода прокси мне кажется неверным путём.

## Что сходится: шлюз без адаптера

Если убрать `provider`, шлюз остаётся только сервером ресурсов. По коду v1.7.0 в этом случае в метаданных защищённого ресурса `authorization_servers` содержит настоящий `issuer` из конфига, то есть Keycloak. Клиент идёт за метаданными прямо в Keycloak, и три значения из таблицы выше совпадают.

```yaml
# Конфиг собран по примеру examples/mcp-authentication (сценарий A) в репозитории agentgateway
# и по документации Keycloak-гайда. На стенде автора не запускался.
- matches:
  - path: { exact: /mcp }
  - path: { exact: /.well-known/oauth-protected-resource/mcp }
  policies:
    mcpAuthentication:
      mode: strict
      issuer: https://auth.example.com/realms/corp
      audiences: [mcp-gateway]
      jwks:
        url: https://auth.example.com/realms/corp/protocol/openid-connect/certs
      resourceMetadata:
        resource: https://mcp.example.com/mcp
        scopesSupported: [openid]
        bearerMethodsSupported: [header]
```

Три детали, которые легко упустить:

- `jwks.url` нужно указать явно. Без `provider` шлюз ищет ключи по `{issuer}/.well-known/jwks.json`, а у Keycloak они лежат в `/protocol/openid-connect/certs`.
- Audience в токене должен совпасть с `audiences`. Keycloak не поддерживает resource indicators (RFC 8707), поэтому в клиенте нужен mapper, который кладёт эту audience в токен (так сказано в [Keycloak-гайде agentgateway](https://agentgateway.dev/docs/standalone/latest/integrations/auth/keycloak)).
- Keycloak с версии 26.4 отдаёт метаданные и по RFC 8414, на пути `/.well-known/oauth-authorization-server/realms/corp` в корне хоста ([заметки к 26.4](https://github.com/keycloak/keycloak/blob/main/docs/documentation/upgrading/topics/changes/changes-26_4_0.adoc)). Чтобы это работало, путь `/.well-known/` надо открыть в обратном прокси перед Keycloak. Клиент `rmcp` при этом пробует и варианты с `openid-configuration`, так что один открытый путь не единственный вход.

Тот же механизм независимо описан в [разборе на blog.bsdserver.nl](https://blog.bsdserver.nl/an-mcp-gateway-with-keycloak-and-spiffe/): с адаптером Codex падает с этим сообщением, без адаптера вход проходит. Автор там пришёл к тому же выводу про `iss`.

## Цена: нет подставной регистрации клиента

Адаптер заодно отвечал на Dynamic Client Registration вместо Keycloak. Без него клиентам надо явно сказать, какой `client_id` использовать. В Codex это ключ `client_id` в таблице `oauth` сервера (так его сохраняет `codex mcp add --oauth-client-id`, по [документации](https://developers.openai.com/codex/mcp)):

```toml
[mcp_servers.corp-mcp]
url = "https://mcp.example.com/mcp"

[mcp_servers.corp-mcp.oauth]
client_id = "mcp-cli"
```

Секретов здесь нет: клиент публичный, токены Codex хранит в своём хранилище.

## Отдельный маршрут для Codex

Если адаптер нужен остальным клиентам, его можно оставить на основном маршруте, а для Codex сделать второй путь с тем же бэкендом и политикой без `provider`. У `mcpAuthentication` один issuer на маршрут, поэтому клиентов разводят по путям, как это сделано и в разборе bsdserver. Пользователи на Cursor Desktop сейчас работают, поэтому основной маршрут пока остаётся как есть.

## Что я отверг

Идея обойти шлюз и ходить к MCP-серверам напрямую по внутренней сети снимает ошибку, но вместе с ней уходят Keycloak, OTP и проверка группы. Шлюз в этой схеме нужен именно ради них.

## Та же фраза, другие причины

Похожие сообщения Codex может выдавать по разным причинам, и это важно при поиске:

- [Codex 40885](https://github.com/openai/codex/issues/40885): ожидаемый issuer брался из адреса ресурса, а не из `authorization_servers`. Отвергались корректные серверы вроде GitLab. В комментарии к issue пишут, что в 0.165.0 это исправлено; подтверждения от команды Codex в обсуждении я не нашёл.
- [Codex 38944](https://github.com/openai/codex/issues/38944): сервер сам публикует противоречивые метаданные (Meta MCP), и Codex справедливо отказывает. Там просят настройку доверенного issuer для отдельного сервера.
- [Codex 31573](https://github.com/openai/codex/issues/31573): сообщение о пропавшем issuer, причина в самом Codex. По отзывам пользователей в том же issue, исправлено в 0.147.
- Расхождение между подменённым `issuer` и настоящим `iss`, которое разобрано выше.

Если ошибка выглядит так же, версию Codex стоит проверить раньше, чем конфиг шлюза.

## Что я знаю и чего нет

Знаю механизм: клиент сравнивает `issuer` из метаданных с `iss` из ответа, а шлюз в режиме `provider` подменяет первое значение на свой адрес. Знаю, какие настройки возвращают значениям согласие и сколько это стоит.

Не знаю, почему Cursor Desktop эту проверку проходит, и не проверял исправление на своей схеме. Дальше планирую отдельный маршрут для Codex без адаптера.

Как вы разводите клиентов, которые строго проверяют `iss`, и тех, которые не проверяют?

## Ссылки

- [Codex: MCP, раздел OAuth](https://developers.openai.com/codex/mcp)
- [agentgateway: MCP authentication](https://agentgateway.dev/docs/standalone/latest/documentation/configuration/security/authentication/mcp-authn/)
- [agentgateway: Keycloak](https://agentgateway.dev/docs/standalone/latest/integrations/auth/keycloak)
- [agentgateway v1.7.0, auth.rs](https://github.com/agentgateway/agentgateway/blob/v1.7.0/crates/agentgateway/src/mcp/auth.rs)
- [Keycloak: Redirect URIs](https://www.keycloak.org/securing-apps/oidc-layers)
- [Keycloak: RedirectUtils.java](https://github.com/keycloak/keycloak/blob/main/services/src/main/java/org/keycloak/protocol/oidc/utils/RedirectUtils.java)
- [Keycloak issue 55594](https://github.com/keycloak/keycloak/issues/55594)
- [RFC 8252, раздел 7.3](https://www.rfc-editor.org/rfc/rfc8252#section-7.3), [RFC 8414](https://www.rfc-editor.org/rfc/rfc8414), [RFC 9207](https://www.rfc-editor.org/rfc/rfc9207), [RFC 9728](https://www.rfc-editor.org/rfc/rfc9728)
- [Codex 40885](https://github.com/openai/codex/issues/40885), [Codex 38944](https://github.com/openai/codex/issues/38944), [Codex 31573](https://github.com/openai/codex/issues/31573)
- [Разбор на blog.bsdserver.nl](https://blog.bsdserver.nl/an-mcp-gateway-with-keycloak-and-spiffe/)
