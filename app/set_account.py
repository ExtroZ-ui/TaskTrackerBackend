import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.core.auth_schemas import Register
from app.core.security import hash_password
from app.database import SessionLocal
from app.models import User


def main():
    parser = argparse.ArgumentParser(description="Настроить учётную запись в локальной базе Task Tracker.")
    parser.add_argument("email")
    parser.add_argument("--role", choices=["user", "manager", "admin"], required=True)
    parser.add_argument("--name", help="Имя для новой учётной записи.")
    args = parser.parse_args()
    password = getpass("Новый пароль: ")
    if password != getpass("Повторите пароль: "):
        parser.error("Пароли должны совпадать.")
    try:
        data = Register(email=args.email, full_name=args.name or args.email, password=password)
        password_hash = hash_password(data.password)
    except ValidationError:
        parser.error("Проверьте адрес, имя и длину пароля.")
    except ValueError as error:
        parser.error(str(error))
    with SessionLocal.begin() as db:
        user = db.scalar(select(User).where(User.email == data.email).with_for_update())
        if user is not None:
            user.role = args.role
            user.password_hash = password_hash
            user.is_active = True
        else:
            db.execute(insert(User).values(email=data.email, full_name=data.full_name,
                                           role=args.role, password_hash=password_hash))
    print("Учётная запись готова.")


if __name__ == "__main__":
    main()
