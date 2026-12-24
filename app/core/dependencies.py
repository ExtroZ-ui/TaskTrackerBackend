from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy import false, or_, select, true

from app.core.security import read_access_token
from app.errors import NotFoundError
from app.models import Project, ProjectMember, Task, User
from app.routers.shared import Db
from app.schemas import MAX_ID

oauth2 = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)
ROLE_LEVEL = {"user": 0, "manager": 1, "admin": 2}


def unauthorized(detail: str = "Требуется вход в систему.") -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(db: Db, token: Annotated[str | None, Depends(oauth2)]) -> User:
    if token is None or len(token) > 2048:
        raise unauthorized()
    try:
        user_id = read_access_token(token)
    except (InvalidTokenError, ValueError, TypeError):
        raise unauthorized() from None
    if not 1 <= user_id <= MAX_ID:
        raise unauthorized()
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(role: str):
    def check(user: CurrentUser) -> User:
        if ROLE_LEVEL[user.role] < ROLE_LEVEL[role]:
            raise HTTPException(403, "Недостаточно прав для этого действия.")
        return user

    return check


Manager = Annotated[User, Depends(require_role("manager"))]
Admin = Annotated[User, Depends(require_role("admin"))]


def project_scope(project_id, user: User, *, manage: bool = False):
    if user.role == "admin":
        return true()
    if manage and user.role != "manager":
        return false()
    membership = select(ProjectMember.project_id).where(ProjectMember.user_id == user.user_id)
    if manage:
        membership = membership.where(ProjectMember.member_role == "manager")
    return project_id.in_(membership)


def task_scope(user: User, *, manage: bool = False):
    if manage:
        return project_scope(Task.project_id, user, manage=True)
    return or_(
        project_scope(Task.project_id, user, manage=True),
        project_scope(Task.project_id, user) & or_(Task.assignee_id == user.user_id, Task.author_id == user.user_id),
    )


def allowed_project(db: Db, project_id: int, user: User, *, manage: bool = False, lock: bool = False) -> Project:
    query = select(Project).where(Project.project_id == project_id, project_scope(Project.project_id, user, manage=manage))
    if lock:
        query = query.with_for_update(read=True, key_share=True)
    project = db.scalar(query)
    if project is None:
        raise NotFoundError("Проект не найден.", entity="project", record_id=project_id)
    return project


def allowed_task(db: Db, task_id: int, user: User, *, manage: bool = False, lock: bool = False) -> Task:
    query = select(Task).where(Task.task_id == task_id, task_scope(user, manage=manage))
    if lock:
        query = query.with_for_update()
    task = db.scalar(query)
    if task is None:
        raise NotFoundError("Задача не найдена.", entity="task", record_id=task_id)
    return task
