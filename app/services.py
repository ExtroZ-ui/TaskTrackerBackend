from collections.abc import Callable
import logging

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError, ValidationError
from app.models import Project, ProjectMember, Task, TaskEvent, User
from app.schemas import ProjectWrite, TaskCreate, TaskReassignment, TaskTransition
from app.workflow import require_assignee, require_current, validate_transition

logger = logging.getLogger("uvicorn.error")


def get_project(db: Session, project_id: int, *, for_update: bool = False) -> Project:
    project = db.get(Project, project_id, with_for_update=for_update)
    if project is None:
        raise NotFoundError("Проект не найден.", entity="project", record_id=project_id)
    return project


def get_task(db: Session, task_id: int, *, for_update: bool = False) -> Task:
    task = db.get(Task, task_id, with_for_update=for_update, populate_existing=for_update)
    if task is None:
        raise NotFoundError("Задача не найдена.", entity="task", record_id=task_id)
    return task


def create_project(db: Session, data: ProjectWrite, manager: User) -> Project:
    project = Project(name=data.name, description=data.description)
    project.members.append(ProjectMember(user_id=manager.user_id, member_role="manager"))
    db.add(project)
    db.commit()
    return project


def update_project(db: Session, project_id: int, changes: dict) -> Project:
    project = get_project(db, project_id, for_update=True)
    for field, value in changes.items():
        setattr(project, field, value)
    db.commit()
    return project


def delete_project(db: Session, project_id: int) -> None:
    project = get_project(db, project_id, for_update=True)
    if db.scalar(select(Task.task_id).where(Task.project_id == project_id).limit(1)) is not None:
        raise ConflictError("У проекта есть задачи. Сначала удалите их.")
    try:
        db.execute(delete(ProjectMember).where(ProjectMember.project_id == project_id))
        db.delete(project)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.pgcode != "23503":
            raise
        raise ConflictError("У проекта есть связанные записи.") from error


def active_membership(db: Session, project_id: int, user_id: int) -> ProjectMember | None:
    query = (
        select(ProjectMember).join(User)
        .where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id, User.is_active)
        .with_for_update(read=True, of=(ProjectMember, User))
    )
    return db.scalar(query)


def create_task(db: Session, data: TaskCreate, author: User) -> Task:
    if author.role == "admin":
        db.execute(insert(ProjectMember).values(project_id=data.project_id, user_id=author.user_id, member_role="manager")
                   .on_conflict_do_nothing(index_elements=[ProjectMember.project_id, ProjectMember.user_id]))
    if data.assignee_id is not None and active_membership(db, data.project_id, data.assignee_id) is None:
        raise ValidationError("Исполнитель должен быть активным участником этого проекта.", field="assignee_id")
    task = Task(**data.model_dump(), author_id=author.user_id)
    db.add(task)
    db.commit()
    return task


def update_task(
    db: Session, task_id: int, changes: dict, *,
    check_current: Callable[[Task], None] | None = None, note: str | None = None,
) -> Task:
    events = []
    try:
        task = get_task(db, task_id, for_update=True)
        if check_current is not None:
            check_current(task)
        assignee = changes.get("assignee_id", task.assignee_id)
        status = changes.get("status_code", task.status_code)
        if status != task.status_code:
            validate_transition(task.status_code, status)
            events.append(("status", task.status_code, status))
        require_assignee(status, assignee)
        if assignee is not None and ("assignee_id" in changes or status != task.status_code):
            if active_membership(db, task.project_id, assignee) is None:
                raise ValidationError("Исполнитель должен быть активным участником этого проекта.", field="assignee_id")
        if assignee != task.assignee_id:
            events.append(("assignee", task.assignee_id, assignee))
        for field, value in changes.items():
            setattr(task, field, value)
        if events:
            db.flush()
            db.add_all([
                TaskEvent(task_id=task_id, kind=kind, old_value=str(old) if old is not None else None,
                          new_value=str(new) if new is not None else None, note=note or None)
                for kind, old, new in events
            ])
        db.commit()
    except Exception:
        db.rollback()
        raise
    for kind, old, new in events:
        logger.info("Task %s committed %s change: %s -> %s", task_id, kind, old, new)
    return task


def transition_task(db: Session, task_id: int, data: TaskTransition) -> Task:
    validate_transition(data.expected_status, data.status_code)
    return update_task(
        db, task_id, {"status_code": data.status_code}, note=data.note,
        check_current=lambda task: require_current(task.status_code, data.expected_status, "status_code"),
    )


def reassign_task(db: Session, task_id: int, data: TaskReassignment) -> Task:
    if data.expected_assignee_id == data.assignee_id:
        raise ValidationError("Укажите другого исполнителя.", field="assignee_id")
    return update_task(
        db, task_id, {"assignee_id": data.assignee_id}, note=data.note,
        check_current=lambda task: require_current(task.assignee_id, data.expected_assignee_id, "assignee_id"),
    )


def list_task_events(db: Session, task_id: int, before: int | None) -> list[TaskEvent]:
    get_task(db, task_id)
    query = select(TaskEvent).where(TaskEvent.task_id == task_id)
    if before is not None:
        query = query.where(TaskEvent.event_id < before)
    return list(db.scalars(query.order_by(TaskEvent.event_id.desc()).limit(20)))


def delete_task(db: Session, task_id: int) -> None:
    task = get_task(db, task_id, for_update=True)
    try:
        db.delete(task)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.pgcode != "23503":
            raise
        raise ConflictError("У задачи есть комментарии.") from error
