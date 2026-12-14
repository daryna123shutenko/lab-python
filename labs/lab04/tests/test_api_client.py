from unittest.mock import Mock

import pytest
import requests

from labs.lab04 import api_client

CVE_ID = "CVE-2099-10001"


@pytest.mark.parametrize(
    ("key", "headers"),
    [
        (None, {"Accept": "application/json"}),
        ("   ", {"Accept": "application/json"}),
        (
            " training-token ",
            {"Accept": "application/json", "apiKey": "training-token"},
        ),
    ],
)
def test_fetch_request(monkeypatch, key, headers):
    if key is not None:
        monkeypatch.setenv("NVD_API_KEY", key)
    payload = {"vulnerabilities": []}
    response = Mock(spec=requests.Response, status_code=200)
    response.json.return_value = payload
    get = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, "get", get)

    assert api_client.fetch_response(CVE_ID) == payload
    get.assert_called_once_with(
        api_client.API_URL,
        params={"cveId": CVE_ID},
        headers=headers,
        timeout=(3.05, 10),
        allow_redirects=False,
    )
    response.raise_for_status.assert_called_once_with()


@pytest.mark.parametrize(
    "error", [requests.exceptions.Timeout, requests.exceptions.ConnectionError]
)
def test_network_errors(monkeypatch, error):
    monkeypatch.setattr(api_client.requests, "get", Mock(side_effect=error("secret")))
    with pytest.raises(api_client.FetchError) as result:
        api_client.fetch_response(CVE_ID)
    assert "secret" not in str(result.value)


@pytest.mark.parametrize("status", [302, 404, 429, 500])
def test_http_status(monkeypatch, status):
    response = Mock(spec=requests.Response, status_code=status)
    if status >= 400:
        response.raise_for_status.side_effect = requests.exceptions.HTTPError(
            "secret", response=response
        )
    monkeypatch.setattr(api_client.requests, "get", Mock(return_value=response))

    with pytest.raises(api_client.FetchError, match=str(status)) as result:
        api_client.fetch_response(CVE_ID)
    response.json.assert_not_called()
    assert "secret" not in str(result.value)


def test_invalid_api_json(monkeypatch):
    response = Mock(spec=requests.Response, status_code=200)
    response.json.side_effect = requests.exceptions.JSONDecodeError(
        "Invalid JSON", "{", 1
    )
    monkeypatch.setattr(api_client.requests, "get", Mock(return_value=response))
    with pytest.raises(api_client.FetchError, match="JSON"):
        api_client.fetch_response(CVE_ID)
