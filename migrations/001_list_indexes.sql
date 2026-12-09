-- Применить после создания схемы Task Tracker.
\set ON_ERROR_STOP on

BEGIN;

CREATE INDEX IF NOT EXISTS idx_projects_created_utc_day
    ON projects ((timezone('UTC', created_at)::date));
CREATE INDEX IF NOT EXISTS idx_tasks_due_on
    ON tasks (due_on);
CREATE INDEX IF NOT EXISTS idx_task_comments_author_utc_day
    ON task_comments (author_id, (timezone('UTC', created_at)::date));

COMMIT;
