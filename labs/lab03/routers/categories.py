from typing import Annotated

from fastapi import APIRouter, Path, Response

from .. import repository
from ..config import MAX_SQLITE_INTEGER
from ..schemas import CategoryCreate, CategoryRead

router = APIRouter(prefix="/categories", tags=["Категорії"])
CategoryId = Annotated[
    int, Path(gt=0, le=MAX_SQLITE_INTEGER, description="ID категорії")
]


@router.get("", response_model=list[CategoryRead], summary="Список каналів")
def list_categories() -> list[dict]:
    return repository.list_categories()


@router.post(
    "",
    response_model=CategoryRead,
    status_code=201,
    summary="Додати канал",
    responses={409: {"description": "Назва вже існує"}},
)
def create_category(category: CategoryCreate) -> dict:
    return repository.create_category(category.name)


@router.delete(
    "/{category_id}",
    status_code=204,
    response_class=Response,
    summary="Видалити канал",
    responses={
        404: {"description": "Канал відсутній"},
        409: {"description": "Канал містить записи"},
    },
)
def delete_category(category_id: CategoryId) -> Response:
    repository.delete_category(category_id)
    return Response(status_code=204)
