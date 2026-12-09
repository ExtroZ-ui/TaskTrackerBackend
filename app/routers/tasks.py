from typing import Annotated

from fastapi import APIRouter, Query, Response

from app import queries, schemas, services
from app.routers.shared import ApiId, BAD_REQUEST, DELETE_ERRORS, Db, NOT_FOUND

router = APIRouter(prefix="/tasks", tags=["Задачи"], responses=BAD_REQUEST)


@router.post("/", response_model=schemas.TaskResponse, status_code=201, summary="Создать задачу", responses=NOT_FOUND)
def create(data: schemas.TaskCreate, db: Db):
    return services.create_task(db, data)


@router.get(
    "/", response_model=schemas.PaginatedResponse[schemas.TaskResponse] | list[schemas.TaskResponse],
    summary="Получить задачи с фильтрами, поиском, сортировкой и пагинацией",
)
def list_all(db: Db, params: Annotated[schemas.TaskListParams, Query()]):
    return queries.list_tasks(db, params)


@router.get("/stats", response_model=schemas.TaskStats, summary="Количество задач и статистика сроков")
def stats(db: Db, project_id: Annotated[schemas.QueryId, Query()] = None):
    return queries.task_stats(db, project_id)


@router.get("/stats/by-project", response_model=list[schemas.ProjectTaskStats], summary="Статистика задач по проектам")
def stats_by_project(db: Db, limit: Annotated[int, Query(ge=1, le=100)] = 20):
    return queries.task_stats_by_project(db, limit)


@router.get("/reports/top-projects", response_model=list[schemas.ProjectRank], summary="Топ проектов по числу задач")
def top_projects(db: Db, limit: Annotated[int, Query(ge=1, le=100)] = 5):
    return queries.top_projects(db, limit)


@router.get("/{task_id}", response_model=schemas.TaskResponse, summary="Получить задачу", responses=NOT_FOUND)
def read(task_id: ApiId, db: Db):
    return services.get_task(db, task_id)


@router.put("/{task_id}", response_model=schemas.TaskResponse, summary="Заменить поля задачи", responses=NOT_FOUND)
def replace(task_id: ApiId, data: schemas.TaskWrite, db: Db):
    return services.update_task(db, task_id, data.model_dump())


@router.patch("/{task_id}", response_model=schemas.TaskResponse, summary="Изменить поля задачи", responses=NOT_FOUND)
def patch(task_id: ApiId, data: schemas.TaskPatch, db: Db):
    return services.update_task(db, task_id, data)


@router.delete("/{task_id}", status_code=204, summary="Удалить задачу без комментариев", responses=DELETE_ERRORS)
def remove(task_id: ApiId, db: Db):
    services.delete_task(db, task_id)
    return Response(status_code=204)
