from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from app.errors import ValidationError

Period = Literal["week", "month", "year"]


class ReportDates(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_from: date | None = None
    date_to: date | None = None

    @model_validator(mode="after")
    def ordered(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValidationError("Конец периода наступает раньше начала.", field="date_to")
        return self


class DashboardKpi(BaseModel):
    date_from: date
    date_to: date
    created_tasks: int
    completed_tasks: int
    avg_completion_days: float | None
    new_projects: int


class TrendPoint(BaseModel):
    bucket: date
    created_tasks: int
    completed_tasks: int


class DashboardTrend(BaseModel):
    granularity: Literal["day", "month"]
    points: list[TrendPoint]


class DashboardProject(BaseModel):
    project_id: int
    name: str
    task_count: int


class StatusRow(BaseModel):
    status_code: str
    name: str
    task_count: int
    share_percent: float
    avg_planned_days: float | None


class StatusReport(BaseModel):
    date_from: date
    date_to: date
    total_tasks: int
    rows: list[StatusRow]
