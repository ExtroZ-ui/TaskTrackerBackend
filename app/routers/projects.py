from typing import Annotated

from fastapi import APIRouter, Query, Response

from app import queries, schemas, services
from app.routers.shared import ApiId, BAD_REQUEST, DELETE_ERRORS, Db, NOT_FOUND

router = APIRouter(prefix="/projects", tags=["Проекты"], responses=BAD_REQUEST)


@router.post("/", response_model=schemas.ProjectResponse, status_code=201, summary="Создать проект")
def create(data: schemas.ProjectCreate, db: Db):
    return services.create_project(db, data)


@router.get(
    "/", response_model=schemas.PaginatedResponse[schemas.ProjectResponse] | list[schemas.ProjectResponse],
    summary="Получить проекты с фильтрами, поиском, сортировкой и пагинацией",
)
def list_all(db: Db, params: Annotated[schemas.ProjectListParams, Query()]):
    return queries.list_projects(db, params)


@router.get("/{project_id}", response_model=schemas.ProjectResponse, summary="Получить проект", responses=NOT_FOUND)
def read(project_id: ApiId, db: Db):
    return services.get_project(db, project_id)


@router.put("/{project_id}", response_model=schemas.ProjectResponse, summary="Заменить поля проекта", responses=NOT_FOUND)
def replace(project_id: ApiId, data: schemas.ProjectWrite, db: Db):
    return services.update_project(db, project_id, data.model_dump())


@router.patch("/{project_id}", response_model=schemas.ProjectResponse, summary="Изменить поля проекта", responses=NOT_FOUND)
def patch(project_id: ApiId, data: schemas.ProjectPatch, db: Db):
    return services.update_project(db, project_id, data)


@router.delete("/{project_id}", status_code=204, summary="Удалить проект без задач", responses=DELETE_ERRORS)
def remove(project_id: ApiId, db: Db):
    services.delete_project(db, project_id)
    return Response(status_code=204)
