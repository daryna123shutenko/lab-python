"""Командний запуск аналізу двох HTML-сторінок."""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from shared.student import VARIANT_NUMBER

from .analysis import build_summary, clean_records, group_summary
from .parsing import COLUMNS, parse_page

THRESHOLD = 50


def run(input_dir: Path, output_dir: Path) -> None:
    """Прочитати дані, обчислити результати та записати чотири файли."""
    if VARIANT_NUMBER != 11:
        raise ValueError("Ця лабораторна реалізує варіант 11.")
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        raise ValueError(f"{output_dir}: потрібен новий або порожній каталог.")
    records = []
    for filename in ("page_1.html", "page_2.html"):
        path = input_dir / filename
        try:
            html = path.read_text(encoding="utf-8")
        except UnicodeError as error:
            raise ValueError(f"{path}: файл має бути закодований у UTF-8.") from error
        records.extend(parse_page(html, str(path)))

    # У первинній таблиці зберігаємо коротке ім’я, а в помилках — повний шлях.
    raw = pd.DataFrame(records, columns=COLUMNS)
    raw["source_file"] = raw["source_file"].map(lambda source: Path(source).name)
    data = clean_records(raw)
    if data.clean.empty:
        raise ValueError(f"{input_dir}: після очищення немає придатних рядків.")
    summary = json.dumps(
        build_summary(data, VARIANT_NUMBER, THRESHOLD),
        ensure_ascii=False,
        allow_nan=False,
        indent=2,
    )
    groups = group_summary(data.clean, THRESHOLD)

    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise ValueError(f"{output_dir}: каталог результатів має бути порожнім.")
    try:
        for filename, frame in (
            ("clean.csv", data.clean),
            ("rejected.csv", data.rejected),
            ("group_summary.csv", groups),
        ):
            with (output_dir / filename).open(
                "x", encoding="utf-8", newline=""
            ) as stream:
                frame.to_csv(stream, index=False)
        with (output_dir / "summary.json").open("x", encoding="utf-8") as stream:
            stream.write(summary + "\n")
    except OSError as error:
        raise ValueError(
            f"{output_dir}: запис не завершено, результати неповні. {error}"
        ) from error


def main(argv: list[str] | None = None) -> int:
    """Повернути код виконання CLI й пояснити очікувані помилки."""
    parser = argparse.ArgumentParser(description="Аналіз урожаю за даними HTML.")
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        run(args.input_dir, args.output_dir)
    except (OSError, ValueError) as error:
        print(f"Помилка: {error}", file=sys.stderr)
        return 1
    print(f"Створено 4 файли результатів у {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
