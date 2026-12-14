from copy import deepcopy

import pytest

from labs.lab04.analysis import build_report, extract_record

CVE_ID = "CVE-2099-10001"


def report(payload):
    return build_report(extract_record(payload, CVE_ID), CVE_ID, 11)


@pytest.mark.parametrize(
    ("score", "interaction", "expected"),
    [
        (5.9, "REQUIRED", "other"),
        (6.0, "REQUIRED", "review"),
        (6.1, "REQUIRED", "review"),
        (9.8, "NONE", "other"),
    ],
)
def test_variant_11_threshold(payload, score, interaction, expected):
    fields = payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][0][
        "cvssData"
    ]
    fields.update(baseScore=score, userInteraction=interaction)
    assert report(payload)["decision"] == expected


def test_not_found():
    assert report({"vulnerabilities": []}) == {
        "cve_id": CVE_ID,
        "variant": 11,
        "description": None,
        "vuln_status": None,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "rule": {"threshold": 6.0, "field": "userInteraction", "expected": "REQUIRED"},
        "observed": None,
        "decision": "not_found",
    }


@pytest.mark.parametrize(
    ("status", "expected"), [("Rejected", "rejected"), (None, "insufficient_data")]
)
def test_status_short_circuits_score(payload, status, expected):
    cve = payload["vulnerabilities"][0]["cve"]
    if status is None:
        del cve["vulnStatus"]
    else:
        cve["vulnStatus"] = status
    cve["metrics"] = None
    result = report(payload)
    assert result["decision"] == expected
    assert result["vuln_status"] == status
    assert result["description"] == "Synthetic vulnerability for offline API testing."
    assert all(
        result[key] is None for key in ("score", "cvss_version", "vector", "observed")
    )


@pytest.mark.parametrize("missing", ["metrics", "cvssMetricV31", "userInteraction"])
def test_missing_score_or_field(payload, missing):
    cve = payload["vulnerabilities"][0]["cve"]
    metrics = cve["metrics"]
    fields = metrics["cvssMetricV31"][0]["cvssData"]
    container = {"metrics": cve, "cvssMetricV31": metrics, "userInteraction": fields}[
        missing
    ]
    del container[missing]
    assert report(payload)["decision"] == "insufficient_data"


@pytest.mark.parametrize("value", [None, [], 1, "required", "unknown"])
def test_invalid_user_interaction(payload, value):
    payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][0]["cvssData"][
        "userInteraction"
    ] = value
    with pytest.raises(ValueError, match="userInteraction"):
        report(payload)


@pytest.mark.parametrize(
    "value", [True, "9.8", float("nan"), float("inf"), -1, 11, 10**500]
)
def test_invalid_score(payload, value):
    payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][0]["cvssData"][
        "baseScore"
    ] = value
    with pytest.raises(ValueError, match="baseScore"):
        report(payload)


@pytest.mark.parametrize(
    ("types", "source"),
    [
        (("Secondary", "Primary", "Primary"), "second"),
        (("Secondary", "Secondary", "Secondary"), "first"),
    ],
)
def test_score_selection(payload, types, source):
    metrics = payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"]
    template = metrics[0]
    metrics[:] = [
        dict(deepcopy(template), type=kind, source=name)
        for kind, name in zip(types, ("first", "second", "third"), strict=True)
    ]
    metrics[0]["cvssData"].update(baseScore=9.8, userInteraction="NONE")
    metrics[1]["cvssData"].update(baseScore=6.0, userInteraction="REQUIRED")
    original = deepcopy(payload)
    result = report(payload)
    assert result["score_source"] == source
    assert (result["score"], result["observed"], result["decision"]) == (
        (6.0, "REQUIRED", "review") if source == "second" else (9.8, "NONE", "other")
    )
    assert payload == original


@pytest.mark.parametrize(
    "payload", [None, {}, {"vulnerabilities": {}}, {"vulnerabilities": [{}, {}]}]
)
def test_invalid_envelope(payload):
    with pytest.raises(ValueError, match="vulnerabilities"):
        report(payload)


def test_id_mismatch(payload):
    with pytest.raises(ValueError, match="ідентифікатор|Ідентифікатор"):
        extract_record(payload, "CVE-2099-10002")
