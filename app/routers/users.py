from typing import Annotated, Literal

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.models import ProjectMember, User
from app.routers.shared import BAD_REQUEST, Db
from app.schemas import QueryId, UserOption

router = APIRouter(prefix="/users", tags=["Справочник пользователей"], responses=BAD_REQUEST)


@router.get("/options", response_model=list[UserOption], summary="Активные пользователи для выбора")
def options(
    db: Db,
    project_id: Annotated[QueryId | None, Query()] = None,
    role: Annotated[Literal["manager", "member"] | None, Query()] = None,
    after: Annotated[QueryId | None, Query()] = None,
):
    query = select(User.user_id, User.full_name).where(User.is_active)
    if project_id is not None or role is not None:
        query = query.join(ProjectMember)
        if project_id is not None:
            query = query.where(ProjectMember.project_id == project_id)
        if role is not None:
            query = query.where(ProjectMember.member_role == role)
        query = query.distinct()
    if after is not None:
        query = query.where(User.user_id > after)
    return db.execute(query.order_by(User.user_id).limit(100)).mappings().all()
