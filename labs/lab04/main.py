"""Командний інтерфейс для формування звіту за ідентифікатором CVE."""

import argparse
import json
import re
import sys
from pathlib import Path

from shared.student import VARIANT_NUMBER

from .analysis import build_report, extract_record, valid_variant
from .api_client import FetchError, fetch_response


def _cve_identifier(value: str) -> str:
    if not re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,}", value):
        raise argparse.ArgumentTypeError(
            "Очікується ідентифікатор формату CVE-YYYY-NNNN."
        )
    return value


def load_response(path: Path) -> object:
    """Прочитати синтетичну відповідь із файлу UTF-8."""
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    """Обробити локальну або мережеву відповідь і повернути код завершення."""
    parser = argparse.ArgumentParser(description="Навчальний звіт за записом NVD.")
    parser.add_argument("--cve", required=True, type=_cve_identifier)
    parser.add_argument("--input", type=Path, help="Файл із локальною відповіддю NVD")
    args = parser.parse_args(argv)
    if not valid_variant(VARIANT_NUMBER):
        print("Номер варіанта має бути цілим числом від 1 до 15.", file=sys.stderr)
        return 2

    try:
        payload = (
            load_response(args.input)
            if args.input is not None
            else fetch_response(args.cve)
        )
        report = build_report(
            extract_record(payload, args.cve), args.cve, VARIANT_NUMBER
        )
    except OSError:
        print("Не вдалося прочитати файл відповіді.", file=sys.stderr)
        return 1
    except (UnicodeError, json.JSONDecodeError):
        print("Файл відповіді має містити коректний JSON у UTF-8.", file=sys.stderr)
        return 1
    except (FetchError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
