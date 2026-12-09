"""Numbered terminal interface with separate role portals."""

from __future__ import annotations

import argparse
import codecs
import getpass
import os
import sys
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from ..backend.database import Database
from ..backend.errors import WorkforceError
from ..backend.services import FINAL_STATUSES, PRIORITIES, ROLES, WorkforceService
from . import presentation as ui
from .terminal_image import render_profile_picture


class MenuBack(Exception):
    """Return to the nearest menu after cancellation or exhausted input attempts."""


def ui_message(value: str, kind: str = "info") -> None:
    if not ui.show_message(value, kind):
        print(value)


def prompt(label: str, required: bool = True, *, validation_kind: str = "warning") -> str:
    for attempt in range(3):
        value = input(f"{label}: ").strip()
        if value == "0":
            raise MenuBack
        if value or not required:
            return value
        ui_message(f"A value is required. ({2 - attempt} tries left)", validation_kind)
    ui_message("Returning to menu.", validation_kind)
    raise MenuBack


def prompt_int(label: str, minimum: int | None = None, maximum: int | None = None) -> int:
    for attempt in range(3):
        try:
            raw = input(f"{label}: ").strip()
            if raw == "0":
                raise MenuBack
            value = int(raw)
            if minimum is not None and value < minimum:
                raise ValueError
            if maximum is not None and value > maximum:
                raise ValueError
            return value
        except ValueError:
            bounds = ""
            if minimum is not None or maximum is not None:
                bounds = f" ({minimum if minimum is not None else '-infinity'} to {maximum if maximum is not None else 'infinity'})"
            ui_message(f"Enter a valid whole number{bounds}. ({2 - attempt} tries left)", "warning")
    ui_message("Returning to menu.", "warning")
    raise MenuBack


def choose(title: str, choices: list[str], back_label: str = "Back", max_choices: int = 5) -> int | None:
    if len(choices) > max_choices:
        raise ValueError(f"Menu '{title}' has more than {max_choices} actions.")
    if not ui.show_menu(title, choices, back_label):
        print(f"\n{title}")
        for index, value in enumerate(choices, 1):
            print(f"  {index}. {value}")
        print(f"  0. {back_label}")
    for attempt in range(3):
        selection = input("Choose: ").strip()
        try:
            number = int(selection)
            if number == 0:
                return None
            if 1 <= number <= len(choices):
                return number - 1
        except ValueError:
            pass
        ui_message(f"Invalid selection. ({2 - attempt} tries left)", "warning")
    ui_message("Returning to menu.", "warning")
    raise MenuBack


def yes_no(label: str, default: bool = False) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    for attempt in range(3):
        value = input(f"{label} {suffix} (0 to go back): ").strip().lower()
        if value == "0":
            raise MenuBack
        if not value:
            return default
        if value in {"y", "yes", "n", "no"}:
            return value in {"y", "yes"}
        ui_message(f"Enter y or n. ({2 - attempt} tries left)", "warning")
    ui_message("Returning to menu.", "warning")
    raise MenuBack


def prompt_password(label: str) -> str:
    value = _masked_password(label) if sys.stdin.isatty() and sys.stdout.isatty() else getpass.getpass(label)
    if value == "0":
        raise MenuBack
    return value


def _masked_password(label: str) -> str:
    """Read a password without echoing it, showing one star per typed character."""
    import termios

    descriptor = sys.stdin.fileno()
    previous = termios.tcgetattr(descriptor)
    settings = termios.tcgetattr(descriptor)
    settings[3] &= ~(termios.ECHO | termios.ICANON)
    decoder = codecs.getincrementaldecoder("utf-8")()
    characters: list[str] = []
    sys.stdout.write(label)
    sys.stdout.flush()
    try:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, settings)
        while True:
            key = os.read(descriptor, 1)
            if key in (b"\r", b"\n"):
                break
            if key in (b"", b"\x04"):
                raise EOFError
            if key in (b"\x7f", b"\x08"):
                if characters:
                    characters.pop()
                    sys.stdout.write("\b \b")
                    sys.stdout.flush()
                decoder.reset()
                continue
            if key and key[0] >= 32:
                character = decoder.decode(key)
                if character:
                    characters.append(character)
                    sys.stdout.write("*")
                    sys.stdout.flush()
    finally:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, previous)
        sys.stdout.write("\n")
        sys.stdout.flush()
    return "".join(characters)


def pause() -> None:
    input("\nPress Enter to continue...")


def shorten(value: Any, width: int = 28) -> str:
    text = "" if value is None else str(value)
    return text if len(text) <= width else text[: width - 3] + "..."


def table(rows: list[dict[str, Any]], fields: list[tuple[str, str, int]]) -> None:
    if ui.show_table(rows, fields):
        return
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
        if not ui.show_brand():
            print("=" * 62)
            print(" EMPlify")
            print("=" * 62)
        if self.service.db.is_empty():
            self.initial_setup()
            if self.service.db.is_empty():
                print("Goodbye.")
                return
        while True:
            try:
                selection = choose("Choose Portal", list(ROLES), back_label="Exit")
            except MenuBack:
                continue
            if selection is None:
                print("Goodbye.")
                return
            role = ROLES[selection]
            for attempt in range(3):
                try:
                    username = prompt("Username")
                    password = prompt_password("Password (0 to go back): ")
                    user = self.service.authenticate(username, password, role)
                    self.portal(user)
                    break
                except MenuBack:
                    break
                except WorkforceError as exc:
                    ui_message(f"Error: {exc} ({2 - attempt} tries left)", "error")

    def initial_setup(self) -> None:
        print("\nFirst-run setup: create the initial Admin account.")
        for attempt in range(3):
            try:
                username = prompt("Admin username")
                full_name = prompt("Admin full name")
                password = prompt_password("Admin password (minimum 8 characters, 0 to exit): ")
                confirmation = prompt_password("Confirm password (0 to exit): ")
                if password != confirmation:
                    ui_message(f"Passwords do not match. ({2 - attempt} tries left)", "warning")
                    continue
                self.service.bootstrap_admin(username, full_name, password)
                ui_message("Initial Admin created. The default on-time reward is 10 points.", "success")
                return
            except MenuBack:
                return
            except WorkforceError as exc:
                ui_message(f"Error: {exc} ({2 - attempt} tries left)", "error")
            except ValueError as exc:
                ui_message(f"Error: {exc} ({2 - attempt} tries left)", "error")
        ui_message("Setup stopped after three invalid attempts.", "warning")

    def portal(self, user: dict[str, Any]) -> None:
        while True:
            if not ui.show_heading(f"{user['role']} Portal — {user['full_name']}"):
                print(f"\n{user['role']} Portal — {user['full_name']}")
            choices = ["Profile", "Tasks", "Reports", "Inbox", "Notes"]
            handlers: list[Callable[[], None]] = [
                lambda: self.profile_menu(user),
                lambda: self.tasks_menu(user),
                lambda: self.reports_menu(user),
                lambda: self.inbox_menu(user),
                lambda: self.notes_menu(user),
            ]
            if user["role"] == "Admin":
                choices.append("Admin options")
                handlers.append(lambda: self.admin_tools_menu(user))
            try:
                selected = choose("Main Menu", choices, back_label="Log out", max_choices=6)
            except MenuBack:
                continue
            if selected is None:
                return
            try:
                handlers[selected]()
            except MenuBack:
                continue
            except (WorkforceError, ValueError) as exc:
                ui_message(f"Error: {exc}", "error")
                pause()

    def inbox_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose("Inbox", ["Notifications", "Announcements"])
            if selected is None:
                return
            (self.notifications_menu if selected == 0 else self.announcements_menu)(user)

    def admin_tools_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose("Admin", ["People", "System"])
            if selected is None:
                return
            (self.users_menu if selected == 0 else self.admin_menu)(user)

    def profile_menu(self, user: dict[str, Any]) -> None:
        notice: tuple[str, str] | None = None
        while True:
            profile = self.service.get_user(user["id"])
            picture = profile["profile_picture"]
            picture_path = self.service.db.path.parent / picture if picture else None
            rich_profile = ui.show_profile(profile, picture_path, notice)
            if not rich_profile:
                print(f"\nProfile — {profile['full_name']}")
                print(f"Username: {profile['username']} | Role: {profile['role']}")
                print(f"Gmail: {profile['gmail'] or '-'} | Phone: {profile['phone'] or '-'}")
                print(f"Active hours: {profile['active_hours'] or '-'}")
                if picture_path:
                    print("Picture:")
                    if not picture_path.is_file():
                        print("  Saved photo is missing.")
                    else:
                        try:
                            if not render_profile_picture(picture_path):
                                print("  Inline images are unavailable in this terminal session.")
                                print(f"  Saved photo: {picture_path}")
                        except (OSError, ValueError):
                            print("  Picture could not be displayed.")
                else:
                    print("Picture: -")
                if notice:
                    ui_message(*notice)
            notice = None
            if rich_profile:
                selected = None
                valid_choices = {str(number) for number in range(len(ui.PROFILE_ACTIONS) + 1)}
                for attempt in range(3):
                    choice = ui.profile_prompt()
                    if choice in valid_choices:
                        selected = int(choice) - 1 if choice != "0" else None
                        break
                    ui_message(f"Invalid selection. ({2 - attempt} tries left)", "error")
                else:
                    return
            else:
                selected = choose("Profile options", list(ui.PROFILE_ACTIONS), max_choices=6)
            if selected is None:
                return
            try:
                if selected == 0:
                    self.service.update_profile_picture(user["id"], prompt("PNG or JPEG file path", validation_kind="error"))
                    notice = ("Profile picture saved.", "success")
                elif selected == 1:
                    self.service.update_gmail(user["id"], prompt("Gmail (blank to clear)", required=False))
                    notice = ("Gmail updated.", "success")
                elif selected == 2:
                    self.service.update_phone(user["id"], prompt("Phone (blank to clear)", required=False))
                    notice = ("Phone updated.", "success")
                elif selected == 3:
                    start = prompt("Active from (HH:MM)", validation_kind="error")
                    end = prompt("Active until (HH:MM)", validation_kind="error")
                    self.service.update_active_hours(user["id"], start, end)
                    notice = ("Active hours updated.", "success")
                elif selected == 4:
                    self.change_password(user)
                else:
                    updated = self.service.update_full_name(
                        user["id"], prompt("New full name", validation_kind="error")
                    )
                    user["full_name"] = updated["full_name"]
                    notice = ("Name updated.", "success")
            except MenuBack:
                continue
            except WorkforceError as exc:
                notice = (f"Error: {exc}", "error")

    # ---------- tasks ----------
    def tasks_menu(self, user: dict[str, Any]) -> None:
        while True:
            employee = user["role"] == "Employee"
            if employee:
                choices = ["All", "Active", "Overdue", "Completed"]
            elif user["role"] == "Admin":
                choices = ["My tasks", "Assigned tasks", "All tasks", "Create tasks"]
            else:
                choices = ["My tasks", "Assigned tasks", "Create tasks"]
            selected = choose("Tasks", choices)
            if selected is None:
                return
            try:
                if not employee and choices[selected] == "Create tasks":
                    self.create_task_menu(user)
                elif employee:
                    self.browse_task_category(user, selected)
                else:
                    group = {"My tasks": "mine", "Assigned tasks": "assigned", "All tasks": "all"}[choices[selected]]
                    self.task_group_menu(user, group)
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")

    def task_group_menu(self, user: dict[str, Any], group: str) -> None:
        title = {"mine": "My tasks", "assigned": "Assigned tasks", "all": "All tasks"}[group]
        while True:
            selected = choose(title, ["All", "Active", "Overdue", "Completed"])
            if selected is None:
                return
            self.browse_task_category(user, selected, group)

    def create_task_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose("Create task", ["Assign task", "Personal task"])
            if selected is None:
                return
            try:
                self.create_task(user, selected == 1)
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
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
        priority_index = choose("Priority", list(PRIORITIES))
        if priority_index is None:
            raise MenuBack
        task = self.service.create_task(
            user["id"], assignee_id, prompt("Title"), prompt("Description", required=False),
            PRIORITIES[priority_index], prompt("Deadline (YYYY-MM-DD, DD-MM-YYYY, or ISO date/time)"),
        )
        ui_message(f"Task {task['task_code']} created.", "success")

    def browse_task_category(self, user: dict[str, Any], selected: int, group: str = "all") -> None:
        while True:
            rows = self.service.list_tasks(user["id"])
            if group == "mine":
                rows = [row for row in rows if row["assignee_id"] == user["id"]]
            elif group == "assigned":
                rows = [row for row in rows if row["assigner_id"] == user["id"]
                        and row["assignee_id"] != user["id"]]
            if selected == 1:
                rows = [row for row in rows if row["status"] in ("Pending", "In Progress")]
            elif selected == 2:
                rows = [row for row in rows if row["status"] == "Overdue"]
            elif selected == 3:
                rows = [row for row in rows if row["status"] in FINAL_STATUSES]
            for row in rows:
                row["deadline"] = format_date(row["deadline"])
            table(rows, [
                ("task_code", "ID", 6), ("title", "Title", 25),
                ("assigner_name", "Assigned by", 18), ("assignee_name", "Assigned to", 18),
                ("status", "Status", 14), ("progress", "%", 4), ("deadline", "Deadline", 17),
                ("reward_points", "Points", 6),
            ])
            if not rows:
                return
            actions = ["Show details"] if group == "assigned" or (group == "all" and user["role"] == "Admin") else [
                "Show details", "Update progress", "Complete task"
            ]
            action = choose("Listed tasks", actions)
            if action is None:
                return
            try:
                task_id = self.select_listed_task_id(rows)
                if actions[action] == "Show details":
                    self.view_task(user, task_id)
                elif actions[action] == "Update progress":
                    self.update_progress(user, task_id)
                    pause()
                else:
                    self.complete_task(user, task_id)
                    pause()
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
                pause()

    @staticmethod
    def select_listed_task_id(rows: list[dict[str, Any]]) -> int:
        listed_ids = {row["task_code"].upper(): row["id"] for row in rows}
        for attempt in range(3):
            value = input("Task ID from list (0 to go back): ").strip()
            if value == "0":
                raise MenuBack
            if value.upper() in listed_ids:
                return listed_ids[value.upper()]
            ui_message(f"Enter an ID shown in the list. ({2 - attempt} tries left)", "warning")
        ui_message("Returning to task list.", "warning")
        raise MenuBack

    def view_task(self, user: dict[str, Any], task_id: int) -> None:
        while True:
            self.show_task_details(user, task_id)
            action = choose("Task details", ["Add comment"])
            if action is None:
                return
            try:
                self.add_comment(user, task_id)
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
            pause()

    def show_task_details(self, user: dict[str, Any], task_id: int) -> None:
        task = self.service.get_task(user["id"], task_id)
        labels = {
            "task_code": "Task ID", "title": "Title", "description": "Description", "priority": "Priority",
            "assigner_name": "Assigned by", "assignee_name": "Assigned to", "deadline": "Deadline",
            "status": "Status", "progress": "Progress", "completed_at": "Completed",
            "reward_eligible": "Reward eligible", "reward_points": "Reward points",
        }
        display_fields: list[tuple[str, Any]] = []
        for key, label in labels.items():
            value = task.get(key)
            if key in {"deadline", "completed_at"}:
                value = format_date(value)
            if key == "reward_eligible":
                value = "Yes" if value else "No (self-assigned)"
            display_fields.append((label, value if value not in (None, "") else "-"))
        if not ui.show_fields("Task details", display_fields):
            print()
            for label, value in display_fields:
                print(f"{label:<18}: {value}")
        timeline = self.service.task_timeline(user["id"], task_id)
        if not ui.show_heading("History"):
            print("\nHistory")
        table(timeline["history"], [
            ("created_at", "When", 25), ("actor_name", "Actor", 20),
            ("action", "Action", 30), ("new_value", "Value", 24),
        ])
        if not ui.show_heading("Comments"):
            print("\nComments")
        table(timeline["comments"], [
            ("created_at", "When", 25), ("author_name", "Author", 20), ("body", "Comment", 45),
        ])

    def update_progress(self, user: dict[str, Any], task_id: int) -> None:
        task = self.service.update_task_progress(
            user["id"], task_id, prompt_int("Progress percentage", 0, 100)
        )
        ui_message(f"Task updated: {task['status']} ({task['progress']}%).", "success")

    def complete_task(self, user: dict[str, Any], task_id: int) -> None:
        task = self.service.complete_task(user["id"], task_id)
        ui_message(f"Task completed as {task['status']}; reward: {task['reward_points']} points.", "success")

    def add_comment(self, user: dict[str, Any], task_id: int) -> None:
        self.service.add_task_comment(user["id"], task_id, prompt("Comment"))
        ui_message("Comment added.", "success")

    # ---------- reports ----------
    def reports_menu(self, user: dict[str, Any]) -> None:
        while True:
            choices = ["My performance", "Charts", "Export CSV"]
            if user["role"] != "Employee":
                choices.insert(1, "Team reports")
            selected = choose("Reports", choices)
            if selected is None:
                return
            try:
                label = choices[selected]
                if label == "My performance":
                    self.print_performance(self.service.performance(user["id"]))
                elif label == "Team reports":
                    self.team_reports_menu(user)
                    continue
                elif label == "Charts":
                    self.charts_menu(user)
                    continue
                else:
                    default = f"data/reports/performance_{datetime.now():%Y%m%d_%H%M%S}.csv"
                    destination = prompt(f"Destination [{default}]", required=False) or default
                    ui_message(f"Report exported to {self.service.export_performance_csv(user['id'], destination)}", "success")
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
            pause()

    def team_reports_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose("Team reports", ["People", "Roles"])
            if selected is None:
                return
            try:
                if selected == 0:
                    rows = self.service.team_performance(user["id"])
                    table(rows, [
                        ("user_id", "ID", 5), ("full_name", "Name", 22), ("role", "Role", 10),
                        ("total_assigned", "Total", 6), ("completed", "Done", 6),
                        ("overdue", "Overdue", 8), ("completion_rate", "Rate %", 8),
                        ("reward_points", "Points", 7),
                    ])
                else:
                    rows = self.service.role_performance(user["id"])
                    table(rows, [
                        ("role", "Role", 10), ("users", "Users", 6), ("total_assigned", "Total", 6),
                        ("completed", "Done", 6), ("overdue", "Overdue", 8),
                        ("completion_rate", "Rate %", 8), ("on_time_rate", "On-time %", 10),
                        ("reward_points", "Points", 7),
                    ])
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
            pause()

    def charts_menu(self, user: dict[str, Any]) -> None:
        while True:
            choices = ["My tasks", "Completion trend"]
            if user["role"] != "Employee":
                choices = ["My tasks", "Team completed", "Team rewards", "Completion trend"]
            selected = choose("Charts", choices)
            if selected is None:
                return
            try:
                label = choices[selected]
                if label == "My tasks":
                    p = self.service.performance(user["id"])
                    if not ui.show_task_chart(p):
                        print(self.service.bar_chart([
                            ("Completed", p["completed"]), ("Pending", p["pending"]),
                            ("In Progress", p["in_progress"]), ("Overdue", p["overdue"]),
                            ("On-time", p["completed_on_time"]), ("Completed Late", p["completed_late"]),
                        ]))
                elif label == "Team completed":
                    rows = self.service.team_performance(user["id"])
                    items = [(r["full_name"], r["completed"]) for r in rows]
                    if not ui.show_horizontal_chart("Team completed", items):
                        print(self.service.bar_chart(items))
                elif label == "Team rewards":
                    rows = self.service.team_performance(user["id"])
                    items = [(r["full_name"], r["reward_points"]) for r in rows]
                    if not ui.show_horizontal_chart("Team rewards", items, unit="points"):
                        print(self.service.bar_chart(items))
                else:
                    trend = self.service.completion_trend(user["id"], prompt_int("Number of days", 1, 365))
                    if not ui.show_trend_chart(trend):
                        print(self.service.bar_chart([(r["day"], r["completed"]) for r in trend]))
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
            pause()

    @staticmethod
    def print_performance(data: dict[str, Any]) -> None:
        if ui.show_performance(data):
            return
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
                    ui_message(f"Note #{note['id']} created.", "success")
                elif selected == 2:
                    note_id = prompt_int("Note ID", 1)
                    current = self.service.get_note(user["id"], note_id)
                    title = prompt(f"Title [{current['title']}]", required=False) or current["title"]
                    description = prompt("Description (blank keeps current)", required=False) or current["description"]
                    note = self.service.update_note(user["id"], note_id, title, description, yes_no("Pin note?", bool(current["pinned"])))
                    ui_message(f"Note #{note['id']} updated.", "success")
                else:
                    note_id = prompt_int("Note ID", 1)
                    if yes_no("Permanently delete this private note?"):
                        self.service.delete_note(user["id"], note_id)
                        ui_message("Note deleted.", "success")
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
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
                    ui_message("Notification marked as read.", "success")
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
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
                    if not ui.show_fields(item["title"], [
                        ("By", f"{item['author_name']} — {format_date(item['created_at'])}"),
                        ("Body", item["body"]),
                    ]):
                        print(f"\n{item['title']}\nBy {item['author_name']} — {format_date(item['created_at'])}\n")
                        print(textwrap.fill(item["body"], width=78))
                    self.service.mark_announcement_read(user["id"], announcement_id)
                else:
                    target = prompt("Target role (Admin/HR/Manager/Employee, blank for all)", required=False)
                    item = self.service.create_announcement(
                        user["id"], prompt("Title"), prompt("Body"), target or None
                    )
                    ui_message(f"Announcement #{item['id']} published.", "success")
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
            pause()

    def change_password(self, user: dict[str, Any]) -> None:
        old = prompt_password("Current password (0 to go back): ")
        new = prompt_password("New password (0 to go back): ")
        confirm = prompt_password("Confirm new password (0 to go back): ")
        if new != confirm:
            ui_message("Passwords do not match.", "error")
            pause()
            return
        self.service.change_password(user["id"], old, new)
        ui_message("Password changed.", "success")
        pause()

    # ---------- admin ----------
    def users_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose(
                "People",
                ["List people", "Add person", "Change role or manager", "Enable/disable account"],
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
                    username = prompt("Username")
                    self.service.validate_username_available(username)
                    full_name = prompt("Full name")
                    password = prompt_password("Temporary password (minimum 8 characters, 0 to go back): ")
                    created = self.service.create_user(
                        user["id"], username, full_name, role, password, supervisor_id
                    )
                    ui_message(f"User #{created['id']} created.", "success")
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
                    ui_message(f"{updated['full_name']} is now {updated['role']}.", "success")
                else:
                    target_id = prompt_int("User ID", 1)
                    target = self.service.get_user(target_id)
                    active = yes_no(f"Set {target['full_name']} active?", bool(target["active"]))
                    self.service.set_user_active(user["id"], target_id, active)
                    ui_message("Account access updated.", "success")
            except MenuBack:
                continue
            except (WorkforceError, ValueError) as exc:
                ui_message(f"Error: {exc}", "error")
            pause()

    def admin_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose("System", ["Overview", "Reward points", "Audit history", "Backups"])
            if selected is None:
                return
            try:
                if selected == 0:
                    summary = self.service.system_summary(user["id"])
                    if not ui.show_fields("Overview", [
                        (key.replace("_", " ").title(), value) for key, value in summary.items()
                    ]):
                        print(" | ".join(f"{key.replace('_', ' ').title()}: {value}" for key, value in summary.items()))
                elif selected == 1:
                    print(f"Current on-time reward: {self.service.get_reward_points()} points")
                    self.service.set_reward_points(user["id"], prompt_int("New points", 1, 10000))
                    ui_message("Reward rule updated. Existing transactions are unchanged.", "success")
                elif selected == 2:
                    rows = self.service.audit_logs(user["id"], prompt_int("Maximum records", 1, 1000))
                    table(rows, [
                        ("id", "ID", 6), ("created_at", "When", 25), ("actor_name", "Actor", 20),
                        ("action", "Action", 18), ("entity_type", "Entity", 18), ("entity_id", "Entity ID", 10),
                        ("details", "Details", 38),
                    ])
                else:
                    self.backups_menu(user)
                    continue
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
            pause()

    def backups_menu(self, user: dict[str, Any]) -> None:
        while True:
            selected = choose("Backups", ["Create", "Validate", "Restore"])
            if selected is None:
                return
            try:
                if selected == 0:
                    default = f"data/backups/workforce_{datetime.now():%Y%m%d_%H%M%S}.db"
                    destination = prompt(f"Destination [{default}]", required=False) or default
                    ui_message(f"Validated backup created at {self.service.create_backup(user['id'], destination)}", "success")
                elif selected == 1:
                    valid, message = self.service.db.validate_database(prompt("Backup file"))
                    print(f"{'Valid' if valid else 'Invalid'}: {message}")
                else:
                    source = prompt("Backup file")
                    if yes_no("Restore will replace all current data. Continue?"):
                        self.service.restore_backup(user["id"], source)
                        ui_message("Backup restored. Log out and sign in again to use the restored data.", "success")
                        pause()
                        return
            except MenuBack:
                continue
            except WorkforceError as exc:
                ui_message(f"Error: {exc}", "error")
            pause()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="EMPlify")
    parser.add_argument("--database", default="data/workforce.db", help="SQLite database path")
    args = parser.parse_args(argv)
    try:
        TerminalApp(args.database).run()
    except (KeyboardInterrupt, EOFError):
        print("\nSession ended.")


if __name__ == "__main__":
    main()

