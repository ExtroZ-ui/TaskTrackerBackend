from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import ValidationError as SchemaError
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.auth_schemas import AccessToken, Profile, Register, UserRoleChange, email_adapter
from app.core.dependencies import Admin, CurrentUser, unauthorized
from app.core.security import create_access_token, hash_password, verify_password
from app.errors import ConflictError, NotFoundError, ValidationError
from app.models import User
from app.routers.shared import ApiId, Db
from app.schemas import MAX_ID, PaginatedResponse

router = APIRouter(prefix="/auth", tags=["Аутентификация"])
admin_router = APIRouter(prefix="/admin/users", tags=["Администрирование"])


@router.post("/register", response_model=Profile, status_code=201)
def register(data: Register, db: Db):
    try:
        password_hash = hash_password(data.password)
    except ValueError as error:
        raise ValidationError(str(error), field="password") from error
    query = (insert(User).values(email=data.email, full_name=data.full_name, password_hash=password_hash)
             .on_conflict_do_nothing(index_elements=[User.email]).returning(User))
    user = db.scalars(query).one_or_none()
    if user is None:
        raise ConflictError("Регистрация с этим адресом недоступна.")
    db.commit()
    return user


@router.post("/login", response_model=AccessToken)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Db, response: Response):
    try:
        email = email_adapter.validate_python(form.username)
    except SchemaError:
        email = None
    user = db.scalar(select(User).where(User.email == email)) if email else None
    verified = verify_password(form.password, user.password_hash if user else None)
    if not verified or user is None or not user.is_active:
        raise unauthorized("Неверный email или пароль.")
    response.headers["Cache-Control"] = "no-store"
    return AccessToken(access_token=create_access_token(user.user_id))


@router.get("/me", response_model=Profile)
def me(user: CurrentUser):
    return user


@admin_router.get("", response_model=PaginatedResponse[Profile])
def list_users(
    db: Db, _: Admin,
    page: Annotated[int, Query(ge=1, le=MAX_ID // 100 + 1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 20,
):
    total = db.scalar(select(func.count()).select_from(User))
    users = db.scalars(select(User).order_by(User.user_id).offset((page - 1) * per_page).limit(per_page)).all()
    return {"items": users, "total": total, "page": page, "per_page": per_page, "total_pages": (total + per_page - 1) // per_page}


@admin_router.patch("/{user_id}/role", response_model=Profile)
def set_role(user_id: ApiId, data: UserRoleChange, db: Db, _: Admin):
    user = db.scalar(update(User).where(User.user_id == user_id, User.role != "admin").values(role=data.role).returning(User))
    if user is None:
        if db.get(User, user_id) is None:
            raise NotFoundError("Пользователь не найден.", entity="user", record_id=user_id)
        raise ConflictError("Роль администратора меняется из командной строки.")
    db.commit()
    return user
