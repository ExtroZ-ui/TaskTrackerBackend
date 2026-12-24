DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_attribute
        WHERE attrelid = 'app_users'::regclass AND attname = 'role' AND NOT attisdropped
    ) THEN
        ALTER TABLE app_users ADD COLUMN role VARCHAR(12) NOT NULL DEFAULT 'user';
        UPDATE app_users AS u
        SET role = CASE WHEN u.is_admin THEN 'admin' ELSE 'manager' END
        WHERE u.is_admin OR EXISTS (
            SELECT 1 FROM project_members AS m
            WHERE m.user_id = u.user_id AND m.member_role = 'manager'
        );
        ALTER TABLE app_users ADD CONSTRAINT ck_users_role CHECK (role IN ('user', 'manager', 'admin'));
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_tasks_status_due_id ON tasks (status_code, due_on, task_id);
CREATE INDEX IF NOT EXISTS idx_tasks_project_assignee ON tasks (project_id, assignee_id);
CREATE INDEX IF NOT EXISTS idx_tasks_author_id ON tasks (author_id, task_id);
CREATE INDEX IF NOT EXISTS idx_tasks_project_due_id ON tasks (project_id, due_on, task_id);
CREATE INDEX IF NOT EXISTS idx_task_comments_author_utc_day
    ON task_comments (author_id, (timezone('UTC', created_at)::date));
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects (created_at);
CREATE INDEX IF NOT EXISTS idx_projects_created_utc_day ON projects ((timezone('UTC', created_at)::date));
CREATE INDEX IF NOT EXISTS idx_projects_name ON projects (name);
CREATE INDEX IF NOT EXISTS idx_tasks_due_on ON tasks (due_on);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks (created_at);
CREATE INDEX IF NOT EXISTS idx_task_events_completed_at ON task_events (created_at, task_id)
    WHERE kind = 'status' AND new_value = 'done';
