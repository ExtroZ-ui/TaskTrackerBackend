from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import cors_origins, jwt_secret
from app.core.security import dummy_hash
from app.database import Base, engine
from app.errors import NotFoundError, ServiceError, ServiceUnavailableError
from app.models import TaskStatus
from app.routers import auth, comments, projects, reports, tasks, users
from app.routers.shared import Db
from app.schemas import ErrorResponse

logger = logging.getLogger(__name__)

INITIAL_STATUSES = [
    {"status_code": "new", "name": "Новая", "sort_order": 10},
    {"status_code": "in_progress", "name": "В работе", "sort_order": 20},
    {"status_code": "review", "name": "На проверке", "sort_order": 30},
    {"status_code": "done", "name": "Завершена", "sort_order": 40},
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    jwt_secret()
    dummy_hash()
    try:
        with engine.begin() as connection:
            connection.execute(text("SELECT pg_advisory_xact_lock(62197003)"))
            Base.metadata.create_all(connection)
            migration = Path(__file__).resolve().parents[1] / "migrations" / "004_auth_and_indexes.sql"
            connection.exec_driver_sql(migration.read_text(encoding="utf-8"))
            seed = insert(TaskStatus).values(INITIAL_STATUSES).on_conflict_do_nothing(
                index_elements=[TaskStatus.status_code],
            )
            connection.execute(seed)
        yield
    finally:
        engine.dispose()


app = FastAPI(title="Task Tracker API", version="1.4.0", lifespan=lifespan, responses={
    "default": {"model": ErrorResponse, "description": "Ошибка API"},
})


app.add_middleware(
    CORSMiddleware, allow_origins=cors_origins(), allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def secure_response(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path not in {"/", "/health", "/docs", "/redoc", "/openapi.json"}:
        response.headers["Cache-Control"] = "no-store"
    return response


def error_response(status, detail, code, *, headers=None, **context):
    error = ErrorResponse(detail=detail, error_code=code, **context)
    return JSONResponse(status_code=status, content=error.model_dump(exclude_none=True), headers=headers)


@app.exception_handler(ServiceError)
async def service_error(_: Request, error: ServiceError):
    context = {"field": error.field}
    if isinstance(error, NotFoundError):
        context.update(entity=error.entity, id=error.record_id)
    return error_response(error.status_code, str(error), error.error_code, **context)


@app.exception_handler(RequestValidationError)
async def invalid_request(_: Request, error: RequestValidationError):
    issues = [
        {"loc": list(item["loc"]), "msg": item["msg"], "type": item["type"]}
        for item in error.errors()
    ]
    location = issues[0]["loc"]
    field = ".".join(map(str, location[1:])) or None
    return error_response(400, "Данные запроса не прошли проверку.", "VALIDATION_ERROR", field=field, errors=issues)


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, error: StarletteHTTPException):
    codes = {400: "VALIDATION_ERROR", 401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 409: "CONFLICT"}
    return error_response(
        error.status_code, str(error.detail), codes.get(error.status_code, "HTTP_ERROR"), headers=error.headers,
    )


@app.exception_handler(Exception)
async def unexpected_error(request: Request, error: Exception):
    logger.error("Unexpected error on %s %s", request.method, request.url.path, exc_info=error)
    return error_response(500, "Внутренняя ошибка сервера.", "INTERNAL_ERROR")


@app.get("/", summary="Проверить API")
def root():
    return {"message": "Task Tracker API is running"}


@app.get("/health", summary="Проверить подключение к PostgreSQL", responses={
    503: {"model": ErrorResponse, "description": "PostgreSQL недоступен"},
})
def health(db: Db):
    try:
        db.execute(text("SELECT 1"))
    except OperationalError as error:
        raise ServiceUnavailableError("PostgreSQL недоступен.") from error
    return {"status": "ok", "database": "postgresql"}


app.include_router(auth.router)
app.include_router(auth.admin_router)
app.include_router(projects.router)
app.include_router(tasks.router)
app.include_router(comments.router)
app.include_router(users.router)
app.include_router(reports.router)
