from __future__ import annotations

import io
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from workforce.frontend.cli import TerminalApp
from workforce import Database, WorkforceService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _future(days: int = 2) -> str:
    return (datetime.now().astimezone() + timedelta(days=days)).strftime("%Y-%m-%d")


def _run(app: TerminalApp, inputs: list[str], passwords: list[str] | None = None) -> str:
    """Drive the terminal app with canned inputs and return captured stdout."""
    out = io.StringIO()
    with (
        patch("builtins.input", side_effect=inputs),
        patch("getpass.getpass", side_effect=(passwords or [])),
        patch("sys.stdout", out),
    ):
        try:
            app.run()
        except StopIteration:
            # Ran out of scripted inputs — treat the captured output as the result.
            pass
    return out.getvalue()


# ---------------------------------------------------------------------------
# Smoke test (unchanged)
# ---------------------------------------------------------------------------

class TerminalSmokeTests(unittest.TestCase):
    """First-run setup and basic navigation."""

    def test_first_run_setup_then_admin_login_and_logout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "cli.db"

            # First run: setup wizard
            output = _run(
                TerminalApp(database),
                inputs=["admin", "Administrator", "5"],
                passwords=["AdminPass123", "AdminPass123"],
            )
            self.assertIn("Initial Admin created", output)

            # Second run: login as Admin then choose Exit (5)
            output = _run(
                TerminalApp(database),
                inputs=["1", "admin", "10", "5"],
                passwords=["AdminPass123"],
            )
            self.assertIn("Admin Portal", output)
            self.assertIn("Goodbye", output)


# ---------------------------------------------------------------------------
# Task tests
# ---------------------------------------------------------------------------

class TerminalTaskTests(unittest.TestCase):
    """Task creation and progress via the CLI."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "workforce.db"
        db = Database(self.db_path)
        svc = WorkforceService(db)
        self.admin = svc.bootstrap_admin("admin", "Admin User", "AdminPass1")
        self.hr = svc.create_user(self.admin["id"], "hr1", "HR Person", "HR", "HrPass1234", self.admin["id"])
        self.manager = svc.create_user(self.admin["id"], "mgr1", "Manager One", "Manager", "MgrPass123", self.hr["id"])
        self.employee = svc.create_user(self.admin["id"], "emp1", "Employee One", "Employee", "EmpPass123", self.manager["id"])

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _app(self) -> TerminalApp:
        return TerminalApp(self.db_path)

    def test_manager_can_assign_task_via_cli(self) -> None:
        # Portal: 3=Manager, login
        # Main menu: 2=Task Management
        # Sub menu: 1=Assign task → assignee_id, priority (3=High), title, description, deadline → pause → 0=Back
        # Main menu: 8=Logout
        inputs = [
            "3", "mgr1",                    # portal + username
            "2",                             # Task Management
            "1",                             # Assign task
            str(self.employee["id"]),        # assignee ID
            "3",                             # priority: 3=High
            "Test CLI Task",                 # title
            "A description",                 # description
            _future(),                       # deadline
            "",                              # pause (Enter)
            "0",                             # back to Task Management menu → 0=Back
            "8",                             # Main menu: Logout
        ]
        output = _run(self._app(), inputs, passwords=["MgrPass123"])
        self.assertIn("Task #", output)
        self.assertIn("created", output)

    def test_employee_can_update_progress_via_cli(self) -> None:
        # Create a task via service layer first
        db = Database(self.db_path)
        svc = WorkforceService(db)
        task = svc.create_task(
            self.manager["id"], self.employee["id"],
            "Progress task", "", "Medium", _future(),
        )
        task_id = task["id"]

        # Portal: 4=Employee
        # Main menu: 2=Task Management
        # Sub menu: 3=Update task progress → task_id, progress → pause → 0=Back
        # Main menu: 8=Logout
        inputs = [
            "4", "emp1",        # portal + username
            "2",                 # Task Management
            "3",                 # Update task progress
            str(task_id),        # task ID
            "50",                # progress %
            "",                  # pause
            "0",                 # back
            "8",                 # Logout
        ]
        output = _run(self._app(), inputs, passwords=["EmpPass123"])
        self.assertIn("In Progress", output)
        self.assertIn("50", output)

    def test_employee_cannot_see_assign_task_option(self) -> None:
        # Employee main menu → Task Management → back → Logout
        # The Task Management sub-menu for Employee should NOT contain "Assign task"
        inputs = [
            "4", "emp1",   # portal + username
            "2",           # Task Management (sub-menu is printed here)
            "0",           # back to main menu
            "8",           # Logout
        ]
        output = _run(self._app(), inputs, passwords=["EmpPass123"])
        self.assertNotIn("Assign task", output)
        self.assertIn("Task Management", output)


# ---------------------------------------------------------------------------
# Password tests
# ---------------------------------------------------------------------------

class TerminalPasswordTests(unittest.TestCase):
    """Password change flow via the CLI."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "workforce.db"
        db = Database(self.db_path)
        svc = WorkforceService(db)
        self.admin = svc.bootstrap_admin("admin", "Admin User", "AdminPass1")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_admin_can_change_own_password_via_cli(self) -> None:
        # Portal: 1=Admin
        # Main menu: 7=Change Password → (3 getpass calls) → pause
        # Main menu: 10=Logout
        inputs = [
            "1", "admin",   # portal + username
            "7",             # Change Password
            "",              # pause (after success)
            "10",            # Logout
        ]
        output = _run(
            TerminalApp(self.db_path),
            inputs=inputs,
            passwords=[
                "AdminPass1",    # login
                "AdminPass1",    # current password
                "NewAdminP4ss",  # new password
                "NewAdminP4ss",  # confirm
            ],
        )
        self.assertIn("Password changed", output)

    def test_mismatched_confirm_password_shows_error(self) -> None:
        # Mismatch → error message; then we stop (StopIteration caught by _run)
        inputs = [
            "1", "admin",
            "7",
            # After mismatch, CLI prints error then returns to main menu — we Logout
            "10",
        ]
        output = _run(
            TerminalApp(self.db_path),
            inputs=inputs,
            passwords=[
                "AdminPass1",    # login
                "AdminPass1",    # current password
                "NewAdminP4ss",  # new password
                "WrongConfirm",  # mismatch
            ],
        )
        self.assertIn("do not match", output)


# ---------------------------------------------------------------------------
# Notes tests
# ---------------------------------------------------------------------------

class TerminalNotesTests(unittest.TestCase):
    """Personal notes CRUD via the CLI."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "workforce.db"
        db = Database(self.db_path)
        svc = WorkforceService(db)
        self.admin = svc.bootstrap_admin("admin", "Admin User", "AdminPass1")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_admin_can_create_and_list_notes_via_cli(self) -> None:
        # Portal: 1=Admin
        # Main menu: 4=Personal Notes
        # Sub: 2=Create note → title, description, pin=n → pause
        # Sub: 1=List/search notes → search="" → pause
        # Sub: 0=Back
        # Main menu: 10=Logout
        inputs = [
            "1", "admin",   # portal + username
            "4",             # Personal Notes
            "2",             # Create note
            "My Test Note",  # title
            "Some content",  # description
            "n",             # pin? no
            "",              # pause
            "1",             # List/search notes
            "",              # search term (all)
            "",              # pause
            "0",             # back
            "10",            # Logout
        ]
        output = _run(TerminalApp(self.db_path), inputs, passwords=["AdminPass1"])
        self.assertIn("Note #", output)
        self.assertIn("My Test Note", output)


# ---------------------------------------------------------------------------
# Admin-only tests
# ---------------------------------------------------------------------------

class TerminalAdminTests(unittest.TestCase):
    """Admin-only operations via the CLI (user creation, backup)."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "workforce.db"
        db = Database(self.db_path)
        svc = WorkforceService(db)
        self.admin = svc.bootstrap_admin("admin", "Admin User", "AdminPass1")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_admin_can_create_hr_user_via_cli(self) -> None:
        # Portal: 1=Admin
        # Main menu: 8=User & Reporting Hierarchy
        # Sub: 2=Create user → role, supervisor_id, username, full_name (password via getpass) → pause
        # Sub: 0=Back
        # Main menu: 10=Logout
        inputs = [
            "1", "admin",
            "8",                            # User & Reporting Hierarchy
            "2",                            # Create user
            "HR",                           # role
            str(self.admin["id"]),          # supervisor ID (admin supervises HR)
            "hr.newuser",                   # username
            "New HR Person",                # full name
            "",                             # pause
            "0",                            # back
            "10",                           # Logout
        ]
        output = _run(
            TerminalApp(self.db_path),
            inputs=inputs,
            passwords=[
                "AdminPass1",    # login
                "HrTempPass1",   # new user's temporary password
            ],
        )
        self.assertIn("User #", output)
        self.assertIn("created", output)

    def test_admin_can_create_backup_via_cli(self) -> None:
        backup_path = str(Path(self.temp.name) / "backup.db")
        # Portal: 1=Admin
        # Main menu: 9=System Administration
        # Sub: 4=Create database backup → destination → pause → 0=Back
        # Main menu: 10=Logout
        inputs = [
            "1", "admin",
            "9",           # System Administration
            "4",           # Create database backup
            backup_path,   # destination path
            "",            # pause
            "0",           # back
            "10",          # Logout
        ]
        output = _run(TerminalApp(self.db_path), inputs, passwords=["AdminPass1"])
        self.assertIn("backup", output.lower())
        self.assertTrue(Path(backup_path).exists(), "Backup file was not created")


if __name__ == "__main__":
    unittest.main()
