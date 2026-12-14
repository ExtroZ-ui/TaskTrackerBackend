-- Индексы по времени для отчётов практики № 11.
\set ON_ERROR_STOP on

BEGIN;

CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects (created_at);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks (created_at);
CREATE INDEX IF NOT EXISTS idx_task_events_completed_at ON task_events (created_at, task_id)
    WHERE kind = 'status' AND new_value = 'done';

COMMIT;
