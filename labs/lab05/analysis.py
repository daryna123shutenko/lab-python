"""Очищення таблиць, групові показники та кореляція."""

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

GROUPS = {"group-1", "group-2", "group-3", "group-4"}


@dataclass
class Cleaned:
    clean: pd.DataFrame
    rejected: pd.DataFrame
    quality: dict[str, int]


def _parse_date(value: str) -> date | None:
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == value else None


def clean_records(raw: pd.DataFrame) -> Cleaned:
    """Відхилити некоректні рядки й залишити першу придатну появу кожного ID."""
    normalized = raw.copy()
    for column in ("record_id", "observed_at", "group", "x", "y"):
        normalized[column] = normalized[column].fillna("").str.strip()

    dates = normalized["observed_at"].map(_parse_date)
    missing_y = normalized["y"].isin(["", "—"])
    x = pd.to_numeric(
        normalized["x"].str.replace(",", ".", regex=False), errors="coerce"
    )
    y = pd.to_numeric(
        normalized["y"].where(~missing_y).str.replace(",", ".", regex=False),
        errors="coerce",
    )
    reasons = pd.Series("", index=raw.index, dtype=object)
    checks = (
        (normalized["record_id"].eq(""), "Відсутній record_id."),
        (dates.isna(), "Некоректна дата observed_at."),
        (~normalized["group"].isin(GROUPS), "Некоректна група."),
        (~np.isfinite(x) | x.lt(0), "Некоректне значення x."),
        (~missing_y & (~np.isfinite(y) | y.lt(0)), "Некоректне значення y."),
    )
    for invalid, message in checks:
        reasons.loc[invalid & reasons.eq("")] = message

    valid = reasons.eq("")
    rejected = raw.loc[~valid].assign(reason=reasons.loc[~valid])
    usable = normalized.loc[valid].assign(observed_at=dates, x=x, y=y)
    clean = usable.drop_duplicates("record_id", keep="first").reset_index(drop=True)
    quality = {
        "raw_count": len(raw),
        "rejected_count": len(rejected),
        "duplicate_count": len(usable) - len(clean),
        "clean_count": len(clean),
        "missing_y_count": int(clean["y"].isna().sum()),
    }
    if (
        quality["raw_count"]
        != quality["rejected_count"]
        + quality["duplicate_count"]
        + quality["clean_count"]
    ):
        raise ValueError("Порушено баланс кількості рядків.")
    return Cleaned(clean, rejected, quality)


def group_summary(clean: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Порахувати статистики для кожної групи та кількість значень y >= T."""
    groups = clean.assign(above=clean["y"].ge(threshold)).groupby("group", sort=True)
    result = groups.agg(
        rows=("y", "size"),
        known_y=("y", "count"),
        mean_y=("y", "mean"),
        median_y=("y", "median"),
        above_count=("above", "sum"),
    )
    result["missing_y"] = result["rows"] - result["known_y"]
    return result.reset_index()[
        ["group", "rows", "known_y", "missing_y", "mean_y", "median_y", "above_count"]
    ]


def correlation(frame: pd.DataFrame) -> dict[str, int | float | str | None]:
    """Обчислити кореляцію Пірсона за повними парами з одного рядка."""
    pairs = frame[["x", "y"]].dropna().to_numpy(dtype=float)
    count = len(pairs)
    if count < 3:
        return {"pairs": count, "r": None, "status": "insufficient_data"}
    x, y = pairs.T
    if np.all(x == x[0]) or np.all(y == y[0]):
        return {"pairs": count, "r": None, "status": "constant_input"}
    r = float(pearsonr(x, y).statistic)
    if not np.isfinite(r):
        raise ValueError("Не вдалося отримати скінченний коефіцієнт Пірсона.")
    return {"pairs": count, "r": r, "status": "ok"}


def build_summary(data: Cleaned, variant: int, threshold: float) -> dict:
    """Побудувати JSON-сумісне зведення якості, статистик та кореляцій."""
    values = data.clean["y"].dropna().to_numpy(dtype=float)
    mean_y = std_y = None
    if values.size:
        with np.errstate(over="ignore", invalid="ignore"):
            mean_y = float(np.mean(values))
            std_y = float(np.std(values, ddof=0))
        if not np.isfinite([mean_y, std_y]).all():
            raise ValueError(
                "Середнє або стандартне відхилення не є скінченним числом."
            )
    groups = data.clean.groupby("group", sort=True)
    return {
        "variant": variant,
        "threshold": threshold,
        "quality": data.quality,
        "numpy_summary": {"mean_y": mean_y, "std_y": std_y},
        "correlation": {
            "overall": correlation(data.clean),
            "by_group": {group: correlation(frame) for group, frame in groups},
        },
    }
