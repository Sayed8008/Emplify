from __future__ import annotations

import io
import base64
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from frontend.cli import MenuBack, TerminalApp, choose, prompt_int, prompt_password, yes_no
from frontend.terminal_image import render_profile_picture
from database.connection import Database
from backend.services import WorkforceService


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


class TerminalInputTests(unittest.TestCase):
    def test_password_shows_one_star_per_character_and_handles_backspace(self) -> None:
        class TtyInput:
            def isatty(self) -> bool:
                return True

            def fileno(self) -> int:
                return 0

        class TtyOutput(io.StringIO):
            def isatty(self) -> bool:
                return True

        output = TtyOutput()
        with (
            patch("sys.stdin", TtyInput()), patch("sys.stdout", output),
            patch("termios.tcgetattr", return_value=[0, 0, 0, 0, 0, 0, []]),
            patch("termios.tcsetattr"),
            patch("os.read", side_effect=[b"a", b"b", b"\x7f", b"c", b"\n"]),
        ):
            self.assertEqual(prompt_password("Password: "), "ac")
        self.assertEqual(output.getvalue(), "Password: **\b \b*\n")

    @unittest.skipUnless(sys.platform.startswith("linux"), "Warp inline images are tested on Linux")
    def test_profile_picture_uses_compact_native_inline_image(self) -> None:
        class TtyOutput(io.StringIO):
            def isatty(self) -> bool:
                return True

        with tempfile.TemporaryDirectory() as directory:
            picture = Path(directory) / "avatar.png"
            image = Image.new("RGB", (240, 120), "red")
            image.paste("blue", (60, 0, 180, 120))
            image.save(picture)
            output = TtyOutput()
            self.assertTrue(render_profile_picture(
                picture, stream=output, environment={"TERM_PROGRAM": "WarpTerminal"}
            ))
            encoded = output.getvalue()
            self.assertIn("width=120px;height=120px", encoded)
            self.assertNotIn("▀", encoded)
            png = base64.b64decode(encoded.split(":", 1)[1].split("\x07", 1)[0])
            with Image.open(io.BytesIO(png)) as avatar:
                self.assertEqual(avatar.size, (120, 120))
                self.assertEqual(avatar.getpixel((60, 60))[:3], (0, 0, 255))
                self.assertEqual(avatar.getpixel((10, 60))[:3], (0, 0, 255))

    def test_profile_picture_falls_back_without_native_image_support(self) -> None:
        output = io.StringIO()
        self.assertFalse(render_profile_picture(
            "unused.png", stream=output, environment={"TERM_PROGRAM": "WarpTerminal"}
        ))
        self.assertEqual(output.getvalue(), "")

    def test_zero_leaves_menu_and_input_field(self) -> None:
        with patch("builtins.input", return_value="0"):
            self.assertIsNone(choose("Example", ["Open"]))
            with self.assertRaises(MenuBack):
                prompt_int("Task ID", 1)

    def test_three_invalid_choices_return_to_menu(self) -> None:
        with patch("builtins.input", side_effect=["x", "9", "-1"]) as input_mock:
            with self.assertRaises(MenuBack):
                choose("Example", ["Open"])
        self.assertEqual(input_mock.call_count, 3)

    def test_three_invalid_values_cancel_field(self) -> None:
        with patch("builtins.input", side_effect=["abc", "-2", "9"]) as input_mock:
            with self.assertRaises(MenuBack):
                prompt_int("Task ID", 1, 5)
        self.assertEqual(input_mock.call_count, 3)

    def test_yes_no_retries_invalid_values(self) -> None:
        with patch("builtins.input", side_effect=["maybe", "?", "yes"]) as input_mock:
            self.assertTrue(yes_no("Confirm?"))
        self.assertEqual(input_mock.call_count, 3)


# ---------------------------------------------------------------------------
# Smoke test (unchanged)
# ---------------------------------------------------------------------------

class TerminalSmokeTests(unittest.TestCase):
    """First-run setup and basic navigation."""

    def test_inbox_opens_directly_from_main_menu(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "cli.db"
            WorkforceService(Database(database)).bootstrap_admin("admin", "Administrator", "AdminPass123")
            output = _run(TerminalApp(database), ["1", "admin", "4", "0", "0", "0"],
                          passwords=["AdminPass123"])
            self.assertIn("\nInbox\n", output)

    def test_first_run_setup_then_admin_login_and_logout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "cli.db"

            # First run: setup wizard
            output = _run(
                TerminalApp(database),
                inputs=["admin", "Administrator", "0"],
                passwords=["AdminPass123", "AdminPass123"],
            )
            self.assertIn("Initial Admin created", output)
            self.assertIn("EMPlify", output)

            # Second run: login as Admin, then use 0 to log out and exit.
            output = _run(
                TerminalApp(database),
                inputs=["1", "admin", "0", "0"],
                passwords=["AdminPass123"],
            )
            self.assertIn("Admin Portal", output)
            self.assertIn("4. Inbox", output)
            self.assertIn("5. Notes", output)
            self.assertIn("6. Admin options", output)
            self.assertNotIn("More options", output)
            self.assertIn("Goodbye", output)

    def test_three_failed_logins_return_to_portal_menu(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "cli.db"
            WorkforceService(Database(database)).bootstrap_admin("admin", "Administrator", "AdminPass123")
            output = _run(
                TerminalApp(database),
                inputs=["1", "admin", "admin", "admin", "0"],
                passwords=["wrong", "wrong", "wrong"],
            )
            self.assertEqual(output.count("Invalid username, password, or portal."), 3)
            self.assertIn("Goodbye.", output)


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

    def test_hr_main_menu_keeps_existing_actions_and_permissions(self) -> None:
        output = _run(self._app(), ["2", "hr1", "0", "0"], passwords=["HrPass1234"])
        for label in ("1. Profile", "2. Tasks", "3. Reports", "4. Inbox", "5. Notes"):
            self.assertIn(label, output)
        self.assertNotIn("Admin options", output)

    def test_manager_can_assign_task_via_cli(self) -> None:
        # Portal: 3=Manager, login
        # Tasks > Create task > Assign task.
        inputs = [
            "3", "mgr1",                    # portal + username
            "2",                             # Tasks
            "3",                             # Create tasks
            "1",                             # Assign task
            str(self.employee["id"]),        # assignee ID
            "3",                             # priority: 3=High
            "Test CLI Task",                 # title
            "A description",                 # description
            _future(),                       # deadline
            "",                              # pause (Enter)
            "0",                             # back to Tasks
            "0",                             # back to main menu
            "0",                             # Log out
        ]
        output = _run(self._app(), inputs, passwords=["MgrPass123"])
        self.assertIn("Task M101 created.", output)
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
        # Tasks > All > Update progress.
        inputs = [
            "4", "emp1",        # portal + username
            "2",                 # Tasks
            "1",                 # All
            "2",                 # Update progress
            f"M{task_id + 100}", # task ID
            "50",                # progress %
            "",                  # pause
            "0",                 # back to Tasks
            "0",                 # back to main menu
            "0",                 # Log out
        ]
        output = _run(self._app(), inputs, passwords=["EmpPass123"])
        self.assertIn("In Progress", output)
        self.assertIn("50", output)

    def test_manager_my_tasks_and_assigned_tasks_are_separate(self) -> None:
        svc = WorkforceService(Database(self.db_path))
        svc.create_task(self.manager["id"], self.manager["id"], "Personal planning", "", "Low", _future())
        svc.create_task(self.manager["id"], self.employee["id"], "Delegated review", "", "Low", _future())
        app = self._app()

        views = {}
        for group in ("mine", "assigned"):
            output = io.StringIO()
            with patch("builtins.input", return_value="0"), patch("sys.stdout", output):
                app.browse_task_category(self.manager, 0, group)
            views[group] = output.getvalue()

        self.assertIn("Personal planning", views["mine"])
        self.assertNotIn("Delegated review", views["mine"])
        self.assertIn("Delegated review", views["assigned"])
        self.assertNotIn("Personal planning", views["assigned"])
        self.assertNotIn("Update progress", views["assigned"])
        self.assertNotIn("Complete task", views["assigned"])

    def test_admin_all_tasks_shows_every_task_and_supports_details(self) -> None:
        svc = WorkforceService(Database(self.db_path))
        other_admin = svc.create_user(
            self.admin["id"], "admin2", "Second Admin", "Admin", "AdminPass2"
        )
        task = svc.create_task(
            other_admin["id"], other_admin["id"], "Second admin task", "", "Low", _future()
        )
        output = _run(
            self._app(),
            inputs=["1", "admin", "2", "3", "1", "1", task["task_code"], "0", "0", "0", "0", "0"],
            passwords=["AdminPass1"],
        )
        self.assertIn("3. All tasks", output)
        self.assertIn("Second admin task", output)
        self.assertIn("Assigned by       : Second Admin", output)
        self.assertNotIn("Update progress", output)
        self.assertNotIn("Complete task", output)
        self.assertNotIn("You cannot access this task", output)

    def test_employee_can_open_listed_task_and_comment(self) -> None:
        svc = WorkforceService(Database(self.db_path))
        task = svc.create_task(
            self.manager["id"], self.employee["id"], "Review plan", "", "Medium", _future()
        )
        output = _run(
            self._app(),
            inputs=[
                "4", "emp1", "2", "1",  # Employee > Tasks > All
                "1", f"m{task['id'] + 100}", # Show details; IDs are case insensitive
                "1", "Looks good", "",      # Add comment, pause
                "0", "0", "0", "0",  # Details > list > Tasks > logout
            ],
            passwords=["EmpPass123"],
        )
        self.assertIn("Looks good", output)
        self.assertIn("Assigned by", output)
        self.assertIn("Assigned to", output)
        self.assertIn(f"Task ID           : M{task['id'] + 100}", output)
        timeline = svc.task_timeline(self.employee["id"], task["id"])
        self.assertEqual(timeline["comments"][-1]["body"], "Looks good")

    def test_employee_cannot_see_assign_task_option(self) -> None:
        # Employees cannot create tasks.
        inputs = [
            "4", "emp1",   # portal + username
            "2",           # Tasks
            "0",           # back to main menu
            "0",           # Log out
        ]
        output = _run(self._app(), inputs, passwords=["EmpPass123"])
        self.assertNotIn("Assign task", output)
        self.assertIn("\nTasks\n", output)
        self.assertIn("4. Inbox", output)
        self.assertIn("5. Notes", output)
        self.assertNotIn("Admin options", output)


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

    def test_profile_shows_role_and_contact_details(self) -> None:
        svc = WorkforceService(Database(self.db_path))
        svc.update_gmail(self.admin["id"], "admin@gmail.com")
        svc.update_phone(self.admin["id"], "+8801712345678")
        svc.update_active_hours(self.admin["id"], "09:00", "17:00")
        picture = Path(self.temp.name) / "avatar.png"
        Image.new("RGB", (2, 2), (20, 70, 180)).save(picture)
        svc.update_profile_picture(self.admin["id"], picture)
        output = _run(
            TerminalApp(self.db_path),
            inputs=["1", "admin", "1", "0", "0", "0"],
            passwords=["AdminPass1"],
        )
        self.assertIn("Profile — Admin User", output)
        self.assertIn("Role: Admin", output)
        self.assertIn("admin@gmail.com", output)
        self.assertIn("+8801712345678", output)
        self.assertIn("09:00-17:00", output)
        self.assertIn("Picture:\n", output)
        self.assertIn("Inline images are unavailable", output)
        self.assertIn("Saved photo:", output)
        self.assertNotIn("Picture could not be displayed", output)

    def test_rich_profile_refreshes_after_edit(self) -> None:
        class TtyOutput(io.StringIO):
            def isatty(self) -> bool:
                return True

        output = TtyOutput()
        with (
            patch("sys.stdout", output),
            patch("builtins.input", side_effect=["2", "updated@gmail.com", "0"]),
            patch.dict("os.environ", {"TERM": "xterm-256color", "COLUMNS": "70"}),
        ):
            TerminalApp(self.db_path).profile_menu(self.admin)
        self.assertEqual(output.getvalue().count("USER PROFILE"), 2)
        self.assertIn("Gmail updated.", output.getvalue())
        self.assertIn("updated@gmail.com", output.getvalue())
        self.assertEqual(WorkforceService(Database(self.db_path)).get_user(self.admin["id"])["gmail"],
                         "updated@gmail.com")

    def test_change_name_updates_profile_and_dashboard_identity(self) -> None:
        class TtyOutput(io.StringIO):
            def isatty(self) -> bool:
                return True

        output = TtyOutput()
        user = dict(self.admin)
        with (
            patch("sys.stdout", output),
            patch("builtins.input", side_effect=["6", "  New Admin Name  ", "0"]),
            patch.dict("os.environ", {"TERM": "xterm-256color", "COLUMNS": "70"}),
        ):
            TerminalApp(self.db_path).profile_menu(user)
        self.assertIn("[6]", output.getvalue())
        self.assertIn("Change name", output.getvalue())
        self.assertIn("Name updated.", output.getvalue())
        self.assertEqual(user["full_name"], "New Admin Name")
        self.assertEqual(WorkforceService(Database(self.db_path)).get_user(user["id"])["full_name"],
                         "New Admin Name")

    def test_profile_picture_upload_accepts_warp_escaped_path(self) -> None:
        source = Path(self.temp.name) / "Screenshot From Demo.jpg"
        Image.new("RGB", (611, 710), (30, 70, 120)).save(source)
        escaped = str(source).replace(" ", "\\ ")
        output = _run(TerminalApp(self.db_path),
                      inputs=["1", "admin", "1", "1", escaped, "0", "0", "0"],
                      passwords=["AdminPass1"])
        self.assertIn("Profile picture saved.", output)
        self.assertNotIn("larger than 5 MB", output)
        profile = WorkforceService(Database(self.db_path)).get_user(self.admin["id"])
        self.assertEqual((self.db_path.parent / profile["profile_picture"]).read_bytes(), source.read_bytes())

    def test_admin_can_change_own_password_via_cli(self) -> None:
        # Portal: 1=Admin
        # Profile > Change password.
        inputs = [
            "1", "admin",   # portal + username
            "1",             # Profile
            "5",             # Change password
            "",              # pause (after success)
            "0",             # back to main menu
            "0",             # Log out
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
            "1", "5", "",  # Profile > Change password > pause after mismatch
            "0", "0",       # Back to main menu, log out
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
        # Notes on the main menu
        # Sub: 2=Create note → title, description, pin=n → pause
        # Sub: 1=List/search notes → search="" → pause
        # Sub: 0=Back
        # Back to the main menu, then log out.
        inputs = [
            "1", "admin",   # portal + username
            "5",             # Notes
            "2",             # Create note
            "My Test Note",  # title
            "Some content",  # description
            "n",             # pin? no
            "",              # pause
            "1",             # List/search notes
            "",              # search term (all)
            "",              # pause
            "0",             # back to main menu
            "0",             # Log out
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
        # Admin options > People
        # Sub: 2=Create user → role, supervisor_id, username, full_name (password via getpass) → pause
        # Sub: 0=Back
        # Back to the main menu, then log out.
        inputs = [
            "1", "admin",
            "6", "1",                  # Admin options > People
            "2",                            # Create user
            "HR",                           # role
            str(self.admin["id"]),          # supervisor ID (admin supervises HR)
            "hr.newuser",                   # username
            "New HR Person",                # full name
            "",                             # pause
            "0", "0", "0",            # back to main, log out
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

    def test_duplicate_username_is_rejected_before_name_and_password(self) -> None:
        inputs = [
            "1", "admin", "6", "1", "2", "HR", str(self.admin["id"]),
            "ADMIN", "", "0", "0", "0", "0",
        ]
        output = io.StringIO()
        with (
            patch("builtins.input", side_effect=inputs) as input_mock,
            patch("getpass.getpass", side_effect=["AdminPass1"]) as password_mock,
            patch("sys.stdout", output),
        ):
            TerminalApp(self.db_path).run()

        self.assertIn("Username already exists.", output.getvalue())
        prompts = [call.args[0] for call in input_mock.call_args_list]
        self.assertNotIn("Full name: ", prompts)
        self.assertEqual(password_mock.call_count, 1)  # Login only.

    def test_admin_can_create_backup_via_cli(self) -> None:
        backup_path = str(Path(self.temp.name) / "backup.db")
        # Portal: 1=Admin
        # Admin options > System > Backups > Create
        inputs = [
            "1", "admin",
            "6", "2",       # Admin options > System
            "4",           # Backups
            "1",           # Create
            backup_path,   # destination path
            "",            # pause
            "0", "0", "0", "0",       # back to main, log out
        ]
        output = _run(TerminalApp(self.db_path), inputs, passwords=["AdminPass1"])
        self.assertIn("backup", output.lower())
        self.assertTrue(Path(backup_path).exists(), "Backup file was not created")


if __name__ == "__main__":
    unittest.main()
