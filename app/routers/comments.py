from typing import Annotated

from fastapi import APIRouter, Query

from app import queries, schemas
from app.routers.shared import BAD_REQUEST, Db

router = APIRouter(prefix="/comments", tags=["Комментарии"], responses=BAD_REQUEST)


@router.get(
    "/", response_model=schemas.PaginatedResponse[schemas.CommentResponse] | list[schemas.CommentResponse],
    summary="Получить комментарии с фильтрами, поиском и пагинацией",
)
def list_all(db: Db, params: Annotated[schemas.CommentListParams, Query()]):
    return queries.list_comments(db, params)
