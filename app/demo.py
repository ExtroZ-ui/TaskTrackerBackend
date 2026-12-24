import argparse
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Project, ProjectMember, Task, TaskComment, TaskEvent, User

DEMO_EMAIL = "practice-manager@example.test"
TEAM = (
    ("task-tracker-demo-analyst@example.test", "Мария Соколова"),
    ("task-tracker-demo-developer@example.test", "Алексей Орлов"),
    ("task-tracker-demo-tester@example.test", "Елена Волкова"),
    ("task-tracker-demo-designer@example.test", "Дмитрий Лебедев"),
)
PROJECTS = (
    ("Портал поддержки", "Заявки и база знаний", 10),
    ("Личный кабинет", "Профиль и настройки пользователей", 9),
    ("Каталог услуг", "Поиск и карточки услуг", 8),
    ("Отчёты команды", "Метрики и экспорт", 7),
    ("Планирование спринта", "Очередь и оценки задач", 6),
)

# Название, текущий статус, возраст задачи, срок относительно запуска, возраст завершения.
SCENARIOS = (
    ("Уточнить требования", "new", 0, 7, None),
    ("Обновить документацию", "in_progress", 2, 4, None),
    ("Проверить первый сценарий", "review", 5, 1, None),
    ("Подготовить черновик", "done", 6, 3, 1),
    ("Разобрать замечания", "new", 13, -2, None),
    ("Согласовать структуру", "done", 34, -18, 12),
    ("Настроить фильтры", "in_progress", 9, -1, None),
    ("Проверить интеграцию", "done", 79, -40, 35),
    ("Собрать обратную связь", "review", 18, 0, None),
    ("Подготовить прототип", "done", 160, -115, 110),
)
STATUS_PATH = ("new", "in_progress", "review", "done")


def insert_user(db: Session, email: str, name: str, role: str = "user") -> int | None:
    return db.scalar(
        insert(User).values(email=email, full_name=name, password_hash="!", role=role)
        .on_conflict_do_nothing(index_elements=[User.email]).returning(User.user_id)
    )


def seed_demo(db: Session, manager: User, now: datetime) -> None:
    # Уникальная учётная запись первого участника отмечает загрузку всего набора.
    # Она создаётся в той же транзакции, что и проекты, задачи и события.
    first_email, first_name = TEAM[0]
    first_id = insert_user(db, first_email, first_name)
    if first_id is None:
        return
    member_ids = [first_id]
    for email, name in TEAM[1:]:
        user_id = insert_user(db, email, name)
        if user_id is None:
            user_id = db.scalar(select(User.user_id).where(User.email == email))
        member_ids.append(user_id)

    for index, (name, description, count) in enumerate(PROJECTS):
        project_created = now - timedelta(days=max(case[2] for case in SCENARIOS[:count]) + 3 + index)
        project = Project(name=f"Демо · {name}", description=description, created_at=project_created)
        project.members = [ProjectMember(user_id=manager.user_id, member_role="manager", joined_at=project_created)]
        project.members.extend(ProjectMember(user_id=user_id, member_role="member", joined_at=project_created)
                               for user_id in member_ids)
        db.add(project)
        db.flush()
        for offset, (title, status, age, due_offset, finished_age) in enumerate(SCENARIOS[:count]):
            created = now - timedelta(days=age, hours=2 + index)
            assignee = member_ids[(index + offset) % len(member_ids)] if status != "new" else None
            task = Task(
                project_id=project.project_id, author_id=manager.user_id, assignee_id=assignee,
                status_code=status, title=title, description=f"{description}. {title} и зафиксировать результат.",
                due_on=now.date() + timedelta(days=due_offset + index), created_at=created,
            )
            db.add(task)
            db.flush()
            if assignee is not None:
                db.add(TaskEvent(task_id=task.task_id, kind="assignee", new_value=str(assignee),
                                 note="Исполнитель назначен при планировании.", created_at=created + timedelta(minutes=20)))
                stages = STATUS_PATH[:STATUS_PATH.index(status) + 1]
                last_event = now - timedelta(days=finished_age or 0, minutes=30 + index * 6)
                progress = (last_event - created) / (len(stages) - 1)
                for step, (previous, current) in enumerate(zip(stages, stages[1:]), start=1):
                    db.add(TaskEvent(task_id=task.task_id, kind="status", old_value=previous,
                                     new_value=current, created_at=created + step * progress))
            if offset % 4:
                db.add(TaskComment(task_id=task.task_id, author_id=assignee or manager.user_id,
                                   body=f"По задаче «{title}» собраны материалы для следующего шага.",
                                   created_at=created + timedelta(hours=1)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Добавить демонстрационные данные Task Tracker.")
    parser.add_argument("--manager-only", action="store_true", help="Добавить только руководителя для проверок API.")
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        insert_user(db, DEMO_EMAIL, "Тестовый руководитель", "manager")
        manager = db.scalars(select(User).where(User.email == DEMO_EMAIL)).one()
        if not manager.is_active:
            raise SystemExit("Тестовый руководитель заблокирован. Используйте ID другого активного пользователя.")
        if not args.manager_only:
            seed_demo(db, manager, datetime.now(UTC))
    print(manager.user_id)


if __name__ == "__main__":
    main()
