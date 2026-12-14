"""Перевірка використаних полів NVD та формування навчального звіту."""

from dataclasses import dataclass
from typing import Any

RULES = {
    1: (7.0, "attackVector", "NETWORK"),
    2: (8.0, "attackComplexity", "LOW"),
    3: (7.0, "privilegesRequired", "NONE"),
    4: (8.0, "userInteraction", "NONE"),
    5: (7.0, "confidentialityImpact", "HIGH"),
    6: (7.0, "integrityImpact", "HIGH"),
    7: (7.0, "availabilityImpact", "HIGH"),
    8: (9.0, "scope", "CHANGED"),
    9: (5.0, "attackVector", "LOCAL"),
    10: (6.0, "privilegesRequired", "LOW"),
    11: (6.0, "userInteraction", "REQUIRED"),
    12: (6.0, "confidentialityImpact", "LOW"),
    13: (6.0, "integrityImpact", "LOW"),
    14: (6.0, "availabilityImpact", "LOW"),
    15: (8.0, "attackComplexity", "HIGH"),
}

IMPACT = {"NONE", "LOW", "HIGH"}
ALLOWED_VALUES = {
    "attackVector": {"NETWORK", "ADJACENT_NETWORK", "LOCAL", "PHYSICAL"},
    "attackComplexity": {"LOW", "HIGH"},
    "privilegesRequired": {"NONE", "LOW", "HIGH"},
    "userInteraction": {"NONE", "REQUIRED"},
    "scope": {"UNCHANGED", "CHANGED"},
    "confidentialityImpact": IMPACT,
    "integrityImpact": IMPACT,
    "availabilityImpact": IMPACT,
}


class InvalidNvdData(ValueError):
    """Порушення контракту відповіді NVD."""


@dataclass(frozen=True)
class Score:
    value: int | float
    version: str | None
    source: str | None
    vector: str | None
    fields: dict[str, Any]


@dataclass(frozen=True)
class Record:
    description: str | None
    status: str | None
    score: Score | None


def _optional_text(fields: dict[str, Any], key: str) -> str | None:
    if key not in fields:
        return None
    value = fields[key]
    if not isinstance(value, str) or not value.strip():
        raise InvalidNvdData(f"{key} має бути непорожнім рядком.")
    return value


def _description(cve: dict[str, Any]) -> str | None:
    descriptions = cve.get("descriptions", [])
    if not isinstance(descriptions, list):
        raise InvalidNvdData("descriptions має бути списком.")
    english = None
    for item in descriptions:
        if not isinstance(item, dict):
            raise InvalidNvdData("Елемент descriptions має бути об’єктом.")
        language, value = item.get("lang"), item.get("value")
        if not isinstance(language, str) or not isinstance(value, str):
            raise InvalidNvdData("lang і value мають бути рядками.")
        if english is None and language == "en" and value.strip():
            english = value
    return english


def _extract_score(cve: dict[str, Any]) -> Score | None:
    metrics = cve.get("metrics", {})
    if not isinstance(metrics, dict):
        raise InvalidNvdData("metrics має бути об’єктом.")
    scores = metrics.get("cvssMetricV31", [])
    if not isinstance(scores, list) or any(
        not isinstance(item, dict) for item in scores
    ):
        raise InvalidNvdData("cvssMetricV31 має бути списком об’єктів.")
    if not scores:
        return None

    selected = next(
        (item for item in scores if item.get("type") == "Primary"), scores[0]
    )
    fields = selected.get("cvssData")
    if not isinstance(fields, dict):
        raise InvalidNvdData("cvssData має бути об’єктом.")
    value = fields.get("baseScore")
    if type(value) not in (int, float) or not 0 <= value <= 10:
        raise InvalidNvdData("baseScore має бути скінченним числом від 0 до 10.")
    version = _optional_text(fields, "version")
    if version is not None and version != "3.1":
        raise InvalidNvdData('version має дорівнювати "3.1".')
    return Score(
        value,
        version,
        _optional_text(selected, "source"),
        _optional_text(fields, "vectorString"),
        fields.copy(),
    )


def valid_variant(variant: object) -> bool:
    """Перевірити номер варіанта без прийняття bool як числа."""
    return type(variant) is int and variant in RULES


def extract_record(payload: object, cve_id: str) -> Record | None:
    """Витягти опис, статус і вибрану оцінку з копією її полів."""
    matches = payload.get("vulnerabilities") if isinstance(payload, dict) else None
    if not isinstance(matches, list) or len(matches) > 1:
        raise InvalidNvdData("vulnerabilities має містити нуль або один елемент.")
    if not matches:
        return None
    wrapper = matches[0]
    cve = wrapper.get("cve") if isinstance(wrapper, dict) else None
    if not isinstance(cve, dict) or cve.get("id") != cve_id:
        raise InvalidNvdData("Ідентифікатор у відповіді не відповідає запитаному CVE.")
    status = _optional_text(cve, "vulnStatus")
    description = _description(cve)
    score = _extract_score(cve) if status not in (None, "Rejected") else None
    return Record(description, status, score)


def build_report(record: Record | None, cve_id: str, variant: int) -> dict[str, Any]:
    """Застосувати правило варіанта й повернути звіт з усіма полями."""
    if not valid_variant(variant):
        raise InvalidNvdData("Номер варіанта має бути цілим числом від 1 до 15.")
    threshold, field, expected = RULES[variant]
    score = record.score if record else None
    observed = None
    if score and field in score.fields:
        observed = score.fields[field]
        if not isinstance(observed, str) or observed not in ALLOWED_VALUES[field]:
            raise InvalidNvdData(f"{field} містить недопустиме значення.")

    if record is None:
        decision = "not_found"
    elif record.status == "Rejected":
        decision = "rejected"
    elif score is None or observed is None:
        decision = "insufficient_data"
    elif score.value >= threshold and observed == expected:
        decision = "review"
    else:
        decision = "other"

    return {
        "cve_id": cve_id,
        "variant": variant,
        "description": record.description if record else None,
        "vuln_status": record.status if record else None,
        "cvss_version": score.version if score else None,
        "score": score.value if score else None,
        "score_source": score.source if score else None,
        "vector": score.vector if score else None,
        "rule": {"threshold": threshold, "field": field, "expected": expected},
        "observed": observed,
        "decision": decision,
    }
