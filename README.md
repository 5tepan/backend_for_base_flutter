# backend_for_base_flutter

Минимальный backend на Python/FastAPI под мобильный шаблон `base_flutter_proj`.

Он реализует только то, что нужно Flutter-шаблону для старта интеграции:
- `auth/*` (телефон + код, refresh token)
- `app/settings`
- `shop/products*`
- `forms/{formId}/schema` (динамические формы, public)
- `chats/rooms*` и `chats/rooms/{room_id}/messages*` (+ typing)
- WebSocket `/ws` + `broadcasting/auth` для real-time чата

Серверный контракт ответа соответствует ожиданиям клиента:
```json
{
  "data": {},
  "meta": { "success": true }
}
```

## Быстрый старт (локально)

1. Установить зависимости:
```bash
make install
```

2. Скопировать конфиг:
```bash
cp .env.example .env
```

3. Запустить сервер:
```bash
make run
```

По умолчанию backend будет доступен в `http://localhost:8000/api/*`.

WebSocket: `ws://localhost:8000/ws?token={access_token}`

Проверка: `curl http://localhost:8000/api/health`

## Swagger / OpenAPI

При `make run` доступны на корне сервера:

- http://localhost:8000/docs — Swagger UI
- http://localhost:8000/redoc — ReDoc
- http://localhost:8000/openapi.json — OpenAPI JSON

## Персистентность

Данные сохраняются между перезапусками:

- SQLite (`dev.db`): users, refresh tokens, pending auth codes, chat rooms/messages/attachments metadata
- Диск (`./uploads/`): файлы вложений чата

## Примечания по auth

- `access_token` — JWT с claim `exp` (чтобы клиент мог определять истечение).
- При проблемах с access token API возвращает `meta.invalidAccessToken = true`,
  чтобы Flutter мог автоматически дернуть refresh.
- Локальный код подтверждения: `1234`.

## Тесты / линт
```bash
make lint
make format
make test
```
