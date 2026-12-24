from datetime import date, datetime

from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey,
    ForeignKeyConstraint, Identity, Index, SmallInteger, String, Text, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "app_users"
    __table_args__ = (
        CheckConstraint("btrim(full_name) <> ''"),
        CheckConstraint("email = lower(btrim(email)) AND email <> ''"),
        CheckConstraint("btrim(password_hash) <> ''"),
        CheckConstraint("role IN ('user', 'manager', 'admin')", name="ck_users_role"),
    )

    user_id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(12), server_default=text("'user'"))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    memberships: Mapped[list["ProjectMember"]] = relationship(back_populates="user", passive_deletes="all")
    comments: Mapped[list["TaskComment"]] = relationship(back_populates="author", passive_deletes="all")


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (CheckConstraint("btrim(name) <> ''"),)

    project_id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
    members: Mapped[list["ProjectMember"]] = relationship(back_populates="project", passive_deletes="all")


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        CheckConstraint("member_role IN ('manager', 'member')"),
        Index("idx_members_user", "user_id"),
    )

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.project_id", name="fk_members_project"), primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("app_users.user_id", name="fk_members_user"), primary_key=True,
    )
    member_role: Mapped[str] = mapped_column(String(12))
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
    project: Mapped[Project] = relationship(back_populates="members")
    user: Mapped[User] = relationship(back_populates="memberships")
    authored_tasks: Mapped[list["Task"]] = relationship(
        foreign_keys=lambda: [Task.project_id, Task.author_id], back_populates="author", viewonly=True,
    )
    assigned_tasks: Mapped[list["Task"]] = relationship(
        foreign_keys=lambda: [Task.project_id, Task.assignee_id], back_populates="assignee", viewonly=True,
    )


class TaskStatus(Base):
    __tablename__ = "task_statuses"
    __table_args__ = (
        CheckConstraint("btrim(name) <> ''"),
        CheckConstraint("sort_order > 0"),
    )

    status_code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    sort_order: Mapped[int] = mapped_column(SmallInteger, unique=True)
    tasks: Mapped[list["Task"]] = relationship(back_populates="status", passive_deletes="all")


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("btrim(title) <> ''"),
        ForeignKeyConstraint(
            ["project_id", "author_id"], ["project_members.project_id", "project_members.user_id"],
            name="fk_tasks_author",
        ),
        ForeignKeyConstraint(
            ["project_id", "assignee_id"], ["project_members.project_id", "project_members.user_id"],
            name="fk_tasks_assignee",
        ),
        Index("idx_tasks_project_status_due", "project_id", "status_code", "due_on"),
        Index("idx_tasks_project_author", "project_id", "author_id"),
        Index("idx_tasks_assignee_due", "assignee_id", "due_on"),
    )

    task_id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    project_id: Mapped[int] = mapped_column(BigInteger)
    author_id: Mapped[int] = mapped_column(BigInteger)
    assignee_id: Mapped[int | None] = mapped_column(BigInteger)
    status_code: Mapped[str] = mapped_column(
        String(20), ForeignKey("task_statuses.status_code", name="fk_tasks_status"), server_default=text("'new'"),
    )
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)
    due_on: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
    author: Mapped[ProjectMember] = relationship(
        foreign_keys=[project_id, author_id], back_populates="authored_tasks", viewonly=True,
    )
    assignee: Mapped[ProjectMember | None] = relationship(
        foreign_keys=[project_id, assignee_id], back_populates="assigned_tasks", viewonly=True,
    )
    status: Mapped[TaskStatus] = relationship(back_populates="tasks")
    comments: Mapped[list["TaskComment"]] = relationship(back_populates="task", passive_deletes="all")


class TaskComment(Base):
    __tablename__ = "task_comments"
    __table_args__ = (
        CheckConstraint("btrim(body) <> ''"),
        Index("idx_comments_task_created", "task_id", "created_at", "comment_id"),
    )

    comment_id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    task_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tasks.task_id", name="fk_comments_task"))
    author_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("app_users.user_id", name="fk_comments_author"))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
    task: Mapped[Task] = relationship(back_populates="comments")
    author: Mapped[User] = relationship(back_populates="comments")


class TaskEvent(Base):
    __tablename__ = "task_events"
    __table_args__ = (
        CheckConstraint("kind IN ('status', 'assignee')", name="ck_task_events_kind"),
        Index("idx_task_events_task_event", "task_id", "event_id"),
    )

    event_id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    task_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tasks.task_id", ondelete="CASCADE", name="fk_task_events_task"),
    )
    kind: Mapped[str] = mapped_column(String(12))
    old_value: Mapped[str | None] = mapped_column(String(20))
    new_value: Mapped[str | None] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))
