# Лабораторна робота №3

Шутенко Дарина, КБ-204, варіант 11. API зберігає навчальні вимірювання завантаження каналів `internet`, `vpn` та `backup_link`. Значення `value` — відсоток від 0 до 100 включно. Поріг — 70%. Поле `status` показує стан перевірки вимірювання.

## Запуск у терміналі VS Code

З кореня репозиторію, Python 3.10 або новіший:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m labs.lab03.database
python -m labs.lab03.seed
python -m uvicorn labs.lab03.main:app --reload --host 127.0.0.1 --port 8000
```

Swagger UI відкривається на <http://127.0.0.1:8000/docs>, схема — на <http://127.0.0.1:8000/openapi.json>. На порожній базі seed додає три категорії та вісім записів. Повторний запуск залишає наявні дані.

## Приклади запитів

```bash
curl -i http://127.0.0.1:8000/ping
curl -i http://127.0.0.1:8000/student
curl -i http://127.0.0.1:8000/categories
curl -i 'http://127.0.0.1:8000/records?category_id=1&min_value=70&limit=2&offset=1'
curl -i -X POST http://127.0.0.1:8000/records \
  -H 'Content-Type: application/json' \
  -d '{"code":"V11-TEST","title":"Перевірка каналу","category_id":1,"value":75,"status":"new"}'
```

У Swagger прочитай створений запис через `GET /records/{record_id}`, потім через `PUT` передай усі п’ять полів, наприклад зі статусом `done`. `DELETE` має повернути 204 без тіла.

### Перевірка скасування пакета

```bash
curl -s 'http://127.0.0.1:8000/records?limit=100' | python -c 'import json,sys; r=json.load(sys.stdin); print(len(r), [x["code"] for x in r])'
curl -i -X POST http://127.0.0.1:8000/records/bulk \
  -H 'Content-Type: application/json' \
  -d '[{"code":"V11-ROLLBACK","title":"Перший запис пакета","category_id":1,"value":40,"status":"new"},{"code":"V11-01","title":"Дублікат коду","category_id":2,"value":50,"status":"new"}]'
curl -s 'http://127.0.0.1:8000/records?limit=100' | python -c 'import json,sys; r=json.load(sys.stdin); print(len(r), [x["code"] for x in r])'
```

На початковій базі очікується 409 і вісім записів до та після запиту, без коду `V11-ROLLBACK`. Для сценарію з відсутньою категорією заміни код другого запису на `V11-UNKNOWN` та постав `category_id: 999`. Очікується 404 і той самий список.

## Перевірка стилю

```bash
ruff check labs/lab03
ruff format --check labs/lab03
ruff check .
ruff format --check .
```
