from sqlalchemy import Date, and_, func, or_, select, true
from sqlalchemy.orm import Session

from app.core.dependencies import project_scope, task_scope
from app.models import Project, ProjectMember, Task, TaskComment, TaskStatus, User
from app.schemas import CommentListParams, ListParams, ProjectListParams, TaskListParams

PROJECT_SORT = {
    "project_id": Project.project_id,
    "name": Project.name,
    "created_at": Project.created_at,
}
TASK_SORT = {
    "task_id": Task.task_id,
    "title": Task.title,
    "due_on": Task.due_on,
    "created_at": Task.created_at,
    "status_code": Task.status_code,
    "assignee_id": Task.assignee_id,
}
COMMENT_SORT = {
    "comment_id": TaskComment.comment_id,
    "task_id": TaskComment.task_id,
    "author_id": TaskComment.author_id,
    "created_at": TaskComment.created_at,
}


def utc_date(timestamp):
    return func.timezone("UTC", timestamp).cast(Date)


def contains_text(term, *columns):
    return or_(*(column.collate("und-x-icu").icontains(term, autoescape=True) for column in columns))


def order_columns(column, key, direction):
    ordering = (column.desc() if direction == "desc" else column.asc()).nulls_last()
    if column.key == key.key:
        return (ordering,)
    return (ordering, key.asc())


def paginate(db: Session, query, model, key, sort_column, params: ListParams):
    if params.id_min is not None:
        query = query.where(key >= params.id_min)
    if params.id_max is not None:
        query = query.where(key <= params.id_max)
    if params.uses_offset:
        legacy = query.order_by(*order_columns(sort_column, key, params.sort_order))
        return list(db.scalars(legacy.offset(params.skip or 0).limit(params.limit or 10)))

    page, per_page = params.page or 1, params.per_page or 10
    columns = (key,) if sort_column.key == key.key else (key, sort_column)
    filtered = query.with_only_columns(*columns).cte("filtered")
    totals = select(func.count().label("total")).select_from(filtered).subquery()
    ordering = order_columns(filtered.c[sort_column.key], filtered.c[key.key], params.sort_order)
    page_keys = select(filtered).order_by(*ordering).offset((page - 1) * per_page).limit(per_page).subquery()
    statement = (
        select(model, totals.c.total)
        .select_from(totals.outerjoin(page_keys, true()).outerjoin(model, key == page_keys.c[key.key]))
        .order_by(*order_columns(page_keys.c[sort_column.key], page_keys.c[key.key], params.sort_order))
    )
    rows = db.execute(statement).all()
    total = rows[0].total
    return {
        "items": [record for record, _ in rows if record is not None],
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
    }


def list_projects(db: Session, params: ProjectListParams, user: User):
    query = select(Project).where(project_scope(Project.project_id, user))
    if params.name is not None:
        query = query.where(Project.name == params.name)
    if params.created_from is not None:
        query = query.where(utc_date(Project.created_at) >= params.created_from)
    if params.created_to is not None:
        query = query.where(utc_date(Project.created_at) <= params.created_to)
    member_filters = [
        column == value for column, value in (
            (ProjectMember.user_id, params.member_id),
            (ProjectMember.member_role, params.member_role),
        ) if value is not None
    ]
    if member_filters:
        query = query.where(Project.members.any(and_(*member_filters)))
    if params.search is not None:
        query = query.where(contains_text(params.search, Project.name, Project.description))
    return paginate(db, query, Project, Project.project_id, PROJECT_SORT[params.sort_by], params)


def list_tasks(db: Session, params: TaskListParams, user: User):
    query = select(Task).where(task_scope(user))
    for column, value in (
        (Task.status_code, params.status_code),
        (Task.project_id, params.project_id),
        (Task.assignee_id, params.assignee_id),
    ):
        if value is not None:
            query = query.where(column == value)
    if params.due_from is not None:
        query = query.where(Task.due_on >= params.due_from)
    if params.due_to is not None:
        query = query.where(Task.due_on <= params.due_to)
    if params.search is not None:
        query = query.where(contains_text(params.search, Task.title, Task.description))
    return paginate(db, query, Task, Task.task_id, TASK_SORT[params.sort_by], params)


def list_comments(db: Session, params: CommentListParams, user: User):
    query = select(TaskComment).where(TaskComment.task.has(task_scope(user)))
    if params.task_id is not None:
        query = query.where(TaskComment.task_id == params.task_id)
    if params.author_id is not None:
        query = query.where(TaskComment.author_id == params.author_id)
    if params.project_id is not None:
        query = query.where(TaskComment.task.has(Task.project_id == params.project_id))
    if params.created_from is not None:
        query = query.where(utc_date(TaskComment.created_at) >= params.created_from)
    if params.created_to is not None:
        query = query.where(utc_date(TaskComment.created_at) <= params.created_to)
    if params.search is not None:
        query = query.where(or_(
            contains_text(params.search, TaskComment.body),
            TaskComment.author.has(contains_text(params.search, User.full_name)),
        ))
    return paginate(db, query, TaskComment, TaskComment.comment_id, COMMENT_SORT[params.sort_by], params)


def task_stats(db: Session, project_id: int | None, user: User):
    data = select(Task.task_id, Task.status_code, (Task.due_on - utc_date(Task.created_at)).label("days"))
    if project_id is not None:
        data = data.where(Task.project_id == project_id)
    data = data.where(project_scope(Task.project_id, user, manage=True))
    metrics = data.cte("task_metrics")
    summary = select(
        func.count().label("total"),
        func.coalesce(func.sum(metrics.c.days), 0).label("sum_lead_time_days"),
        func.avg(metrics.c.days).label("avg_lead_time_days"),
    ).select_from(metrics).subquery()
    groups = (
        select(TaskStatus.status_code, TaskStatus.name, TaskStatus.sort_order, func.count(metrics.c.task_id).label("total"))
        .outerjoin(metrics, metrics.c.status_code == TaskStatus.status_code)
        .group_by(TaskStatus.status_code, TaskStatus.name, TaskStatus.sort_order)
        .subquery()
    )
    results = db.execute(
        select(summary, groups.c.status_code, groups.c.name, groups.c.total.label("status_total"))
        .select_from(summary.outerjoin(groups, true()))
        .order_by(groups.c.sort_order),
    ).all()
    count, days_sum, days_avg, *_ = results[0]
    return {
        "total": count,
        "sum_lead_time_days": days_sum,
        "avg_lead_time_days": days_avg,
        "by_status": [
            {"status_code": row.status_code, "name": row.name, "total": row.status_total}
            for row in results if row.status_code is not None
        ],
    }


def top_projects(db: Session, limit: int, user: User):
    task_count = func.count(Task.task_id).label("task_count")
    overdue = func.count(Task.task_id).filter(
        Task.status_code != "done", Task.due_on < utc_date(func.now()),
    ).label("overdue_tasks")
    query = (
        select(Project.project_id, Project.name, task_count, overdue)
        .join(Task, Task.project_id == Project.project_id)
        .where(project_scope(Project.project_id, user, manage=True))
        .group_by(Project.project_id, Project.name)
        .order_by(task_count.desc(), Project.project_id)
        .limit(limit)
    )
    return db.execute(query).mappings().all()


def task_stats_by_project(db: Session, limit: int, user: User):
    days = Task.due_on - utc_date(Task.created_at)
    query = (
        select(
            Project.project_id, Project.name, func.count(Task.task_id).label("total"),
            func.coalesce(func.sum(days), 0).label("sum_lead_time_days"),
            func.avg(days).label("avg_lead_time_days"),
        )
        .outerjoin(Task, Task.project_id == Project.project_id)
        .where(project_scope(Project.project_id, user, manage=True))
        .group_by(Project.project_id, Project.name)
        .order_by(Project.project_id)
        .limit(limit)
    )
    return db.execute(query).mappings().all()
