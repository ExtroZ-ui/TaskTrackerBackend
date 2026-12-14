from contextlib import contextmanager
import os
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.errors import ValidationError
from app.workflow import StaleTaskError, require_assignee, require_current, validate_transition


class WorkflowRulesTest(unittest.TestCase):
    def test_allowed_transitions(self):
        for current, target in [
            ("new", "in_progress"), ("in_progress", "review"),
            ("review", "in_progress"), ("review", "done"),
        ]:
            with self.subTest(current=current, target=target):
                validate_transition(current, target)

    def test_invalid_transitions(self):
        for current, target in [("new", "done"), ("review", "review"), ("done", "in_progress")]:
            with self.subTest(current=current, target=target):
                with self.assertRaises(ValidationError):
                    validate_transition(current, target)

    def test_assignee_is_required_after_new(self):
        require_assignee("new", None)
        require_assignee("review", 12)
        with self.assertRaises(ValidationError):
            require_assignee("in_progress", None)

    def test_stale_status_and_assignee(self):
        require_current(None, None, "assignee_id")
        for actual, expected, field in [("review", "new", "status_code"), (5, None, "assignee_id")]:
            with self.subTest(field=field):
                with self.assertRaises(StaleTaskError) as error:
                    require_current(actual, expected, field)
                self.assertEqual(error.exception.status_code, 409)


class TransactionTest(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql+psycopg2://postgres@127.0.0.1/task_tracker"}):
            from app import services
        self.services = services
        self.task = SimpleNamespace(assignee_id=2, status_code="new", project_id=1)
        self.steps = []
        self.db = Mock()
        self.db.begin.side_effect = self.transaction
        self.db.flush.side_effect = lambda: self.steps.append("flush")
        self.db.add_all.side_effect = lambda _: self.steps.append("history")

    @contextmanager
    def transaction(self):
        try:
            yield
        except Exception:
            self.steps.append("rollback")
            raise
        else:
            self.steps.append("commit")

    def test_save_history_before_commit_and_log_after(self):
        with (
            patch.object(self.services, "get_task", return_value=self.task) as fetch,
            patch.object(self.services, "active_membership", return_value=object()),
            patch.object(self.services.logger, "info", side_effect=lambda *args: self.steps.append("log")),
        ):
            result = self.services.update_task(self.db, 9, {"status_code": "in_progress"})
        self.assertEqual(result.status_code, "in_progress")
        fetch.assert_called_once_with(self.db, 9, for_update=True)
        self.assertEqual(self.steps, ["flush", "history", "commit", "log"])

    def test_error_writing_history_rolls_back_without_log(self):
        self.db.add_all.side_effect = RuntimeError("history write failure")
        with (
            patch.object(self.services, "get_task", return_value=self.task),
            patch.object(self.services, "active_membership", return_value=object()),
            patch.object(self.services.logger, "info") as log,
        ):
            with self.assertRaisesRegex(RuntimeError, "history write failure"):
                self.services.update_task(self.db, 9, {"status_code": "in_progress"})
        self.assertEqual(self.steps, ["flush", "rollback"])
        log.assert_not_called()


if __name__ == "__main__":
    unittest.main()
