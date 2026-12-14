import json
from pathlib import Path

import pandas as pd
import pytest

from labs.lab05.analysis import build_summary, clean_records, correlation, group_summary
from labs.lab05.main import main
from labs.lab05.parsing import COLUMNS, parse_page


def rows(values):
    return pd.DataFrame(
        [
            ["page_1.html", index, identifier, "2026-10-19", "group-1", str(x), y]
            for index, (identifier, x, y) in enumerate(values, start=1)
        ],
        columns=COLUMNS,
    )


def test_parse_card_only_inside_container():
    html = """
    <article class="measurement" data-id="outside"></article>
    <main id="measurements"><article class="measurement featured" data-id="demo">
      <time datetime="2026-10-19">Дата з підписом</time>
      <span class="group"> group-1 </span><span class="x"> 1,5 </span>
    </article></main>
    """
    assert parse_page(html, "page_1.html") == [
        {
            "source_file": "page_1.html",
            "card_index": 1,
            "record_id": "demo",
            "observed_at": "2026-10-19",
            "group": "group-1",
            "x": "1,5",
            "y": "",
        }
    ]


def test_invalid_structure():
    with pytest.raises(ValueError, match="page_2.html"):
        parse_page('<main id="measurements"></main>', "page_2.html")


def test_clean_decimal_comma_missing_and_invalid_y():
    raw = rows([("a", "0", "12,5"), ("b", 2, "—"), ("c", 3, "abc")])
    data = clean_records(raw)
    assert data.clean["x"].tolist() == [0, 2]
    assert data.clean.loc[0, "y"] == 12.5
    assert pd.isna(data.clean.loc[1, "y"])
    assert data.rejected[["record_id", "y", "reason"]].values.tolist() == [
        ["c", "abc", "Некоректне значення y."]
    ]


def test_first_valid_duplicate():
    raw = rows([("a", 0, "abc"), ("a", 1, "10"), ("a", 2, "20")])
    raw.loc[2, "source_file"] = "page_2.html"
    data = clean_records(raw)
    assert data.quality == {
        "raw_count": 3,
        "rejected_count": 1,
        "duplicate_count": 1,
        "clean_count": 1,
        "missing_y_count": 0,
    }
    assert data.clean[["source_file", "card_index", "y"]].values.tolist() == [
        ["page_1.html", 2, 10]
    ]


def test_control_example():
    data = clean_records(rows([("a", 1, "10"), ("b", 2, ""), ("c", 3, "30")]))
    assert group_summary(data.clean, 30).to_dict("records") == [
        {
            "group": "group-1",
            "rows": 3,
            "known_y": 2,
            "missing_y": 1,
            "mean_y": 20,
            "median_y": 20,
            "above_count": 1,
        }
    ]
    summary = build_summary(data, 11, 30)
    assert summary["numpy_summary"] == {"mean_y": 20, "std_y": 10}
    expected = {"pairs": 2, "r": None, "status": "insufficient_data"}
    assert summary["correlation"] == {
        "overall": expected,
        "by_group": {"group-1": expected},
    }


def test_negative_correlation():
    result = correlation(pd.DataFrame({"x": [1, 2, 3], "y": [3, 2, 1]}))
    assert result == {"pairs": 3, "r": pytest.approx(-1), "status": "ok"}


def test_correlation_statuses_for_constant_and_missing():
    assert correlation(pd.DataFrame({"x": [1, 1, 1], "y": [3, 2, 1]})) == {
        "pairs": 3,
        "r": None,
        "status": "constant_input",
    }
    data = clean_records(rows([("a", 1, "—"), ("b", 2, "")]))
    summary = build_summary(data, 11, 50)
    assert summary["numpy_summary"] == {"mean_y": None, "std_y": None}
    result = group_summary(data.clean, 50).iloc[0]
    assert result["above_count"] == 0 and pd.isna(result["median_y"])


def test_cli_full_run_and_protection(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "variant_11"
    destination = tmp_path / "run"
    argv = ["--input-dir", str(source), "--output-dir", str(destination)]
    assert main(argv) == 0
    paths = sorted(destination.iterdir())
    assert [path.name for path in paths] == [
        "clean.csv",
        "group_summary.csv",
        "rejected.csv",
        "summary.json",
    ]
    result = json.loads((destination / "summary.json").read_text(encoding="utf-8"))
    assert result["quality"] == {
        "raw_count": 40,
        "rejected_count": 4,
        "duplicate_count": 2,
        "clean_count": 34,
        "missing_y_count": 2,
    }
    assert result["correlation"]["overall"]["pairs"] == 32
    assert result["correlation"]["by_group"]["group-4"] == {
        "pairs": 8,
        "r": None,
        "status": "constant_input",
    }
    groups = pd.read_csv(destination / "group_summary.csv")
    assert groups["rows"].tolist() == [9, 9, 8, 8]
    assert groups["known_y"].tolist() == [8, 8, 8, 8]
    saved = [path.read_bytes() for path in paths]
    assert main(argv) == 1
    assert [path.read_bytes() for path in paths] == saved
