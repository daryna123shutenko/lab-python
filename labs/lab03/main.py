import logging
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER

from .config import THRESHOLD, UNIT
from .database import initialize_database
from .repository import ConflictError, NotFoundError
from .routers import categories, records

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Підготувати схему SQLite під час запуску."""
    initialize_database()
    yield


app = FastAPI(
    title="Облік завантаження каналів зв’язку",
    description=(
        f"Лабораторна №3, варіант {VARIANT_NUMBER}. "
        f"Завантаження вимірюється у відсотках ({UNIT}), поріг — {THRESHOLD:g}%."
    ),
    lifespan=lifespan,
)
app.include_router(categories.router)
app.include_router(records.router)


@app.exception_handler(NotFoundError)
async def not_found(_request: Request, error: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(ConflictError)
async def conflict(_request: Request, error: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(RequestValidationError)
async def invalid_request(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    # Залишаємо опис помилки навіть для вводу NaN або Infinity.
    errors = [
        {key: issue[key] for key in ("loc", "msg", "type")} for issue in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(sqlite3.Error)
async def database_error(_request: Request, error: sqlite3.Error) -> JSONResponse:
    logger.error("Помилка SQLite під час обробки запиту", exc_info=error)
    return JSONResponse(
        status_code=500, content={"detail": "Помилка роботи з базою даних"}
    )


@app.get("/ping", summary="Перевірити доступність API")
def ping() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/student", summary="Дані студентки")
def student() -> dict[str, str | int]:
    return {
        "student_name": STUDENT_NAME,
        "group_name": GROUP_NAME,
        "variant_number": VARIANT_NUMBER,
    }
