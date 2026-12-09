from typing import Annotated

from fastapi import Depends, Path, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import MAX_ID, ErrorResponse

Db = Annotated[Session, Depends(get_db)]
ApiId = Annotated[int, Path(gt=0, le=MAX_ID)]
BAD_REQUEST = {400: {"model": ErrorResponse, "description": "Неверные данные запроса"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "Запись не найдена"}}
DELETE_ERRORS = {**NOT_FOUND, 409: {"model": ErrorResponse, "description": "Есть связанные записи"}}
