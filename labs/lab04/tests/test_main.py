import json
from unittest.mock import Mock

import pytest

from labs.lab04 import main

CVE_ID = "CVE-2099-10001"


def test_offline_report(sample_path, monkeypatch, capsys):
    fetch = Mock(side_effect=AssertionError("Локальний запуск звернувся до мережі"))
    monkeypatch.setattr(main, "fetch_response", fetch)
    assert main.main(["--cve", CVE_ID, "--input", str(sample_path)]) == 0
    result = capsys.readouterr()
    assert result.err == ""
    assert json.loads(result.out) == {
        "cve_id": CVE_ID,
        "variant": 11,
        "description": "Synthetic vulnerability for offline API testing.",
        "vuln_status": "Analyzed",
        "cvss_version": "3.1",
        "score": 9.8,
        "score_source": "nvd@nist.gov",
        "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "rule": {"threshold": 6.0, "field": "userInteraction", "expected": "REQUIRED"},
        "observed": "NONE",
        "decision": "other",
    }
    fetch.assert_not_called()


@pytest.mark.parametrize(
    ("content", "message"),
    [(None, "прочитати"), ("{", "JSON"), ("{}", "vulnerabilities")],
)
def test_file_errors(tmp_path, capsys, content, message):
    path = tmp_path / "response.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert main.main(["--cve", CVE_ID, "--input", str(path)]) == 1
    out, err = capsys.readouterr()
    assert not out and message in err


@pytest.mark.parametrize("variant", [0, 16, True, "11"])
def test_invalid_variant(monkeypatch, capsys, variant):
    monkeypatch.setattr(main, "VARIANT_NUMBER", variant)
    assert main.main(["--cve", CVE_ID]) == 2
    out, err = capsys.readouterr()
    assert not out and "варіанта" in err


@pytest.mark.parametrize(
    "argv", [[], ["--cve", "cve-2099-10001"], ["--cve", "CVE-2099-123"]]
)
def test_invalid_arguments(argv):
    with pytest.raises(SystemExit) as result:
        main.main(argv)
    assert result.value.code == 2


def test_network_cli_reports_not_found(monkeypatch, capsys):
    fetch = Mock(return_value={"vulnerabilities": []})
    monkeypatch.setattr(main, "fetch_response", fetch)
    assert main.main(["--cve", CVE_ID]) == 0
    assert json.loads(capsys.readouterr().out)["decision"] == "not_found"
    fetch.assert_called_once_with(CVE_ID)
