from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.dependencies import CurrentUser, Manager, allowed_task
from app.report_documents import DocumentService
from app.report_models import DashboardKpi, DashboardProject, DashboardTrend, Period, ReportDates, StatusReport
from app.report_services import AnalyticsService, DashboardService, to_csv, to_excel
from app.routers.shared import ApiId, BAD_REQUEST, Db, NOT_FOUND

router = APIRouter(prefix="/reports", tags=["Отчёты"], responses=BAD_REQUEST)
CSV_MIME = "text/csv"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF_MIME = "application/pdf"


def file_response(media_type, name, data):
    return Response(data, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{name}"'})


def binary_response(media_type):
    return {200: {"content": {media_type: {"schema": {"type": "string", "format": "binary"}}}}}


@router.get("/dashboard/kpi", response_model=DashboardKpi, summary="Показатели дашборда")
def kpi(db: Db, user: Manager, period: Period = "month"):
    return DashboardService(db, user).get_kpi_summary(period)


@router.get("/dashboard/activity", response_model=DashboardTrend, summary="Динамика создания и завершения задач")
def activity(db: Db, user: Manager, period: Period = "month"):
    return DashboardService(db, user).get_activity_chart_data(period)


@router.get("/dashboard/top-projects", response_model=list[DashboardProject], summary="Проекты по числу созданных задач")
def top_projects(db: Db, user: Manager, period: Period = "month", limit: Annotated[int, Query(ge=1, le=100)] = 5):
    return DashboardService(db, user).get_top_projects(period, limit)


@router.get("/analytics/tasks-by-status", response_model=StatusReport, summary="Задачи по текущим статусам")
def tasks_by_status(db: Db, user: Manager, dates: Annotated[ReportDates, Query()]):
    return AnalyticsService(db, user).tasks_by_status(dates)


@router.get("/analytics/tasks-by-status/csv", response_class=Response, responses=binary_response(CSV_MIME), summary="Экспорт отчёта в CSV")
def download_csv(db: Db, user: Manager, dates: Annotated[ReportDates, Query()]):
    report = AnalyticsService(db, user).tasks_by_status(dates)
    return file_response(CSV_MIME, "tasks-by-status.csv", to_csv(report))


@router.get("/analytics/tasks-by-status/excel", response_class=Response, responses=binary_response(XLSX_MIME), summary="Экспорт отчёта в Excel")
def download_excel(db: Db, user: Manager, dates: Annotated[ReportDates, Query()]):
    report = AnalyticsService(db, user).tasks_by_status(dates)
    return file_response(XLSX_MIME, "tasks-by-status.xlsx", to_excel(report))


@router.get("/documents/tasks/{task_id}/pdf", response_class=Response, responses={**NOT_FOUND, **binary_response(PDF_MIME)}, summary="Карточка задачи в PDF")
def task_pdf(db: Db, task_id: ApiId, user: CurrentUser):
    task = allowed_task(db, task_id, user)
    return file_response(PDF_MIME, f"task-{task_id}.pdf", DocumentService(db).generate_task_pdf(task))
