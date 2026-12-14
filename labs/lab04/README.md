# Лабораторна робота №4

Шутенко Дарина, КБ-204, варіант 11. Консольна утиліта читає запис NVD CVE API 2.0 і формує JSON-звіт за оцінкою CVSS v3.1. Правило варіанта повертає `review`, якщо `baseScore >= 6.0` і `userInteraction == "REQUIRED"`. Ця метрика показує, чи потрібна дія користувача. Оцінка й ознака беруться з одного елемента CVSS.

## Встановлення

З кореня репозиторію в Python 3.12 або новішому:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Локальний запуск

```bash
python -m labs.lab04.main --cve CVE-2099-10001 --input labs/lab04/data/nvd_sample.json
```

Файл відтворює синтетичну відповідь з методички. Для нього `score` дорівнює `9.8`, `observed` дорівнює `NONE`, а `decision` дорівнює `other`.

## Запуск із NVD

```bash
python -m labs.lab04.main --cve CVE-2021-44228
```

За доступності NVD виконайте один ручний запит. Необов’язковий ключ передається із змінної середовища `NVD_API_KEY`. Синтетичний CVE використовується з локальним файлом.

## Формат звіту

JSON містить `cve_id`, `variant`, `description`, `vuln_status`, `cvss_version`, `score`, `score_source`, `vector`, `rule`, `observed` і `decision`. Відсутні значення мають форму `null`. Можливі рішення: `not_found`, `rejected`, `insufficient_data`, `review`, `other`. Код завершення 0 означає сформований звіт, 1 — помилку даних або отримання відповіді, 2 — помилку аргументів або номера варіанта.

## Перевірка

```bash
python -m pytest labs/lab04/tests -q
ruff check labs/lab04
ruff format --check labs/lab04
```

Тести підмінюють мережевий виклик. За `REQUIRED` результат для 5.9 — `other`, для 6.0 та 6.1 — `review`. Оцінки, змінені в цих тестах, використовуються лише для перевірки порога.
