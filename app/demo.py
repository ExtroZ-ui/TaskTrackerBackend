from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.database import SessionLocal
from app.models import User

DEMO_EMAIL = "practice-manager@example.test"


def main() -> None:
    with SessionLocal.begin() as db:
        db.execute(insert(User).values(
            full_name="Тестовый руководитель",
            email=DEMO_EMAIL,
            password_hash="!",
        ).on_conflict_do_nothing(index_elements=[User.email]))
        user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if not user.is_active:
            raise SystemExit("Тестовый руководитель заблокирован. Используйте ID другого активного пользователя.")
        print(user.user_id)


if __name__ == "__main__":
    main()
