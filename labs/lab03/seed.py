import sqlite3
from typing import Annotated

from pydantic import Field

from .database import BASE_DIR, initialize_database
from .repository import seed_database
from .schemas import CategoryRead, InputModel, RecordCreate


class SeedData(InputModel):
    categories: Annotated[list[CategoryRead], Field(min_length=3, max_length=3)]
    records: Annotated[list[RecordCreate], Field(min_length=8, max_length=8)]


def main() -> None:
    """Перевірити JSON і додати навчальні дані до порожньої бази."""
    try:
        initialize_database()
        seed = SeedData.model_validate_json(
            (BASE_DIR / "data" / "seed.json").read_bytes()
        )
        inserted = seed_database(
            [(item.id, item.name) for item in seed.categories], seed.records
        )
    except (OSError, ValueError, sqlite3.Error) as error:
        raise SystemExit(
            f"Не вдалося заповнити базу. Дані не додано: {error}"
        ) from None
    if inserted:
        print("Додано 3 категорії та 8 записів.")
    else:
        print("База вже містить дані. Початкове заповнення пропущено.")


if __name__ == "__main__":
    main()
