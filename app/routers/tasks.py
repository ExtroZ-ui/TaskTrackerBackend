from typing import Annotated

from fastapi import APIRouter, Query, Response

from app import queries, schemas, services
from app.core.dependencies import CurrentUser, Manager, allowed_project, allowed_task
from app.routers.shared import ApiId, BAD_REQUEST, DELETE_ERRORS, Db, NOT_FOUND

WORKFLOW_ERRORS = {**NOT_FOUND, 409: {"model": schemas.ErrorResponse, "description": "Задача уже изменена"}}

router = APIRouter(prefix="/tasks", tags=["Задачи"], responses=BAD_REQUEST)


@router.post("/", response_model=schemas.TaskResponse, status_code=201, summary="Создать задачу", responses=NOT_FOUND)
def create(data: schemas.TaskCreate, db: Db, user: Manager):
    allowed_project(db, data.project_id, user, manage=True, lock=True)
    return services.create_task(db, data, user)


@router.get(
    "/", response_model=schemas.PaginatedResponse[schemas.TaskResponse] | list[schemas.TaskResponse],
    summary="Получить задачи с фильтрами, поиском, сортировкой и пагинацией",
)
def list_all(db: Db, user: CurrentUser, params: Annotated[schemas.TaskListParams, Query()]):
    return queries.list_tasks(db, params, user)


@router.get("/stats", response_model=schemas.TaskStats, summary="Количество задач и статистика сроков")
def stats(db: Db, user: Manager, project_id: Annotated[schemas.QueryId, Query()] = None):
    return queries.task_stats(db, project_id, user)


@router.get("/stats/by-project", response_model=list[schemas.ProjectTaskStats], summary="Статистика задач по проектам")
def stats_by_project(db: Db, user: Manager, limit: Annotated[int, Query(ge=1, le=100)] = 20):
    return queries.task_stats_by_project(db, limit, user)


@router.get("/reports/top-projects", response_model=list[schemas.ProjectRank], summary="Топ проектов по числу задач")
def top_projects(db: Db, user: Manager, limit: Annotated[int, Query(ge=1, le=100)] = 5):
    return queries.top_projects(db, limit, user)


@router.get("/{task_id}", response_model=schemas.TaskResponse, summary="Получить задачу", responses=NOT_FOUND)
def read(task_id: ApiId, db: Db, user: CurrentUser):
    return allowed_task(db, task_id, user)


@router.post("/{task_id}/transition", response_model=schemas.TaskResponse, summary="Изменить статус с проверкой перехода", responses=WORKFLOW_ERRORS)
def transition(task_id: ApiId, data: schemas.TaskTransition, db: Db, user: CurrentUser):
    allowed_task(db, task_id, user, lock=True)
    return services.transition_task(db, task_id, data)


@router.post("/{task_id}/reassign", response_model=schemas.TaskResponse, summary="Назначить или заменить исполнителя", responses=WORKFLOW_ERRORS)
def reassign(task_id: ApiId, data: schemas.TaskReassignment, db: Db, user: Manager):
    allowed_task(db, task_id, user, manage=True, lock=True)
    return services.reassign_task(db, task_id, data)


@router.get("/{task_id}/history", response_model=list[schemas.TaskEventResponse], summary="История изменений задачи", responses=NOT_FOUND)
def history(task_id: ApiId, db: Db, user: CurrentUser, before: Annotated[schemas.QueryId | None, Query()] = None):
    allowed_task(db, task_id, user)
    return services.list_task_events(db, task_id, before)


@router.put("/{task_id}", response_model=schemas.TaskResponse, summary="Заменить поля задачи", responses=NOT_FOUND)
def replace(task_id: ApiId, data: schemas.TaskWrite, db: Db, user: Manager):
    allowed_task(db, task_id, user, manage=True, lock=True)
    return services.update_task(db, task_id, data.model_dump())


@router.patch("/{task_id}", response_model=schemas.TaskResponse, summary="Изменить поля задачи", responses=NOT_FOUND)
def patch(task_id: ApiId, data: schemas.TaskPatch, db: Db, user: Manager):
    allowed_task(db, task_id, user, manage=True, lock=True)
    return services.update_task(db, task_id, data)


@router.delete("/{task_id}", status_code=204, summary="Удалить задачу без комментариев", responses=DELETE_ERRORS)
def remove(task_id: ApiId, db: Db, user: Manager):
    allowed_task(db, task_id, user, manage=True, lock=True)
    services.delete_task(db, task_id)
    return Response(status_code=204)
