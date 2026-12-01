# message-mcp

Минимальный MCP-сервер на **Python 3.14** с одним инструментом `send_message(text)`.
Транспорт — stdio, HTTP-клиент — `requests`.

## Установка и запуск

С установленным [uv](https://docs.astral.sh/uv/):

```sh
uv python install 3.14
uv sync --locked
uv run message-mcp
```

Сервер ожидает MCP-запросы через stdin, это не интерактивная консоль.
Пример настройки MCP-клиента (замените путь на свой):

```json
{
  "mcpServers": {
    "message": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/message-mcp", "run", "--locked", "message-mcp"]
    }
  }
}
```

## Где реализовать отправку

В `src/message_mcp/sender.py` замените тело `send_message(text)` своей реализацией.
Сейчас оно намеренно выбрасывает `NotImplementedError`: MCP возвращает ошибку,
а не ложное подтверждение отправки. После реальной отправки возвращайте строку
с подтверждением или ID сообщения. Пустой и состоящий из пробелов текст отклоняется;
остальной текст передаётся без изменений.

HTTP-клиент можно использовать так (это пример, а не готовая отправка):

```python
from message_mcp.http import HTTPClient

with HTTPClient(headers={"Accept": "application/json"}) as client:
    data = client.request_json("POST", "https://your-service.example/messages", json={"text": text})
    response = client.get("https://your-service.example/status", params={"id": "123"})
    print(response.status_code, response.text)  # Только вне stdio-сервера!
```

- `get`, `post`, `put`, `patch`, `delete`, `head`, `options` и `request` возвращают `requests.Response`.
- `request_json` разбирает JSON, для пустого тела возвращает `None`.
- Аргументы `params`, `json`, `data`, `files`, `headers`, `auth` и другие передаются в `requests`.
- Таймауты по умолчанию: 5 секунд на соединение и 30 секунд ожидания данных. Это не общий дедлайн запроса.
- Принимаются только статусы 2xx. Редиректы отключены; при необходимости задайте `allow_redirects=True`.
- Ошибки: `RequestTimeout`, `TransportError`, `HTTPStatusError`, `InvalidJSONError`; общий базовый класс — `HTTPClientError`.
- У `HTTPStatusError` доступны `status_code` и `response` для явной обработки ответа сервиса.
- Автоматических повторов нет, чтобы избежать повторной отправки сообщения. Проверка TLS включена.
- Контекстный менеджер закрывает сессию. Для `stream=True` самостоятельно закройте ответ после чтения.

Секреты получайте из переменных окружения; не храните их в коде. `.env` игнорируется
Git, но автоматически не загружается. Не пишите в stdout при работе MCP: используйте
логирование в stderr. Тексты ошибок HTTP-клиента не включают URL и тело ответа.

## Проверки

```sh
uv run --locked python -m unittest discover -s tests -v
```

Тесты проверяют HTTP-запросы к локальному серверу, JSON, ошибки и отсутствие повторов,
а также настоящий MCP-сеанс по stdio с регистрацией единственного инструмента.
Внешняя отправка не реализована и не тестируется.
