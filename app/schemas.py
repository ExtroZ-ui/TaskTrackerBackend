from datetime import date, datetime
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from typing_extensions import TypedDict

from app.errors import ValidationError

MAX_ID = 9_223_372_036_854_775_807
ObjectId = Annotated[int, Field(gt=0, le=MAX_ID, strict=True)]
QueryId = Annotated[int, Field(gt=0, le=MAX_ID)]
ProjectName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
TaskTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Description = Annotated[str, StringConstraints(max_length=10000)]
StatusCode = Literal["new", "in_progress", "review", "done"]


class ProjectWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ProjectName
    description: Description | None = None


class ProjectCreate(ProjectWrite):
    manager_id: ObjectId


class ProjectPatch(TypedDict, total=False):
    __pydantic_config__ = ConfigDict(extra="forbid")

    name: ProjectName
    description: Description | None


class ProjectResponse(ProjectWrite):
    model_config = ConfigDict(from_attributes=True)

    project_id: int
    created_at: datetime


class TaskFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: TaskTitle
    description: Description | None = None
    due_on: date
    assignee_id: ObjectId | None = None


class TaskCreate(TaskFields):
    project_id: ObjectId
    author_id: ObjectId


class TaskWrite(TaskFields):
    status_code: StatusCode


class TaskPatch(TypedDict, total=False):
    __pydantic_config__ = ConfigDict(extra="forbid")

    title: TaskTitle
    description: Description | None
    due_on: date
    assignee_id: ObjectId | None
    status_code: StatusCode


class TaskResponse(TaskWrite):
    model_config = ConfigDict(from_attributes=True)

    task_id: int
    project_id: int
    author_id: int
    created_at: datetime


class TaskOperation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class TaskTransition(TaskOperation):
    expected_status: StatusCode
    status_code: StatusCode


class TaskReassignment(TaskOperation):
    expected_assignee_id: ObjectId | None
    assignee_id: ObjectId | None


class TaskEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: int
    task_id: int
    kind: Literal["status", "assignee"]
    old_value: str | None
    new_value: str | None
    note: str | None
    created_at: datetime


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ErrorResponse(BaseModel):
    detail: str
    error_code: str
    field: str | None = None
    entity: str | None = None
    id: int | None = None
    errors: list[ValidationIssue] | None = None


SearchTerm = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Item = TypeVar("Item")


class PaginatedResponse(BaseModel, Generic[Item]):
    items: list[Item]
    total: int
    page: int
    per_page: int
    total_pages: int


class ListParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int | None = Field(None, ge=1, le=MAX_ID // 100 + 1, description="Номер страницы. По умолчанию 1.")
    per_page: int | None = Field(None, ge=1, le=100, description="Размер страницы. По умолчанию 10.")
    sort_order: Literal["asc", "desc"] = Field("asc", description="Направление сортировки.")
    search: SearchTerm | None = Field(None, description="Подстрока без учёта регистра.")
    id_min: QueryId | None = Field(None, description="Минимальный ID записи, включительно.")
    id_max: QueryId | None = Field(None, description="Максимальный ID записи, включительно.")
    skip: int | None = Field(None, ge=0, le=MAX_ID, description="Смещение для клиентов практики № 4.")
    limit: int | None = Field(None, ge=1, le=100, description="Лимит для клиентов практики № 4.")

    @property
    def uses_offset(self) -> bool:
        return self.skip is not None or self.limit is not None

    @model_validator(mode="after")
    def validate_pagination(self):
        if self.uses_offset and (self.page is not None or self.per_page is not None):
            raise ValidationError("Укажите либо page/per_page, либо skip/limit.", field="page")
        if self.id_min is not None and self.id_max is not None and self.id_min > self.id_max:
            raise ValidationError("Верхняя граница ID меньше нижней.", field="id_max")
        return self


class ProjectListParams(ListParams):
    sort_by: Literal["project_id", "name", "created_at"] = "project_id"
    name: ProjectName | None = Field(None, description="Точное совпадение названия.")
    created_from: date | None = Field(None, description="Дата создания с указанного дня (UTC, включительно).")
    created_to: date | None = Field(None, description="Дата создания по указанный день (UTC, включительно).")
    member_id: QueryId | None = None
    member_role: Literal["manager", "member"] | None = None

    @model_validator(mode="after")
    def validate_range(self):
        if self.created_from and self.created_to and self.created_from > self.created_to:
            raise ValidationError("Конец диапазона создания раньше начала.", field="created_to")
        return self


class TaskListParams(ListParams):
    sort_by: Literal["task_id", "title", "due_on", "created_at", "status_code", "assignee_id"] = "task_id"
    status_code: StatusCode | None = None
    project_id: QueryId | None = None
    assignee_id: QueryId | None = None
    due_from: date | None = Field(None, description="Нижняя граница срока (включительно).")
    due_to: date | None = Field(None, description="Верхняя граница срока (включительно).")

    @model_validator(mode="after")
    def validate_range(self):
        if self.due_from and self.due_to and self.due_from > self.due_to:
            raise ValidationError("Конец диапазона сроков раньше начала.", field="due_to")
        return self


class CommentListParams(ListParams):
    sort_by: Literal["comment_id", "task_id", "author_id", "created_at"] = "comment_id"
    task_id: QueryId | None = None
    author_id: QueryId | None = None
    project_id: QueryId | None = None
    created_from: date | None = Field(None, description="Начало диапазона по UTC, включительно.")
    created_to: date | None = Field(None, description="Конец диапазона по UTC, включительно.")

    @model_validator(mode="after")
    def validate_range(self):
        if self.created_from and self.created_to and self.created_from > self.created_to:
            raise ValidationError("Конец диапазона создания раньше начала.", field="created_to")
        return self


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    comment_id: int
    task_id: int
    author_id: int
    body: str
    created_at: datetime


class UserOption(BaseModel):
    user_id: int
    full_name: str


class StatusCount(BaseModel):
    status_code: str
    name: str
    total: int


class TaskStats(BaseModel):
    total: int
    sum_lead_time_days: int
    avg_lead_time_days: float | None
    by_status: list[StatusCount]


class ProjectRank(BaseModel):
    project_id: int
    name: str
    task_count: int
    overdue_tasks: int


class ProjectTaskStats(BaseModel):
    project_id: int
    name: str
    total: int
    sum_lead_time_days: int
    avg_lead_time_days: float | None
