# JSON Path Extractor (FastAPI)

Микросервис на FastAPI: на вход принимает JSON (`data`) и строку-ключ/путь (`path`), на выходе возвращает значение по этому пути.

Поддерживаемые формы пути:
- Бракет-нотация для словарей и списков: `['key']`, `["key"]`, `[0]`
- Цепочки: `['1'][0]['key']`
- Коротко: `key`, `key.sub` (dot-нотация опционально), `[1]`

## Как запустить

1) Установить зависимости:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Запустить сервер:

```bash
uvicorn app.main:app --reload --port 8000
```

3) Открыть Swagger:

- http://127.0.0.1:8000/docs

## Примеры

Запрос:

```bash
curl -X POST http://127.0.0.1:8000/extract \
  -H 'Content-Type: application/json' \
  -d '{
    "data": {"1": [{"key": "value"}]},
    "path": "[\"1\"][0][\"key\"]"
  }'
```

Ответ:

```json
{"result":"value"}
```

Простой индекс списка:

```bash
curl -X POST http://127.0.0.1:8000/extract \
  -H 'Content-Type: application/json' \
  -d '{
    "data": [10, 20, 30],
    "path": "[1]"
  }'
```

Ответ: `{"result":20}`

Dot-нотация (опционально):

```bash
curl -X POST http://127.0.0.1:8000/extract \
  -H 'Content-Type: application/json' \
  -d '{
    "data": {"a": {"b": [1,2,3]}},
    "path": "a.b[2]"
  }'
```

Ответ: `{"result":3}`

## Примечания
- Не используется `eval`, парсер безопасный и толерантен к пробелам.
- При ошибке пути вернется 400 с сообщением об ошибке.
