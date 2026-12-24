from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
import csv
from io import BytesIO, StringIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy import Date, and_, func, literal, select, union_all
from sqlalchemy.orm import Session

from app.core.dependencies import project_scope
from app.errors import ValidationError
from app.models import Project, Task, TaskEvent, TaskStatus, User
from app.queries import utc_date
from app.report_models import DashboardKpi, DashboardProject, DashboardTrend, Period, ReportDates, StatusReport, StatusRow, TrendPoint


@dataclass(frozen=True)
class DateWindow:
    start: date
    end: date

    def includes(self, column):
        start = datetime.combine(self.start, time.min, tzinfo=UTC)
        if self.end == date.max:
            return (column >= start, column <= datetime.max.replace(tzinfo=UTC))
        end = datetime.combine(self.end + timedelta(days=1), time.min, tzinfo=UTC)
        return (column >= start, column < end)


def shift_month(day: date, months: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, 1)


def dashboard_window(period: Period, today: date | None = None) -> DateWindow:
    today = today or datetime.now(UTC).date()
    if period == "year":
        return DateWindow(shift_month(today, -11), today)
    return DateWindow(today - timedelta(days=6 if period == "week" else 29), today)


def report_window(params: ReportDates) -> DateWindow:
    today = datetime.now(UTC).date()
    end = params.date_to or today
    start = params.date_from or (end - timedelta(days=min(29, end.toordinal() - 1)))
    if start > end:
        raise ValidationError("Конец периода наступает раньше начала.", field="date_to")
    return DateWindow(start, end)


def completed_tasks(window: DateWindow, user: User):
    return (
        select(TaskEvent.task_id, func.min(TaskEvent.created_at).label("finished_at"))
        .join(Task, Task.task_id == TaskEvent.task_id)
        .where(project_scope(Task.project_id, user, manage=True))
        .where(TaskEvent.kind == "status", TaskEvent.new_value == "done", *window.includes(TaskEvent.created_at))
        .group_by(TaskEvent.task_id)
        .subquery()
    )


class DashboardService:
    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user

    def get_kpi_summary(self, period: Period) -> DashboardKpi:
        window = dashboard_window(period)
        completed = completed_tasks(window, self.user)
        created = select(func.count()).select_from(Task).where(*window.includes(Task.created_at), project_scope(Task.project_id, self.user, manage=True)).scalar_subquery()
        projects = select(func.count()).select_from(Project).where(*window.includes(Project.created_at), project_scope(Project.project_id, self.user, manage=True)).scalar_subquery()
        duration_days = func.extract("epoch", completed.c.finished_at - Task.created_at) / 86400
        query = select(
            created.label("created_tasks"), func.count(completed.c.task_id).label("completed_tasks"),
            func.round(func.avg(duration_days), 1).label("avg_completion_days"), projects.label("new_projects"),
        ).select_from(completed.join(Task, Task.task_id == completed.c.task_id))
        return DashboardKpi(date_from=window.start, date_to=window.end, **self.db.execute(query).mappings().one())

    def get_activity_chart_data(self, period: Period) -> DashboardTrend:
        window = dashboard_window(period)
        granularity = "month" if period == "year" else "day"
        completed = completed_tasks(window, self.user)
        created_bucket = func.date_trunc(granularity, func.timezone("UTC", Task.created_at)).cast(Date)
        done_bucket = func.date_trunc(granularity, func.timezone("UTC", completed.c.finished_at)).cast(Date)
        grouped = union_all(
            select(created_bucket.label("bucket"), func.count().label("created"), literal(0).label("done"))
            .select_from(Task).where(*window.includes(Task.created_at), project_scope(Task.project_id, self.user, manage=True)).group_by(created_bucket),
            select(done_bucket, literal(0), func.count()).select_from(completed).group_by(done_bucket),
        ).subquery()
        query = select(grouped.c.bucket, func.sum(grouped.c.created), func.sum(grouped.c.done)).group_by(grouped.c.bucket)
        daily = {day: (created, done) for day, created, done in self.db.execute(query)}
        size = 12 if granularity == "month" else (window.end - window.start).days + 1
        buckets = [shift_month(window.start, offset) if granularity == "month"
                   else window.start + timedelta(days=offset) for offset in range(size)]
        return DashboardTrend(granularity=granularity, points=[
            TrendPoint(bucket=bucket, created_tasks=daily.get(bucket, (0, 0))[0],
                       completed_tasks=daily.get(bucket, (0, 0))[1])
            for bucket in buckets
        ])

    def get_top_projects(self, period: Period, limit: int) -> list[DashboardProject]:
        window = dashboard_window(period)
        count = func.count(Task.task_id).label("task_count")
        query = (
            select(Project.project_id, Project.name, count)
            .join(Task, Task.project_id == Project.project_id)
            .where(*window.includes(Task.created_at), project_scope(Task.project_id, self.user, manage=True))
            .group_by(Project.project_id, Project.name)
            .order_by(count.desc(), Project.project_id)
            .limit(limit)
        )
        return [DashboardProject.model_validate(row) for row in self.db.execute(query).mappings()]


EXPORT_HEADER = ("Статус", "Количество задач", "Доля, %", "Средний срок от создания до дедлайна, дн.")


class AnalyticsService:
    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user

    def tasks_by_status(self, params: ReportDates) -> StatusReport:
        window = report_window(params)
        count = func.count(Task.task_id).label("task_count")
        query = (
            select(TaskStatus.status_code, TaskStatus.name, count,
                   func.round(func.avg(Task.due_on - utc_date(Task.created_at)), 1).label("avg_planned_days"))
            .outerjoin(Task, and_(Task.status_code == TaskStatus.status_code,
                                  *window.includes(Task.created_at), project_scope(Task.project_id, self.user, manage=True)))
            .group_by(TaskStatus.status_code, TaskStatus.name, TaskStatus.sort_order)
            .order_by(TaskStatus.sort_order)
        )
        groups = self.db.execute(query).mappings().all()
        total = sum(row["task_count"] for row in groups)
        rows = [StatusRow(**row, share_percent=round(100 * row["task_count"] / total, 2) if total else 0)
                for row in groups]
        return StatusReport(date_from=window.start, date_to=window.end, total_tasks=total, rows=rows)


def to_csv(report: StatusReport) -> bytes:
    def number(value: float | None):
        return "" if value is None else str(value).replace(".", ",")

    def csv_text(value: str):
        return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")) else value

    buffer = StringIO(newline="")
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(EXPORT_HEADER)
    for row in report.rows:
        writer.writerow((csv_text(row.name), row.task_count, number(row.share_percent), number(row.avg_planned_days)))
    return buffer.getvalue().encode("utf-8-sig")


def to_excel(report: StatusReport) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Задачи по статусам"
    sheet.append(EXPORT_HEADER)
    for row in report.rows:
        sheet.append((row.name, row.task_count, row.share_percent / 100, row.avg_planned_days))
        sheet.cell(sheet.max_row, 1).data_type = "s"
        sheet.cell(sheet.max_row, 3).number_format = "0.00%"
        sheet.cell(sheet.max_row, 4).number_format = "0.0"
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="303030")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for letter, width in zip("ABCD", (24, 21, 14, 31)):
        sheet.column_dimensions[letter].width = width
    sheet.row_dimensions[1].height = 32
    sheet.freeze_panes = "B2"
    sheet.auto_filter.ref = sheet.dimensions
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()
