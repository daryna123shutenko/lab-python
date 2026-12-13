from typing import Annotated

from fastapi import APIRouter, Body, Path, Query, Response

from .. import repository
from ..config import MAX_SQLITE_INTEGER, MAX_VALUE, MIN_VALUE
from ..schemas import RecordCreate, RecordRead, RecordReplace, Status

router = APIRouter(prefix="/records", tags=["Вимірювання"])
RecordId = Annotated[
    int, Path(gt=0, le=MAX_SQLITE_INTEGER, description="ID вимірювання")
]
WRITE_ERRORS = {
    404: {"description": "Запис або категорію не знайдено"},
    409: {"description": "Код вимірювання вже існує"},
}
RECORD_MISSING = {404: {"description": "Вимірювання не знайдено"}}


@router.get("", response_model=list[RecordRead], summary="Знайти вимірювання")
def list_records(
    category_id: Annotated[
        int | None, Query(gt=0, le=MAX_SQLITE_INTEGER, description="ID каналу")
    ] = None,
    status: Annotated[Status | None, Query(description="Стан перевірки")] = None,
    min_value: Annotated[
        float | None,
        Query(
            ge=MIN_VALUE,
            le=MAX_VALUE,
            allow_inf_nan=False,
            description="Мінімальний відсоток",
        ),
    ] = None,
    q: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=120,
            description="Буквальна частина назви з урахуванням регістру",
        ),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100, description="Розмір сторінки")] = 20,
    offset: Annotated[
        int,
        Query(ge=0, le=MAX_SQLITE_INTEGER, description="Кількість пропущених записів"),
    ] = 0,
) -> list[dict]:
    return repository.list_records(category_id, status, min_value, q, limit, offset)


@router.post(
    "",
    response_model=RecordRead,
    status_code=201,
    summary="Додати вимірювання",
    responses=WRITE_ERRORS,
)
def create_record(record: RecordCreate) -> dict:
    return repository.create_record(record)


@router.post(
    "/bulk",
    response_model=list[RecordRead],
    status_code=201,
    summary="Додати пакет вимірювань",
    responses=WRITE_ERRORS,
)
def create_bulk(
    records: Annotated[list[RecordCreate], Body(min_length=1, max_length=100)],
) -> list[dict]:
    return repository.create_records(records)


@router.get(
    "/{record_id}",
    response_model=RecordRead,
    summary="Прочитати вимірювання",
    responses=RECORD_MISSING,
)
def get_record(record_id: RecordId) -> dict:
    return repository.get_record(record_id)


@router.put(
    "/{record_id}",
    response_model=RecordRead,
    summary="Замінити вимірювання",
    responses=WRITE_ERRORS,
)
def replace_record(record_id: RecordId, record: RecordReplace) -> dict:
    return repository.replace_record(record_id, record)


@router.delete(
    "/{record_id}",
    status_code=204,
    response_class=Response,
    summary="Видалити вимірювання",
    responses=RECORD_MISSING,
)
def delete_record(record_id: RecordId) -> Response:
    repository.delete_record(record_id)
    return Response(status_code=204)
