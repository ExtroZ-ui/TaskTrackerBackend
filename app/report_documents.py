from datetime import UTC, datetime
import os
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import TextStyle
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project, TaskEvent, TaskStatus, User
from app.services import get_task

TEMPLATES = Environment(
    loader=FileSystemLoader(Path(__file__).with_name("templates")),
    autoescape=select_autoescape(("html",)),
    trim_blocks=True,
    lstrip_blocks=True,
)


def font_paths() -> tuple[Path, Path]:
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    override = os.getenv("REPORT_FONT_DIR")
    candidates = [
        (windows / "arial.ttf", windows / "arialbd.ttf"),
        (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
        (Path("/System/Library/Fonts/Supplemental/Arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")),
    ]
    if override:
        directory = Path(override)
        candidates.insert(0, (directory / "DejaVuSans.ttf", directory / "DejaVuSans-Bold.ttf"))
    for regular, bold in candidates:
        if regular.is_file() and bold.is_file():
            return regular, bold
    raise RuntimeError("Для PDF нужны файлы DejaVuSans.ttf и DejaVuSans-Bold.ttf в каталоге REPORT_FONT_DIR.")


class TaskPdf(FPDF):
    def footer(self):
        self.set_y(-15)
        self.set_font("ReportSans", size=9)
        self.set_text_color(90)
        self.cell(0, 5, f"Task Tracker   |   {self.page_no()}/{{nb}}", align="R")


class DocumentService:
    def __init__(self, db: Session):
        self.db = db

    def generate_task_pdf(self, task_id: int) -> bytes:
        task = get_task(self.db, task_id)
        project = self.db.scalar(select(Project.name).where(Project.project_id == task.project_id))
        statuses = dict(self.db.execute(select(TaskStatus.status_code, TaskStatus.name)).all())
        events = list(self.db.scalars(
            select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.event_id.desc()).limit(20),
        ))
        user_ids = {task.author_id, task.assignee_id} - {None}
        user_ids.update(int(value) for event in events if event.kind == "assignee"
                        for value in (event.old_value, event.new_value) if value and value.isdecimal())
        users = dict(self.db.execute(select(User.user_id, User.full_name).where(User.user_id.in_(user_ids))).all())

        def user(value):
            return users.get(int(value), f"Пользователь № {value}") if value else "Не назначен"

        def stamp(value: datetime):
            return value.astimezone(UTC).strftime("%d.%m.%Y %H:%M")

        history = []
        for event in events:
            if event.kind == "status":
                previous = statuses.get(event.old_value, event.old_value)
                target = statuses.get(event.new_value, event.new_value)
            else:
                previous, target = user(event.old_value), user(event.new_value)
            history.append((stamp(event.created_at), f"{previous} → {target}", event.note))
        html = TEMPLATES.get_template("task_card.html").render(
            task=task, project=project, status=statuses.get(task.status_code, task.status_code),
            assignee=user(task.assignee_id), author=user(task.author_id), created_at=stamp(task.created_at), history=history,
        )
        regular, bold = font_paths()
        pdf = TaskPdf()
        pdf.set_margins(18, 18, 18)
        pdf.set_auto_page_break(True, 22)
        pdf.set_title(f"Карточка задачи № {task_id}")
        pdf.add_font("ReportSans", fname=regular)
        pdf.add_font("ReportSans", style="B", fname=bold)
        pdf.add_page()
        pdf.set_font("ReportSans", size=11)
        pdf.write_html(html, font_family="ReportSans", tag_styles={
            "h1": TextStyle(font_style="B", font_size_pt=22, color="#242424", t_margin=5, b_margin=.45),
            "h2": TextStyle(font_style="B", font_size_pt=15, color="#242424", t_margin=5, b_margin=.35),
            "p": TextStyle(t_margin=1, b_margin=1),
        })
        return bytes(pdf.output())
