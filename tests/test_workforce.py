from __future__ import annotations

import tempfile
import unittest
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image

from database.connection import Database
from backend.services import WorkforceService
from backend.errors import AuthenticationError, AuthorizationError, NotFoundError, ValidationError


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
        self.assertEqual(self.service.authenticate("EMPLOYEE", "Employee123", "Employee")["id"], self.employee["id"])
        with self.assertRaises(ValidationError):
            self.service.validate_username_available("EmPlOyEe")
        with self.assertRaises(ValidationError):
            self.service.create_user(
                self.admin["id"], "EMPLOYEE", "Duplicate", "Employee", "OtherPass123", self.manager["id"]
            )
        self.assertNotIn("password_hash", user)
        with self.assertRaises(AuthenticationError):
            self.service.authenticate("employee", "Employee123", "Manager")
        with self.db.connect() as connection:
            stored = connection.execute(
                "SELECT password_hash FROM users WHERE id = ?", (self.employee["id"],)
            ).fetchone()[0]
        self.assertNotEqual(stored, "Employee123")
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_profile_contact_hours_and_picture(self) -> None:
        user_id = self.employee["id"]
        self.service.update_gmail(user_id, "Person.Name@gmail.com")
        self.service.update_phone(user_id, "+880 1712-345678")
        self.service.update_active_hours(user_id, "09:00", "17:30")
        picture = self.root / "photo.png"
        Image.new("RGB", (2, 2), (20, 70, 180)).save(picture)
        profile = self.service.update_profile_picture(user_id, picture)

        self.assertEqual(profile["role"], "Employee")
        self.assertEqual(profile["gmail"], "person.name@gmail.com")
        self.assertEqual(profile["phone"], "+8801712345678")
        self.assertEqual(profile["active_hours"], "09:00-17:30")
        saved_picture = self.root / profile["profile_picture"]
        self.assertTrue(saved_picture.is_file())
        self.assertEqual(saved_picture.read_bytes(), picture.read_bytes())
        with Image.open(saved_picture) as saved:
            self.assertEqual(saved.size, (2, 2))
        with self.assertRaises(ValidationError):
            self.service.update_gmail(user_id, "person@example.com")
        with self.assertRaises(ValidationError):
            self.service.update_active_hours(user_id, "25:00", "17:30")

    def test_user_can_change_own_full_name(self) -> None:
        updated = self.service.update_full_name(self.employee["id"], "  Asha Ahmed  ")
        self.assertEqual(updated["full_name"], "Asha Ahmed")
        self.assertEqual(self.service.authenticate("employee", "Employee123", "Employee")["full_name"],
                         "Asha Ahmed")
        with self.assertRaisesRegex(ValidationError, "Full name is required"):
            self.service.update_full_name(self.employee["id"], "   ")
        self.assertEqual(self.service.get_user(self.employee["id"])["full_name"], "Asha Ahmed")

    def test_profile_picture_preserves_original_file(self) -> None:
        source = self.root / "landscape.png"
        picture = Image.new("RGB", (900, 450), "red")
        picture.paste("blue", (275, 0, 625, 450))
        picture.save(source)
        profile = self.service.update_profile_picture(self.employee["id"], source)
        saved_file = self.root / profile["profile_picture"]
        self.assertEqual(saved_file.read_bytes(), source.read_bytes())
        with Image.open(saved_file) as saved:
            self.assertEqual(saved.size, (900, 450))

    def test_profile_picture_accepts_escaped_and_quoted_paths_with_spaces(self) -> None:
        source = self.root / "Screenshot From Demo.jpg"
        Image.new("RGB", (611, 710), "blue").save(source)
        for entered_path in (str(source).replace(" ", "\\ "), f'"{source}"'):
            profile = self.service.update_profile_picture(self.employee["id"], entered_path)
            self.assertEqual((self.root / profile["profile_picture"]).read_bytes(), source.read_bytes())
        with self.assertRaisesRegex(ValidationError, "Image file not found"):
            self.service.update_profile_picture(self.employee["id"], str(self.root / "missing.jpg"))
        oversized = self.root / "oversized.jpg"
        oversized.write_bytes(b"x" * (5 * 1024 * 1024 + 1))
        with self.assertRaisesRegex(ValidationError, "larger than 5 MB"):
            self.service.update_profile_picture(self.employee["id"], oversized)

    def test_existing_database_gains_profile_fields(self) -> None:
        legacy = self.root / "legacy.db"
        with sqlite3.connect(legacy) as connection:
            connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, full_name TEXT, role TEXT, password_hash TEXT, active INTEGER, created_at TEXT, updated_at TEXT)")
            connection.execute("PRAGMA user_version = 1")
        Database(legacy).initialize()
        with sqlite3.connect(legacy) as connection:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertTrue({"gmail", "phone", "active_hours", "profile_picture"} <= columns)
        self.assertEqual(version, 2)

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

    def test_task_codes_follow_assigner_role_and_global_sequence(self) -> None:
        admin_task = self.service.create_task(
            self.admin["id"], self.manager["id"], "Admin task", "", "Low", self.future_deadline()
        )
        hr_task = self.service.create_task(
            self.hr["id"], self.manager["id"], "HR task", "", "Low", self.future_deadline()
        )
        manager_task = self.service.create_task(
            self.manager["id"], self.employee["id"], "Manager task", "", "Low", self.future_deadline()
        )
        self.assertEqual([admin_task["task_code"], hr_task["task_code"], manager_task["task_code"]],
                         ["A101", "H102", "M103"])
        listed = self.service.list_tasks(self.admin["id"])
        self.assertEqual({row["task_code"] for row in listed}, {"A101", "H102", "M103"})
        self.assertEqual(next(row for row in listed if row["task_code"] == "M103")["assigner_name"],
                         "Team Manager")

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

    def test_team_report_does_not_multiply_rewards_by_task_count(self) -> None:
        for title in ("First", "Second"):
            task = self.service.create_task(
                self.manager["id"], self.employee["id"], title, "", "Low", self.future_deadline()
            )
            self.service.complete_task(self.employee["id"], task["id"])
        report = next(row for row in self.service.team_performance(self.manager["id"])
                      if row["user_id"] == self.employee["id"])
        self.assertEqual(report["total_assigned"], 2)
        self.assertEqual(report["reward_points"], 20)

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
        employee_alerts = self.service.list_notifications(self.employee["id"], unread_only=True)
        self.assertTrue(any(item["kind"] == "Announcement" and "Employee notice" in item["message"]
                            for item in employee_alerts))
        self.assertFalse(any(item["kind"] == "Announcement"
                             for item in self.service.list_notifications(self.manager["id"])))
        self.assertFalse(any(item["kind"] == "Announcement"
                             for item in self.service.list_notifications(self.admin["id"])))
        self.service.create_announcement(self.admin["id"], "Everyone", "Hello")
        self.assertTrue(any(item["kind"] == "Announcement" and "Everyone" in item["message"]
                            for item in self.service.list_notifications(self.manager["id"])))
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
