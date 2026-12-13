from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from .config import MAX_SQLITE_INTEGER, MAX_VALUE, MIN_VALUE

Status = Literal["new", "in_progress", "done"]
Identifier = Annotated[int, Field(gt=0, le=MAX_SQLITE_INTEGER, strict=True)]


class InputModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class CategoryCreate(InputModel):
    name: str = Field(min_length=2, max_length=40)


class CategoryRead(CategoryCreate):
    id: Identifier


class RecordCreate(InputModel):
    code: str = Field(min_length=3, max_length=40)
    title: str = Field(min_length=3, max_length=120)
    category_id: Identifier
    value: float = Field(ge=MIN_VALUE, le=MAX_VALUE, allow_inf_nan=False, strict=True)
    status: Status


class RecordReplace(RecordCreate):
    """Усі змінювані поля запису для PUT."""


class RecordRead(RecordCreate):
    id: Identifier
    category_name: str
