from app.errors import ConflictError, ValidationError

TRANSITIONS = {
    "new": {"in_progress"},
    "in_progress": {"review"},
    "review": {"done", "in_progress"},
    "done": set(),
}


class StaleTaskError(ConflictError):
    def __init__(self, field: str):
        super().__init__("Задача уже изменена. Обновите карточку и повторите действие.", field=field)


def validate_transition(current: str, target: str) -> None:
    if target not in TRANSITIONS.get(current, ()):
        raise ValidationError("Переход между выбранными статусами недопустим.", field="status_code")


def require_current(actual: int | str | None, expected: int | str | None, field: str) -> None:
    if actual != expected:
        raise StaleTaskError(field)


def require_assignee(status: str, assignee: int | None) -> None:
    if status != "new" and assignee is None:
        raise ValidationError("Для задачи в этом статусе требуется исполнитель.", field="assignee_id")
