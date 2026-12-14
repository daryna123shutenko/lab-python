"""Клієнт публічного каталогу NVD."""

import os

import requests

API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"


class FetchError(Exception):
    """Безпечне повідомлення про помилку отримання відповіді."""


def build_headers() -> dict[str, str]:
    """Сформувати заголовки, читаючи необов’язковий ключ під час виклику."""
    headers = {"Accept": "application/json"}
    api_key = os.getenv("NVD_API_KEY", "").strip()
    if api_key:
        headers["apiKey"] = api_key
    return headers


def fetch_response(cve_id: str) -> object:
    """Отримати й декодувати одну відповідь NVD."""
    try:
        response = requests.get(
            API_URL,
            params={"cveId": cve_id},
            headers=build_headers(),
            timeout=(3.05, 10),
            allow_redirects=False,
        )
        response.raise_for_status()
    except requests.exceptions.Timeout:
        raise FetchError("Перевищено час очікування відповіді NVD.") from None
    except requests.exceptions.ConnectionError:
        raise FetchError("Не вдалося підключитися до NVD.") from None
    except requests.exceptions.HTTPError as error:
        status = (
            error.response.status_code
            if error.response is not None
            else response.status_code
        )
        raise FetchError(f"Помилка HTTP від NVD: {status}.") from None
    except requests.exceptions.RequestException:
        raise FetchError("Не вдалося виконати запит до NVD.") from None

    if response.status_code != 200:
        raise FetchError(f"Неочікуваний статус HTTP від NVD: {response.status_code}.")
    try:
        return response.json()
    except requests.exceptions.JSONDecodeError:
        raise FetchError("Відповідь NVD містить некоректний JSON.") from None
