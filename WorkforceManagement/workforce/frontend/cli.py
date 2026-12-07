"""Numbered terminal interface with separate role portals."""

from __future__ import annotations

import argparse
import getpass
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from ..backend.database import Database
from ..backend.errors import WorkforceError
from ..backend.services import FINAL_STATUSES, OPEN_STATUSES, PRIORITIES, ROLES, WorkforceService


def prompt(label: str, required: bool = True) -> str:
    while True:
        value = input(f"{label}: ").strip()
        if value or not required:
            return value
        print("A value is required.")


def prompt_int(label: str, minimum: int | None = None, maximum: int | None = None) -> int:
    while True:
        try:
            value = int(prompt(label))
            if minimum is not None and value < minimum:
                raise ValueError
            if maximum is not None and value > maximum:
                raise ValueError
            return value
        except ValueError:
            bounds = ""
            if minimum is not None or maximum is not None:
                bounds = f" ({minimum if minimum is not None else '-infinity'} to {maximum if maximum is not None else 'infinity'})"
            print(f"Enter a valid whole number{bounds}.")


def choose(title: str, choices: list[str], allow_back: bool = True) -> int | None:
    print(f"\n{title}")
    for index, value in enumerate(choices, 1):
        print(f"  {index}. {value}")
    if allow_back:
        print("  0. Back")
    while True:
        selection = input("Choose: ").strip()
        try:
            number = int(selection)
            if allow_back and number == 0:
                return None
            if 1 <= number <= len(choices):
                return number - 1
        except ValueError:
            pass
        print("Invalid selection.")


def yes_no(label: str, default: bool = False) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    value = input(f"{label} {suffix}: ").strip().lower()
    if not value:
        return default
    return value in {"y", "yes"}


def pause() -> None:
    input("\nPress Enter to continue...")


def shorten(value: Any, width: int = 28) -> str:
    text = "" if value is None else str(value)
    return text if len(text) <= width else text[: width - 3] + "..."


def table(rows: list[dict[str, Any]], fields: list[tuple[str, str, int]]) -> None:
    if not rows:
        print("No records found.")
        return
    header = " | ".join(f"{label:<{width}}" for _, label, width in fields)
    print(header)
    print("-" * len(header))
    for row in rows:
        print(" | ".join(f"{shorten(row.get(key), width):<{width}}" for key, _, width in fields))


def format_date(value: str | None) -> str:
    if not value:
        return "-"
    try:
        return datetime.fromisoformat(value).strftime("%d-%m-%Y %H:%M")
    except ValueError:
        return value


class TerminalApp:
    def __init__(self, database_path: str | Path) -> None:
        self.service = WorkforceService(Database(database_path))

    def run(self) -> None:
        print("=" * 62)
        print(" Employee's Workforce Management System")
        print("=" * 62)
        if self.service.db.is_empty():
            self.initial_setup()
        while True:
            selection = choose("Choose Portal", [*ROLES, "Exit"], allow_back=False)
            if selection == 4:
                print("Goodbye.")
                return
            role = ROLES[selection]
            username = prompt("Username")
            password = getpass.getpass("Password: ")
            try:
                user = self.service.authenticate(username, password, role)
                self.portal(user)
            except WorkforceError as exc:
                print(f"Error: {exc}")

    def initial_setup(self) -> None:
        print("\nFirst-run setup: create the initial Admin account.")
        while True:
            try:
                username = prompt("Admin username")
                full_name = prompt("Admin full name")
                password = getpass.getpass("Admin password (minimum 8 characters): ")
                confirmation = getpass.getpass("Confirm password: ")
                if password != confirmation:
                    print("Passwords do not match.")
                    continue
                self.service.bootstrap_admin(username, full_name, password)
                print("Initial Admin created. The default on-time reward is 10 points.")
                return
            except WorkforceError as exc:
                print(f"Error: {exc}")
            except ValueError as exc:
                print(f"Error: {exc}")

    def portal(self, user: dict[str, Any]) -> None:
        while True:
            print(f"\n{user['role']} Portal — {user['full_name']}")
            choices = [
                "Dashboard",
                "Task Management",
                "Performance Reports & Graphs",
                "Personal Notes",
                "Notifications",
                "Announcements",
                "Change Password",
            ]
            handlers: list[Callable[[], None]] = [
                lambda: self.dashboard(user),
                lambda: self.tasks_menu(user),
                lambda: self.reports_menu(user),
                lambda: self.notes_menu(user),
                lambda: self.notifications_menu(user),
                lambda: self.announcements_menu(user),
                lambda: self.change_password(user),
            ]
            if user["role"] == "Admin":
                choices.extend(["User & Reporting Hierarchy", "System Administration"])
                handlers.extend([lambda: self.users_menu(user), lambda: self.admin_menu(user)])
            choices.append("Logout")
            selected = choose("Main Menu", choices, allow_back=False)
            if selected == len(choices) - 1:
                return
            try:
                handlers[selected]()
            except (WorkforceError, ValueError) as exc:
                print(f"Error: {exc}")
                pause()

    def dashboard(self, user: dict[str, Any]) -> None:
        performance = self.service.performance(user["id"])
        unread = len(self.service.list_notifications(user["id"], unread_only=True))
        print(f"\n{user['role']} Dashboard")
        print(f"Assigned: {performance['total_assigned']} | Completed: {performance['completed']} | "
              f"Pending: {performance['pending']} | In progress: {performance['in_progress']} | "
              f"Overdue: {performance['overdue']}")
        print(f"Reward points: {performance['reward_points']} | Unread notifications: {unread}")
        tasks = self.service.list_tasks(user["id"])
        table(tasks[:8], [
            ("id", "ID", 5), ("title", "Task", 26), ("priority", "Priority", 8),
            ("status", "Status", 14), ("progress", "%", 4), ("deadline", "Deadline", 25),
        ])
        pause()

    # ---------- tasks ----------
    def tasks_menu(self, user: dict[str, Any]) -> None:
        while True:
            choices = ["List tasks", "View task details", "Update task progress", "Complete task", "Add comment"]
            actions: list[Callable[[], None]] = [
                lambda: self.list_tasks(user), lambda: self.view_task(user),
                lambda: self.update_progress(user), lambda: self.complete_task(user),
                lambda: self.add_comment(user),
            ]
            if user["role"] != "Employee":
                choices = ["Assign task", "Create personal task"] + choices
                actions = [lambda: self.create_task(user, False), lambda: self.create_task(user, True)] + actions
            selected = choose("Task Management", choices)
            if selected is None:
                return
            try:
                actions[selected]()
            except WorkforceError as exc:
                print(f"Error: {exc}")
            pause()

    def create_task(self, user: dict[str, Any], self_task: bool) -> None:
        if self_task:
            assignee_id = user["id"]
            print("Personal tasks are tracked normally but always award zero reward points.")
        else:
            candidates = self.service.assignable_users(user["id"])
            table(candidates, [("id", "ID", 5), ("full_name", "Name", 28), ("role", "Role", 10)])
            if not candidates:
                return
            assignee_id = prompt_int("Assignee ID", 1)
        priority_index = choose("Priority", list(PRIORITIES), allow_back=False)
        task = self.service.create_task(
            user["id"], assignee_id, prompt("Title"), prompt("Description", required=False),
            PRIORITIES[priority_index], prompt("Deadline (YYYY-MM-DD, DD-MM-YYYY, or ISO date/time)"),
        )
        print(f"Task #{task['id']} created.")

    def list_tasks(self, user: dict[str, Any]) -> None:
        statuses = ["All", *OPEN_STATUSES, *FINAL_STATUSES]
        selected = choose("Status filter", statuses, allow_back=False)
        rows = self.service.list_tasks(user["id"], None if selected == 0 else statuses[selected])
        for row in rows:
            row["deadline"] = format_date(row["deadline"])
        table(rows, [
            ("id", "ID", 5), ("title", "Title", 25), ("assignee_name", "Assignee", 20),
            ("status", "Status", 14), ("progress", "%", 4), ("deadline", "Deadline", 17),
            ("reward_points", "Points", 6),
        ])

    def view_task(self, user: dict[str, Any]) -> None:
        task_id = prompt_int("Task ID", 1)
        task = self.service.get_task(user["id"], task_id)
        labels = {
            "id": "Task ID", "title": "Title", "description": "Description", "priority": "Priority",
            "assigner_name": "Assigned by", "assignee_name": "Assigned to", "deadline": "Deadline",
            "status": "Status", "progress": "Progress", "completed_at": "Completed",
            "reward_eligible": "Reward eligible", "reward_points": "Reward points",
        }
        print()
        for key, label in labels.items():
            value = task.get(key)
            if key in {"deadline", "completed_at"}:
                value = format_date(value)
            if key == "reward_eligible":
                value = "Yes" if value else "No (self-assigned)"
            print(f"{label:<18}: {value if value not in (None, '') else '-'}")
        timeline = self.service.task_timeline(user["id"], task_id)
        print("\nHistory")
        table(timeline["history"], [
            ("created_at", "When", 25), ("actor_name", "Actor", 20),
            ("action", "Action", 30), ("new_value", "Value", 24),
        ])
        print("\nComments")
        table(timeline["comments"], [
            ("created_at", "When", 25), ("author_name", "Author", 20), ("body", "Comment", 45),
        ])

    def update_progress(self, user: dict[str, Any]) -> None:
        task = self.service.update_task_progress(
            user["id"], prompt_int("Task ID", 1), prompt_int("Progress percentage", 0, 100)
        )
        print(f"Task updated: {task['status']} ({task['progress']}%).")

    def complete_task(self, user: dict[str, Any]) -> None:
        task = self.service.complete_task(user["id"], prompt_int("Task ID", 1))
        print(f"Task completed as {task['status']}; reward: {task['reward_points']} points.")

    def add_comment(self, user: dict[str, Any]) -> None:
        self.service.add_task_comment(user["id"], prompt_int("Task ID", 1), prompt("Comment"))
        print("Comment added.")

    # ---------- reports ----------
    def reports_menu(self, user: dict[str, Any]) -> None:
        while True:
            choices = ["My performance", "My task-status graph", "Completion trend", "Export CSV"]
            if user["role"] != "Employee":
                choices.insert(1, "Individual/team performance")
                choices.insert(2, "Role summary")
                choices.insert(4, "Team completion graph")
                choices.insert(5, "Reward comparison graph")
            selected = choose("Performance Reports & Graphs", choices)
            if selected is None:
                return
            try:
                label = choices[selected]
                if label == "My performance":
                    self.print_performance(self.service.performance(user["id"]))
                elif label == "Individual/team performance":
                    rows = self.service.team_performance(user["id"])
                    table(rows, [
                        ("user_id", "ID", 5), ("full_name", "Name", 22), ("role", "Role", 10),
                        ("total_assigned", "Total", 6), ("completed", "Done", 6),
                        ("overdue", "Overdue", 8), ("completion_rate", "Rate %", 8),
                        ("reward_points", "Points", 7),
                    ])
                elif label == "Role summary":
                    rows = self.service.role_performance(user["id"])
                    table(rows, [
                        ("role", "Role", 10), ("users", "Users", 6), ("total_assigned", "Total", 6),
                        ("completed", "Done", 6), ("overdue", "Overdue", 8),
                        ("completion_rate", "Rate %", 8), ("on_time_rate", "On-time %", 10),
                        ("reward_points", "Points", 7),
                    ])
                elif label == "My task-status graph":
                    p = self.service.performance(user["id"])
                    print(self.service.bar_chart([
                        ("Completed", p["completed"]), ("Pending", p["pending"]),
                        ("In Progress", p["in_progress"]), ("Overdue", p["overdue"]),
                        ("On-time", p["completed_on_time"]), ("Completed Late", p["completed_late"]),
                    ]))
                elif label == "Team completion graph":
                    rows = self.service.team_performance(user["id"])
                    print(self.service.bar_chart([(r["full_name"], r["completed"]) for r in rows]))
                elif label == "Reward comparison graph":
                    rows = self.service.team_performance(user["id"])
                    print(self.service.bar_chart([(r["full_name"], r["reward_points"]) for r in rows]))
                elif label == "Completion trend":
                    trend = self.service.completion_trend(user["id"], prompt_int("Number of days", 1, 365))
                    print(self.service.bar_chart([(r["day"], r["completed"]) for r in trend]))
                elif label == "Export CSV":
                    default = f"data/reports/performance_{datetime.now():%Y%m%d_%H%M%S}.csv"
                    destination = prompt(f"Destination [{default}]", required=False) or default
                    print(f"Report exported to {self.service.export_performance_csv(user['id'], destination)}")
            except WorkforceError as exc:
                print(f"Error: {exc}")
            pause()

    @staticmethod
    def print_performance(data: dict[str, Any]) -> None:
        print(f"\nPerformance — {data['full_name']} ({data['role']})")
        print(f"Total assigned: {data['total_assigned']} | Completed: {data['completed']} | "
              f"Pending: {data['pending']} | In progress: {data['in_progress']} | Overdue: {data['overdue']}")
        print(f"On time: {data['completed_on_time']} | Late: {data['completed_late']} | "
              f"Completion rate: {data['completion_rate']}% | On-time rate: {data['on_time_rate']}% | "
              f"Reward points: {data['reward_points']}")

    # ---------- notes ----------
    def notes_menu(self, user: dict[str, Any]) -> None:
        while True:
            choices = ["List/search notes", "Create note", "Edit or pin note", "Delete note"]
            selected = choose("Personal Notes", choices)
            if selected is None:
                return
            try:
                if selected == 0:
                    rows = self.service.list_notes(user["id"], prompt("Search (blank for all)", required=False))
                    table(rows, [
                        ("id", "ID", 5), ("pinned", "Pin", 4), ("title", "Title", 28),
                        ("description", "Description", 45), ("updated_at", "Updated", 25),
                    ])
                elif selected == 1:
                    note = self.service.create_note(
                        user["id"], prompt("Title"), prompt("Description", required=False), yes_no("Pin note?")
                    )
                    print(f"Note #{note['id']} created.")
                elif selected == 2:
                    note_id = prompt_int("Note ID", 1)
                    current = self.service.get_note(user["id"], note_id)
                    title = prompt(f"Title [{current['title']}]", required=False) or current["title"]
                    description = prompt("Description (blank keeps current)", required=False) or current["description"]
                    note = self.service.update_note(user["id"], note_id, title, description, yes_no("Pin note?", bool(current["pinned"])))
                    print(f"Note #{note['id']} updated.")
                else:
                    note_id = prompt_int("Note ID", 1)
                    if yes_no("Permanently delete this private note?"):
                        self.service.delete_note(user["id"], note_id)
                        print("Note deleted.")
            except WorkforceError as exc:
                print(f"Error: {exc}")
            pause()

    # ---------- messages ----------
    def notifications_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose("Notifications", ["List all", "List unread", "Mark as read"])
            if selected is None:
                return
            try:
                if selected in (0, 1):
                    rows = self.service.list_notifications(user["id"], unread_only=selected == 1)
                    table(rows, [
                        ("id", "ID", 5), ("is_read", "Read", 5), ("kind", "Type", 20),
                        ("message", "Message", 48), ("created_at", "Created", 25),
                    ])
                else:
                    self.service.mark_notification_read(user["id"], prompt_int("Notification ID", 1))
                    print("Notification marked as read.")
            except WorkforceError as exc:
                print(f"Error: {exc}")
            pause()

    def announcements_menu(self, user: dict[str, Any]) -> None:
        while True:
            choices = ["List announcements", "Read announcement"]
            if user["role"] == "Admin":
                choices.append("Publish announcement")
            selected = choose("Announcements", choices)
            if selected is None:
                return
            try:
                if selected == 0:
                    rows = self.service.list_announcements(user["id"])
                    table(rows, [
                        ("id", "ID", 5), ("is_read", "Read", 5), ("title", "Title", 30),
                        ("target_role", "Audience", 10), ("author_name", "Author", 20),
                    ])
                elif selected == 1:
                    announcement_id = prompt_int("Announcement ID", 1)
                    item = self.service.get_announcement(user["id"], announcement_id)
                    print(f"\n{item['title']}\nBy {item['author_name']} — {format_date(item['created_at'])}\n")
                    print(textwrap.fill(item["body"], width=78))
                    self.service.mark_announcement_read(user["id"], announcement_id)
                else:
                    target = prompt("Target role (Admin/HR/Manager/Employee, blank for all)", required=False)
                    item = self.service.create_announcement(
                        user["id"], prompt("Title"), prompt("Body"), target or None
                    )
                    print(f"Announcement #{item['id']} published.")
            except WorkforceError as exc:
                print(f"Error: {exc}")
            pause()

    def change_password(self, user: dict[str, Any]) -> None:
        old = getpass.getpass("Current password: ")
        new = getpass.getpass("New password: ")
        confirm = getpass.getpass("Confirm new password: ")
        if new != confirm:
            print("Passwords do not match.")
            pause()
            return
        self.service.change_password(user["id"], old, new)
        print("Password changed.")
        pause()

    # ---------- admin ----------
    def users_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose(
                "User & Reporting Hierarchy",
                ["List users", "Create user", "Change role/reporting supervisor", "Activate/deactivate user"],
            )
            if selected is None:
                return
            try:
                if selected == 0:
                    rows = self.service.list_users(user["id"], include_inactive=True)
                    table(rows, [
                        ("id", "ID", 5), ("username", "Username", 18), ("full_name", "Name", 24),
                        ("role", "Role", 10), ("supervisor_name", "Reports to", 24), ("active", "Active", 6),
                    ])
                elif selected == 1:
                    role = prompt("Role (Admin/HR/Manager/Employee)")
                    supervisor_id = None
                    if role != "Admin":
                        supervisors = self.service.eligible_supervisors(role)
                        table(supervisors, [("id", "ID", 5), ("full_name", "Name", 28), ("role", "Role", 10)])
                        supervisor_id = prompt_int("Supervisor ID", 1)
                    password = getpass.getpass("Temporary password (minimum 8 characters): ")
                    created = self.service.create_user(
                        user["id"], prompt("Username"), prompt("Full name"), role, password, supervisor_id
                    )
                    print(f"User #{created['id']} created.")
                elif selected == 2:
                    target_id = prompt_int("User ID", 1)
                    target = self.service.get_user(target_id)
                    role = prompt(f"Role [{target['role']}]", required=False) or target["role"]
                    supervisor_id = None
                    if role != "Admin":
                        supervisors = [
                            item for item in self.service.eligible_supervisors(role) if item["id"] != target_id
                        ]
                        table(supervisors, [("id", "ID", 5), ("full_name", "Name", 28), ("role", "Role", 10)])
                        supervisor_id = prompt_int("Supervisor ID", 1)
                    updated = self.service.update_user_role_and_supervisor(
                        user["id"], target_id, role, supervisor_id
                    )
                    print(f"{updated['full_name']} is now {updated['role']}.")
                else:
                    target_id = prompt_int("User ID", 1)
                    target = self.service.get_user(target_id)
                    active = yes_no(f"Set {target['full_name']} active?", bool(target["active"]))
                    self.service.set_user_active(user["id"], target_id, active)
                    print("Account access updated.")
            except (WorkforceError, ValueError) as exc:
                print(f"Error: {exc}")
            pause()

    def admin_menu(self, user: dict[str, Any]) -> None:
        while True:
            choices = ["Organization summary", "Configure reward points", "View audit history",
                       "Create database backup", "Validate backup", "Restore backup"]
            selected = choose("System Administration", choices)
            if selected is None:
                return
            try:
                if selected == 0:
                    summary = self.service.system_summary(user["id"])
                    print(" | ".join(f"{key.replace('_', ' ').title()}: {value}" for key, value in summary.items()))
                elif selected == 1:
                    print(f"Current on-time reward: {self.service.get_reward_points()} points")
                    self.service.set_reward_points(user["id"], prompt_int("New points", 1, 10000))
                    print("Reward rule updated. Existing transactions are unchanged.")
                elif selected == 2:
                    rows = self.service.audit_logs(user["id"], prompt_int("Maximum records", 1, 1000))
                    table(rows, [
                        ("id", "ID", 6), ("created_at", "When", 25), ("actor_name", "Actor", 20),
                        ("action", "Action", 18), ("entity_type", "Entity", 18), ("entity_id", "Entity ID", 10),
                        ("details", "Details", 38),
                    ])
                elif selected == 3:
                    default = f"data/backups/workforce_{datetime.now():%Y%m%d_%H%M%S}.db"
                    destination = prompt(f"Destination [{default}]", required=False) or default
                    print(f"Validated backup created at {self.service.create_backup(user['id'], destination)}")
                elif selected == 4:
                    valid, message = self.service.db.validate_database(prompt("Backup file"))
                    print(f"{'Valid' if valid else 'Invalid'}: {message}")
                else:
                    source = prompt("Backup file")
                    if yes_no("Restore will replace all current data. Continue?"):
                        self.service.restore_backup(user["id"], source)
                        print("Backup restored. Log out and sign in again to use the restored data.")
                        pause()
                        return
            except WorkforceError as exc:
                print(f"Error: {exc}")
            pause()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Employee's Workforce Management System")
    parser.add_argument("--database", default="data/workforce.db", help="SQLite database path")
    args = parser.parse_args(argv)
    try:
        TerminalApp(args.database).run()
    except (KeyboardInterrupt, EOFError):
        print("\nSession ended.")


if __name__ == "__main__":
    main()

