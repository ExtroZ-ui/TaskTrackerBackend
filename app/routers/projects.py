from typing import Annotated

from fastapi import APIRouter, Query, Response
from sqlalchemy.dialects.postgresql import insert

from app import queries, schemas, services
from app.core.dependencies import CurrentUser, Manager, allowed_project
from app.errors import NotFoundError
from app.models import ProjectMember, User
from app.routers.shared import ApiId, BAD_REQUEST, DELETE_ERRORS, Db, NOT_FOUND

router = APIRouter(prefix="/projects", tags=["Проекты"], responses=BAD_REQUEST)


@router.post("/", response_model=schemas.ProjectResponse, status_code=201, summary="Создать проект")
def create(data: schemas.ProjectWrite, db: Db, user: Manager):
    return services.create_project(db, data, user)


@router.get(
    "/", response_model=schemas.PaginatedResponse[schemas.ProjectResponse] | list[schemas.ProjectResponse],
    summary="Получить проекты с фильтрами, поиском, сортировкой и пагинацией",
)
def list_all(db: Db, user: CurrentUser, params: Annotated[schemas.ProjectListParams, Query()]):
    return queries.list_projects(db, params, user)


@router.get("/{project_id}", response_model=schemas.ProjectResponse, summary="Получить проект", responses=NOT_FOUND)
def read(project_id: ApiId, db: Db, user: CurrentUser):
    return allowed_project(db, project_id, user)


@router.put("/{project_id}", response_model=schemas.ProjectResponse, summary="Заменить поля проекта", responses=NOT_FOUND)
def replace(project_id: ApiId, data: schemas.ProjectWrite, db: Db, user: Manager):
    allowed_project(db, project_id, user, manage=True)
    return services.update_project(db, project_id, data.model_dump())


@router.patch("/{project_id}", response_model=schemas.ProjectResponse, summary="Изменить поля проекта", responses=NOT_FOUND)
def patch(project_id: ApiId, data: schemas.ProjectPatch, db: Db, user: Manager):
    allowed_project(db, project_id, user, manage=True)
    return services.update_project(db, project_id, data)


@router.delete("/{project_id}", status_code=204, summary="Удалить проект без задач", responses=DELETE_ERRORS)
def remove(project_id: ApiId, db: Db, user: Manager):
    allowed_project(db, project_id, user, manage=True)
    services.delete_project(db, project_id)
    return Response(status_code=204)


@router.put("/{project_id}/members/{user_id}", status_code=204, summary="Добавить участника проекта")
def add_member(project_id: ApiId, user_id: ApiId, db: Db, user: Manager):
    allowed_project(db, project_id, user, manage=True, lock=True)
    member = db.get(User, user_id, with_for_update={"read": True})
    if member is None or not member.is_active:
        raise NotFoundError("Активный пользователь не найден.", entity="user", record_id=user_id)
    db.execute(insert(ProjectMember).values(project_id=project_id, user_id=user_id, member_role="member")
               .on_conflict_do_nothing(index_elements=[ProjectMember.project_id, ProjectMember.user_id]))
    db.commit()
    return Response(status_code=204)
