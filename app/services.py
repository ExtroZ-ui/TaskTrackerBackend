from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError, ValidationError
from app.models import Project, ProjectMember, Task, User
from app.schemas import ProjectCreate, TaskCreate


TRANSITIONS = {
    "new": {"in_progress"},
    "in_progress": {"review"},
    "review": {"done", "in_progress"},
    "done": set(),
}


def get_project(db: Session, project_id: int, *, for_update: bool = False) -> Project:
    project = db.get(Project, project_id, with_for_update=for_update)
    if project is None:
        raise NotFoundError("Проект не найден.", entity="project", record_id=project_id)
    return project


def get_task(db: Session, task_id: int, *, for_update: bool = False) -> Task:
    task = db.get(Task, task_id, with_for_update=for_update)
    if task is None:
        raise NotFoundError("Задача не найдена.", entity="task", record_id=task_id)
    return task


def create_project(db: Session, data: ProjectCreate) -> Project:
    manager = db.get(User, data.manager_id, with_for_update={"read": True})
    if manager is None or not manager.is_active:
        raise ValidationError("Укажите активного пользователя в качестве руководителя проекта.", field="manager_id")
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


def create_task(db: Session, data: TaskCreate) -> Task:
    get_project(db, data.project_id)
    author = active_membership(db, data.project_id, data.author_id)
    if author is None or author.member_role != "manager":
        raise ValidationError("Автором задачи должен быть активный руководитель этого проекта.", field="author_id")
    if data.assignee_id is not None and active_membership(db, data.project_id, data.assignee_id) is None:
        raise ValidationError("Исполнитель должен быть активным участником этого проекта.", field="assignee_id")
    task = Task(**data.model_dump())
    db.add(task)
    db.commit()
    return task


def update_task(db: Session, task_id: int, changes: dict) -> Task:
    task = get_task(db, task_id, for_update=True)
    assignee = changes.get("assignee_id", task.assignee_id)
    status = changes.get("status_code", task.status_code)
    if status != task.status_code and status not in TRANSITIONS[task.status_code]:
        raise ValidationError("Переход между выбранными статусами недопустим.", field="status_code")
    if status != "new" and assignee is None:
        raise ValidationError("Для задачи в этом статусе требуется исполнитель.", field="assignee_id")
    if assignee is not None and ("assignee_id" in changes or status != task.status_code):
        if active_membership(db, task.project_id, assignee) is None:
            raise ValidationError("Исполнитель должен быть активным участником этого проекта.", field="assignee_id")
    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    return task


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
