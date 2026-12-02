# message-mcp

Минимальный MCP-сервер на **Python 3.14** с одним инструментом `send_message(text)`.
Транспорт — stdio, HTTP-клиент — `requests`.

## Установка: pip + venv

Нужен установленный **Python 3.14**. Зависимости описаны в `pyproject.toml`;
`pip install -e .` установит их вместе с проектом в режиме разработки.

### Windows (PowerShell)

Установите Python 3.14 с [python.org](https://www.python.org/downloads/windows/)
и Git. Затем выполните:

```powershell
git clone --branch master https://github.com/vakadevbot/message-mcp.git
cd message-mcp
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
Copy-Item config.example.toml config.toml
notepad config.toml
```

Если репозиторий уже скачан, начните с перехода в его каталог. Если `config.toml`
уже существует, сохраните его настройки и пропустите `Copy-Item`.
В `config.toml` укажите URL, как описано ниже.

Для ручного запуска из каталога репозитория:

```powershell
.\.venv\Scripts\python.exe -m message_mcp.server
```

Активация окружения не требуется: команды используют Python прямо из `.venv`.
Это также позволяет обойтись без изменения PowerShell Execution Policy.

### Linux / macOS

```sh
git clone --branch master https://github.com/vakadevbot/message-mcp.git
cd message-mcp
python3.14 -m venv .venv
.venv/bin/python -m pip install -e .
cp -n config.example.toml config.toml
# Укажите свой URL в config.toml перед отправкой.
.venv/bin/python -m message_mcp.server
```

Сервер ожидает MCP-запросы через stdin, это не интерактивная консоль.
При подключении к OpenCode он запускается автоматически; отдельный ручной запуск
не нужен. Для остановки ручного запуска нажмите Ctrl+C.

Если раньше использовалось окружение другого менеджера пакетов, создайте новое
через `python -m venv` (например, `.venv-pip`) и используйте его путь в командах
и настройках OpenCode. Готовое виртуальное окружение между Linux и Windows не переносится.

## Настройка отправки

Скопируйте `config.example.toml` в `config.toml` и укажите URL:

```toml
url = "https://your-service.example/messages"
```

По умолчанию файл ищется в текущей рабочей директории. Для другого расположения
задайте переменную окружения `MESSAGE_MCP_CONFIG` с абсолютным путём к TOML-файлу.
В OpenCode используйте для неё поле `environment`, как в примере ниже.

При каждом вызове `send_message(text)` сервер читает конфиг и отправляет POST на `url`
с JSON-телом `{"message": text}` и `Content-Type: application/json`.
Пустой или состоящий из пробелов текст отклоняется, остальной передаётся без изменений.
Ответ 2xx (включая 204 без тела) возвращает подтверждение приёма запроса сервером;
тело ответа не разбирается. Это не гарантия фактической доставки получателю.
Ошибки конфигурации, HTTP-статусы вне 2xx, таймауты и сетевые ошибки возвращаются
как ошибки инструмента MCP. Редиректы не выполняются, автоматических повторов нет.
Локальный `config.toml` исключён из Git.

## Подключение к OpenCode на Windows

1. Выполните установку выше и заполните `config.toml`.
2. Проверьте версию OpenCode командой `opencode --version`: форматы конфигурации
   для 1.x и 2.x отличаются.
3. Создайте `opencode.json` в каталоге проекта, из которого будете запускать OpenCode.
   Чтобы подключение работало во всех проектах, используйте глобальный файл
   `%USERPROFILE%\.config\opencode\opencode.json` (при стандартном расположении конфигурации).
   Если файл уже есть, добавьте только настройки MCP, сохранив остальные параметры.

Замените `C:/projects/message-mcp` на **абсолютный путь** к своему checkout.
В JSON удобно использовать `/`; для обратного слеша требуется экранирование `\\`.
Команда запускает Python из виртуального окружения без активации и не зависит от
рабочего каталога OpenCode. Путь к конфигу отправки также абсолютный.

### OpenCode 2.x

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "message": {
        "type": "local",
        "command": [
          "C:/projects/message-mcp/.venv/Scripts/python.exe",
          "-m",
          "message_mcp.server"
        ],
        "environment": {
          "MESSAGE_MCP_CONFIG": "C:/projects/message-mcp/config.toml"
        }
      }
    }
  }
}
```

### OpenCode 1.x

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "message": {
      "type": "local",
      "command": [
        "C:/projects/message-mcp/.venv/Scripts/python.exe",
        "-m",
        "message_mcp.server"
      ],
      "enabled": true,
      "environment": {
        "MESSAGE_MCP_CONFIG": "C:/projects/message-mcp/config.toml"
      }
    }
  }
}
```

### Проверка подключения

Перезапустите OpenCode после изменения его конфигурации. Из каталога проекта выполните:

```powershell
opencode mcp list
opencode
```

У сервера `message` должен быть статус подключения. Затем попросите OpenCode:

> Используй инструмент send_message сервера message и отправь текст «Привет».

Этот вызов отправит реальный POST на URL из `config.toml`. Статус подключения
проверяет запуск MCP, а доступность endpoint проверяется только при вызове инструмента.

Если подключение не работает:

- `No module named message_mcp`: выполните `-m pip install -e .` именно тем
  `python.exe`, который указан в `command`, из каталога репозитория.
- Процесс не запускается: проверьте абсолютный путь к `.venv/Scripts/python.exe`.
- Ошибка схемы OpenCode: выберите пример для своей версии — в 2.x серверы
  находятся в `mcp.servers`, в 1.x — непосредственно в `mcp`.
- `Cannot read config file`: проверьте путь `MESSAGE_MCP_CONFIG` в `environment`.
- HTTP-ошибка или таймаут: проверьте URL и доступность сервиса отправки.

Формат сверён с официальной документацией OpenCode:
[2.x](https://github.com/anomalyco/opencode/blob/dev/services/site/src/docs/content/mcp-servers.mdx),
[1.x](https://github.com/anomalyco/opencode/blob/dev/services/site/src/docs/v1/content/mcp-servers.mdx).

## HTTP-клиент

В `src/message_mcp/http.py` доступны вспомогательные методы:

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

## Логирование stdout и stderr

При запуске через `python -m message_mcp.server` или команду `message-mcp`
в папке проекта автоматически создаётся `logs`. Для каждого запуска создаётся
отдельный текстовый файл `message-mcp-<время UTC>-<PID>.txt`.
При установке через `pip install -e .` это папка рядом с `pyproject.toml`,
даже если OpenCode запускается из другого каталога.

В файл без дополнительных префиксов дублируется весь вывод рабочего процесса
в stdout и stderr: ответы MCP, сообщения библиотек, исключения и traceback,
включая запись через бинарные потоки. Вывод продолжает поступать в исходные
потоки без изменения байтов, поэтому stdio-протокол MCP сохраняется.
Оба потока объединяются по мере чтения; точный порядок между stdout и stderr
не гарантируется. Запросы из stdin отдельно не записываются.

Логи записываются сразу, в UTF-8 для текстового вывода Python. Папка `logs/`
исключена из Git. Автоматического удаления старых файлов нет — удаляйте их
при необходимости. Поскольку вывод копируется полностью, файл содержит те же
данные, что stdout/stderr, без маскирования. Если файл создать или записать
невозможно, сервер завершится с ошибкой.

## Проверки

Windows (PowerShell):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Linux / macOS:

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Тесты проверяют HTTP-запросы к локальному серверу, JSON, ошибки и отсутствие повторов,
а также настоящий MCP-сеанс по stdio с регистрацией единственного инструмента.
Отправка POST проверяется на локальном HTTP-сервере через MCP. Внешний endpoint требует вашего URL в конфиге.
