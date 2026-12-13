from __future__ import annotations

import sqlite3
from contextlib import closing
from typing import TYPE_CHECKING, NoReturn

from .database import get_connection

if TYPE_CHECKING:
    from .schemas import RecordCreate, Status

RECORDS = """
SELECT r.id, r.code, r.title, r.category_id, r.value, r.status,
       c.name AS category_name
FROM records AS r JOIN categories AS c ON c.id = r.category_id
"""
INSERT_RECORD = """
INSERT INTO records (code, title, category_id, value, status) VALUES (?, ?, ?, ?, ?)
"""


class NotFoundError(Exception):
    """Запис або категорія відсутні."""


class ConflictError(Exception):
    """Зміна порушує унікальність або зв’язок між таблицями."""


def _record_values(record: RecordCreate) -> tuple[str, str, int, float, Status]:
    return record.code, record.title, record.category_id, record.value, record.status


def _read_record(connection: sqlite3.Connection, record_id: int) -> dict:
    row = connection.execute(RECORDS + " WHERE r.id = ?", (record_id,)).fetchone()
    if row is None:
        raise NotFoundError("Запис не знайдено")
    return dict(row)


def list_categories() -> list[dict]:
    """Повернути категорії в порядку їхніх id."""
    with closing(get_connection()) as connection:
        return [
            dict(row)
            for row in connection.execute("SELECT * FROM categories ORDER BY id")
        ]


def create_category(name: str) -> dict:
    """Створити категорію з унікальною назвою."""
    with closing(get_connection()) as connection, connection:
        try:
            cursor = connection.execute(
                "INSERT INTO categories (name) VALUES (?)", (name,)
            )
        except sqlite3.IntegrityError as error:
            if "UNIQUE constraint failed" in str(error):
                raise ConflictError("Категорія з такою назвою вже існує") from error
            raise
        return {"id": cursor.lastrowid, "name": name}


def delete_category(category_id: int) -> None:
    """Видалити категорію, якщо в ній немає записів."""
    with closing(get_connection()) as connection, connection:
        try:
            cursor = connection.execute(
                "DELETE FROM categories WHERE id = ?", (category_id,)
            )
        except sqlite3.IntegrityError as error:
            # SQLite може повідомляти ON DELETE RESTRICT як помилку тригера.
            if "FOREIGN KEY constraint failed" in str(error):
                raise ConflictError("Категорія містить записи") from error
            raise
        if not cursor.rowcount:
            raise NotFoundError("Категорію не знайдено")


def get_record(record_id: int) -> dict:
    """Прочитати запис разом із назвою категорії."""
    with closing(get_connection()) as connection:
        return _read_record(connection, record_id)


def list_records(
    category_id: int | None,
    status: Status | None,
    min_value: float | None,
    q: str | None,
    limit: int,
    offset: int,
) -> list[dict]:
    """Відібрати записи й повернути одну сторінку."""
    filters = (
        ("r.category_id = ?", category_id),
        ("r.status = ?", status),
        ("r.value >= ?", min_value),
        ("instr(r.title, ?) > 0", q),
    )
    conditions = [condition for condition, value in filters if value is not None]
    parameters = [value for _, value in filters if value is not None]
    query = RECORDS
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY r.id LIMIT ? OFFSET ?"
    with closing(get_connection()) as connection:
        return [
            dict(row) for row in connection.execute(query, (*parameters, limit, offset))
        ]


def _raise_record_error(error: sqlite3.IntegrityError) -> NoReturn:
    # Зовнішній ключ перевіряється SQLite в самій транзакції запису.
    constraint = str(error)
    if "FOREIGN KEY constraint failed" in constraint:
        raise NotFoundError("Категорію не знайдено") from error
    if "UNIQUE constraint failed" in constraint:
        raise ConflictError("Запис із таким кодом уже існує") from error
    raise error


def create_records(records: list[RecordCreate]) -> list[dict]:
    """Створити записи разом і скасувати всі вставки за помилки."""
    with closing(get_connection()) as connection, connection:
        created = []
        try:
            for record in records:
                cursor = connection.execute(INSERT_RECORD, _record_values(record))
                created.append(_read_record(connection, cursor.lastrowid))
        except sqlite3.IntegrityError as error:
            _raise_record_error(error)
        return created


def create_record(record: RecordCreate) -> dict:
    """Створити один запис."""
    return create_records([record])[0]


def replace_record(record_id: int, record: RecordCreate) -> dict:
    """Замінити всі поля запису, зберігши його id."""
    with closing(get_connection()) as connection, connection:
        try:
            cursor = connection.execute(
                """
                UPDATE records SET code = ?, title = ?, category_id = ?, value = ?, status = ?
                WHERE id = ?
                """,
                (*_record_values(record), record_id),
            )
        except sqlite3.IntegrityError as error:
            _raise_record_error(error)
        if not cursor.rowcount:
            raise NotFoundError("Запис не знайдено")
        return _read_record(connection, record_id)


def delete_record(record_id: int) -> None:
    """Видалити запис за id."""
    with closing(get_connection()) as connection, connection:
        cursor = connection.execute("DELETE FROM records WHERE id = ?", (record_id,))
        if not cursor.rowcount:
            raise NotFoundError("Запис не знайдено")


def seed_database(
    categories: list[tuple[int, str]], records: list[RecordCreate]
) -> bool:
    """Заповнити порожню базу в одній транзакції."""
    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute(
            "SELECT EXISTS(SELECT 1 FROM categories) OR EXISTS(SELECT 1 FROM records)"
        ).fetchone()[0]:
            return False
        connection.executemany(
            "INSERT INTO categories (id, name) VALUES (?, ?)", categories
        )
        connection.executemany(
            INSERT_RECORD, [_record_values(record) for record in records]
        )
        return True
