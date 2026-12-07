from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from workforce import Database, WorkforceService
from workforce.backend.errors import AuthenticationError, AuthorizationError, NotFoundError, ValidationError


class WorkforceSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = Database(self.root / "workforce.db")
        self.service = WorkforceService(self.db)
        self.admin = self.service.bootstrap_admin("admin", "System Admin", "AdminPass123")
        self.hr = self.service.create_user(
            self.admin["id"], "hr.user", "Human Resources", "HR", "HrPass123", self.admin["id"]
        )
        self.manager = self.service.create_user(
            self.admin["id"], "manager", "Team Manager", "Manager", "Manager123", self.hr["id"]
        )
        self.employee = self.service.create_user(
            self.admin["id"], "employee", "Team Employee", "Employee", "Employee123", self.manager["id"]
        )
        self.other_manager = self.service.create_user(
            self.admin["id"], "manager2", "Other Manager", "Manager", "Manager234", self.admin["id"]
        )
        self.other_employee = self.service.create_user(
            self.admin["id"], "employee2", "Other Employee", "Employee", "Employee234", self.other_manager["id"]
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def future_deadline(days: int = 2) -> str:
        return (datetime.now().astimezone() + timedelta(days=days)).isoformat(timespec="seconds")

    def test_authentication_is_role_specific_and_passwords_are_hashed(self) -> None:
        user = self.service.authenticate("employee", "Employee123", "Employee")
        self.assertEqual(user["id"], self.employee["id"])
        self.assertNotIn("password_hash", user)
        with self.assertRaises(AuthenticationError):
            self.service.authenticate("employee", "Employee123", "Manager")
        with self.db.connect() as connection:
            stored = connection.execute(
                "SELECT password_hash FROM users WHERE id = ?", (self.employee["id"],)
            ).fetchone()[0]
        self.assertNotEqual(stored, "Employee123")
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_hierarchy_controls_assignment_and_access(self) -> None:
        task = self.service.create_task(
            self.manager["id"], self.employee["id"], "Prepare report", "Monthly report",
            "High", self.future_deadline(),
        )
        self.assertTrue(task["reward_eligible"])
        with self.assertRaises(AuthorizationError):
            self.other_manager_task(self.employee["id"])
        with self.assertRaises(AuthorizationError):
            self.service.get_task(self.other_manager["id"], task["id"])
        self.assertEqual(self.service.get_task(self.hr["id"], task["id"])["id"], task["id"])
        self.assertEqual(self.service.get_task(self.admin["id"], task["id"])["id"], task["id"])

    def other_manager_task(self, assignee_id: int):
        return self.service.create_task(
            self.other_manager["id"], assignee_id, "Unauthorized", "", "Low", self.future_deadline()
        )

    def test_employee_cannot_assign_or_self_assign(self) -> None:
        self.assertEqual(self.service.assignable_users(self.employee["id"]), [])
        with self.assertRaises(AuthorizationError):
            self.service.create_task(
                self.employee["id"], self.employee["id"], "Personal", "", "Low", self.future_deadline()
            )
        with self.assertRaises(AuthorizationError):
            self.service.create_task(
                self.employee["id"], self.other_employee["id"], "Delegate", "", "Low", self.future_deadline()
            )

    def test_on_time_delegated_task_earns_configured_reward(self) -> None:
        self.service.set_reward_points(self.admin["id"], 25)
        task = self.service.create_task(
            self.manager["id"], self.employee["id"], "On-time", "", "Medium", self.future_deadline()
        )
        self.service.update_task_progress(self.employee["id"], task["id"], 50)
        completed = self.service.complete_task(self.employee["id"], task["id"])
        self.assertEqual(completed["status"], "Completed")
        self.assertEqual(completed["reward_points"], 25)
        performance = self.service.performance(self.employee["id"])
        self.assertEqual(performance["reward_points"], 25)
        self.assertEqual(performance["completed_on_time"], 1)

    def test_self_task_never_changes_reward_points(self) -> None:
        task = self.service.create_task(
            self.manager["id"], self.manager["id"], "Personal planning", "", "Low", self.future_deadline()
        )
        completed = self.service.complete_task(self.manager["id"], task["id"])
        self.assertFalse(completed["reward_eligible"])
        self.assertEqual(completed["reward_points"], 0)
        self.assertEqual(self.service.performance(self.manager["id"])["reward_points"], 0)

    def test_overdue_and_late_completion_have_no_reward(self) -> None:
        task = self.service.create_task(
            self.manager["id"], self.employee["id"], "Late", "", "High", self.future_deadline()
        )
        past = (datetime.now().astimezone() - timedelta(hours=1)).isoformat(timespec="seconds")
        with self.db.transaction() as connection:
            connection.execute("UPDATE tasks SET deadline = ? WHERE id = ?", (past, task["id"]))
        self.assertEqual(self.service.refresh_overdue_tasks(), 1)
        self.assertEqual(self.service.get_task(self.employee["id"], task["id"])["status"], "Overdue")
        completed = self.service.complete_task(self.employee["id"], task["id"])
        self.assertEqual(completed["status"], "Completed Late")
        self.assertEqual(completed["reward_points"], 0)

    def test_only_assignee_updates_progress_and_history_is_preserved(self) -> None:
        task = self.service.create_task(
            self.manager["id"], self.employee["id"], "Tracked", "", "Medium", self.future_deadline()
        )
        with self.assertRaises(AuthorizationError):
            self.service.update_task_progress(self.manager["id"], task["id"], 20)
        self.service.update_task_progress(self.employee["id"], task["id"], 20)
        self.service.add_task_comment(self.manager["id"], task["id"], "Please prioritize this.")
        timeline = self.service.task_timeline(self.employee["id"], task["id"])
        self.assertGreaterEqual(len(timeline["history"]), 3)
        self.assertEqual(timeline["comments"][0]["body"], "Please prioritize this.")

    def test_private_notes_are_owner_scoped(self) -> None:
        note = self.service.create_note(self.employee["id"], "Reminder", "Private content", True)
        self.assertEqual(self.service.list_notes(self.employee["id"], "Private")[0]["id"], note["id"])
        with self.assertRaises(NotFoundError):
            self.service.get_note(self.manager["id"], note["id"])
        changed = self.service.update_note(self.employee["id"], note["id"], "New", "Text", False)
        self.assertEqual(changed["title"], "New")
        self.service.delete_note(self.employee["id"], note["id"])
        self.assertEqual(self.service.list_notes(self.employee["id"]), [])

    def test_notifications_and_role_targeted_announcements(self) -> None:
        task = self.service.create_task(
            self.manager["id"], self.employee["id"], "Alert task", "", "High", self.future_deadline()
        )
        notifications = self.service.list_notifications(self.employee["id"], unread_only=True)
        self.assertTrue(any(item["related_task_id"] == task["id"] for item in notifications))
        self.service.mark_notification_read(self.employee["id"], notifications[0]["id"])
        announcement = self.service.create_announcement(
            self.admin["id"], "Employee notice", "Read this", "Employee"
        )
        self.assertEqual(self.service.get_announcement(self.employee["id"], announcement["id"])["title"], "Employee notice")
        with self.assertRaises(NotFoundError):
            self.service.get_announcement(self.manager["id"], announcement["id"])
        with self.assertRaises(AuthorizationError):
            self.service.create_announcement(self.manager["id"], "No", "Not allowed")

    def test_performance_scope_graph_and_csv(self) -> None:
        task = self.service.create_task(
            self.manager["id"], self.employee["id"], "Done", "", "Low", self.future_deadline()
        )
        self.service.complete_task(self.employee["id"], task["id"])
        employee = self.service.performance(self.employee["id"])
        self.assertEqual(employee["completion_rate"], 100.0)
        self.assertIn("Completed", self.service.bar_chart([("Completed", 1), ("Pending", 0)]))
        with self.assertRaises(AuthorizationError):
            self.service.performance(self.other_manager["id"], self.employee["id"])
        report = self.service.export_performance_csv(self.manager["id"], self.root / "report.csv")
        text = report.read_text(encoding="utf-8")
        self.assertIn("Team Employee", text)
        self.assertIn("completion_rate", text)

    def test_account_access_password_and_admin_controls(self) -> None:
        self.service.change_password(self.employee["id"], "Employee123", "ChangedPass123")
        self.service.authenticate("employee", "ChangedPass123", "Employee")
        self.service.set_user_active(self.admin["id"], self.employee["id"], False)
        with self.assertRaises(AuthenticationError):
            self.service.authenticate("employee", "ChangedPass123", "Employee")
        with self.assertRaises(AuthorizationError):
            self.service.set_user_active(self.manager["id"], self.employee["id"], True)
        with self.assertRaises(ValidationError):
            self.service.set_user_active(self.admin["id"], self.admin["id"], False)

    def test_admin_can_change_roles_and_reporting_relationships_safely(self) -> None:
        moved = self.service.update_user_role_and_supervisor(
            self.admin["id"], self.other_employee["id"], "Employee", self.manager["id"]
        )
        self.assertEqual(moved["supervisor_id"], self.manager["id"])
        self.assertIn(self.other_employee["id"], {u["id"] for u in self.service.assignable_users(self.manager["id"])})
        with self.assertRaises(ValidationError):
            self.service.update_user_role_and_supervisor(
                self.admin["id"], self.manager["id"], "Employee", self.hr["id"]
            )
        promoted = self.service.update_user_role_and_supervisor(
            self.admin["id"], self.other_manager["id"], "HR", self.admin["id"]
        )
        self.assertEqual(promoted["role"], "HR")
        with self.assertRaises(AuthorizationError):
            self.service.update_user_role_and_supervisor(
                self.hr["id"], self.employee["id"], "Employee", self.manager["id"]
            )

    def test_backup_is_validated_and_restorable(self) -> None:
        backup = self.service.create_backup(self.admin["id"], self.root / "backup.db")
        valid, message = self.db.validate_database(backup)
        self.assertTrue(valid, message)
        note = self.service.create_note(self.admin["id"], "After backup", "temporary")
        self.assertEqual(self.service.get_note(self.admin["id"], note["id"])["title"], "After backup")
        self.service.restore_backup(self.admin["id"], backup)
        with self.assertRaises(NotFoundError):
            self.service.get_note(self.admin["id"], note["id"])
        invalid = self.root / "not-a-db.txt"
        invalid.write_text("bad", encoding="utf-8")
        self.assertFalse(self.db.validate_database(invalid)[0])

    def test_admin_audit_and_summary(self) -> None:
        summary = self.service.system_summary(self.admin["id"])
        self.assertEqual(summary["active_users"], 6)
        logs = self.service.audit_logs(self.admin["id"])
        self.assertTrue(any(log["action"] == "create" and log["entity_type"] == "user" for log in logs))
        with self.assertRaises(AuthorizationError):
            self.service.audit_logs(self.hr["id"])

    def test_role_performance_aggregates_authorized_lower_roles(self) -> None:
        task = self.service.create_task(
            self.manager["id"], self.employee["id"], "Aggregate", "", "Low", self.future_deadline()
        )
        self.service.complete_task(self.employee["id"], task["id"])
        rows = self.service.role_performance(self.hr["id"])
        employee_row = next(row for row in rows if row["role"] == "Employee")
        self.assertEqual(employee_row["completed"], 1)
        self.assertEqual(employee_row["completion_rate"], 100.0)


if __name__ == "__main__":
    unittest.main()
