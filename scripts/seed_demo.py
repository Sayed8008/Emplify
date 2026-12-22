"""Build an isolated, repeatable EMPlify presentation database."""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import Database
from backend.services import WorkforceService  # noqa: E402


DEFAULT_DATABASE = PROJECT_ROOT / "data" / "demo" / "emplify.db"
DEMO_PASSWORD = "DemoPass123!"
SEED_MARKER = "demo_seed_version"
SEED_VERSION = "1"

# All people and contact details in this seed are fictional.
PEOPLE = (
    ("demo.admin", "Avery Rahman", "Admin", None),
    ("demo.hr.mina", "Mina Chowdhury", "HR", "demo.admin"),
    ("demo.hr.rayan", "Rayan Karim", "HR", "demo.admin"),
    ("demo.manager.nadia", "Nadia Islam", "Manager", "demo.hr.mina"),
    ("demo.manager.tariq", "Tariq Hasan", "Manager", "demo.hr.mina"),
    ("demo.manager.samira", "Samira Hossain", "Manager", "demo.hr.rayan"),
    ("demo.asha", "Asha Ahmed", "Employee", "demo.manager.nadia"),
    ("demo.farhan", "Farhan Ali", "Employee", "demo.manager.nadia"),
    ("demo.riya", "Riya Das", "Employee", "demo.manager.nadia"),
    ("demo.nafisa", "Nafisa Akter", "Employee", "demo.manager.tariq"),
    ("demo.imran", "Imran Mahmud", "Employee", "demo.manager.tariq"),
    ("demo.zara", "Zara Khan", "Employee", "demo.manager.tariq"),
    ("demo.mehdi", "Mehdi Hossain", "Employee", "demo.manager.samira"),
    ("demo.tasnim", "Tasnim Sultana", "Employee", "demo.manager.samira"),
    ("demo.arif", "Arif Ahmed", "Employee", "demo.manager.samira"),
)

PALETTE = (
    (35, 85, 137), (116, 73, 145), (29, 120, 111),
    (168, 87, 65), (62, 96, 150), (123, 95, 43),
)


def make_avatar(path: Path, name: str, color: tuple[int, int, int]) -> None:
    """Create a clean 512-pixel monogram original for the inline avatar renderer."""
    image = Image.new("RGB", (512, 512))
    draw = ImageDraw.Draw(image)
    for y in range(512):
        shade = tuple(min(255, channel + y // 17) for channel in color)
        draw.line((0, y, 512, y), fill=shade)
    draw.ellipse((62, 62, 450, 450), outline=(240, 245, 250), width=8)
    initials = "".join(part[0] for part in name.split()[:2]).upper()
    font_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    font = ImageFont.truetype(str(font_path), 174) if font_path.is_file() else ImageFont.load_default()
    draw.text((256, 253), initials, font=font, anchor="mm", fill="white")
    image.save(path, format="PNG", optimize=True)


def seed_profiles(service: WorkforceService) -> dict[str, dict]:
    users: dict[str, dict] = {}
    with tempfile.TemporaryDirectory() as temporary:
        avatar_path = Path(temporary) / "avatar.png"
        for index, (username, name, role, supervisor) in enumerate(PEOPLE):
            if role == "Admin":
                user = service.bootstrap_admin(username, name, DEMO_PASSWORD)
            else:
                user = service.create_user(
                    users["demo.admin"]["id"], username, name, role, DEMO_PASSWORD,
                    users[supervisor]["id"],
                )
            users[username] = user
            service.update_gmail(user["id"], f"{username.replace('demo.', '').replace('.', '')}@gmail.com")
            service.update_phone(user["id"], f"+8801700{index + 100000:06d}")
            service.update_active_hours(user["id"], "09:00", "17:30" if role == "Employee" else "18:00")
            make_avatar(avatar_path, name, PALETTE[index % len(PALETTE)])
            service.update_profile_picture(user["id"], avatar_path)
    return users


def set_task_dates(service: WorkforceService, task_id: int, completed: datetime,
                   deadline: datetime, created: datetime) -> None:
    with service.db.transaction() as connection:
        connection.execute(
            "UPDATE tasks SET created_at = ?, updated_at = ?, completed_at = ?, deadline = ? WHERE id = ?",
            (created.isoformat(timespec="seconds"), completed.isoformat(timespec="seconds"),
             completed.isoformat(timespec="seconds"), deadline.isoformat(timespec="seconds"), task_id),
        )
        connection.execute(
            """UPDATE task_history SET created_at = CASE WHEN action = 'Created' THEN ? ELSE ? END
               WHERE task_id = ?""",
            (created.isoformat(timespec="seconds"), completed.isoformat(timespec="seconds"), task_id),
        )
        connection.execute(
            "UPDATE reward_transactions SET created_at = ? WHERE task_id = ?",
            (completed.isoformat(timespec="seconds"), task_id),
        )


def add_task(service: WorkforceService, assigner: dict, assignee: dict, title: str,
             description: str, priority: str, state: str, offset: int = 0) -> dict:
    now = datetime.now().astimezone()
    task = service.create_task(
        assigner["id"], assignee["id"], title, description, priority,
        (now + timedelta(days=offset + 8)).isoformat(timespec="seconds"),
    )
    task_id = task["id"]
    if state == "completed":
        service.complete_task(assignee["id"], task_id)
        completed = now - timedelta(days=offset)
        set_task_dates(service, task_id, completed, completed + timedelta(days=1),
                       completed - timedelta(days=2))
    elif state == "late":
        with service.db.transaction() as connection:
            connection.execute("UPDATE tasks SET deadline = ? WHERE id = ?",
                               ((now - timedelta(days=1)).isoformat(timespec="seconds"), task_id))
        service.complete_task(assignee["id"], task_id)
        completed = now
        set_task_dates(service, task_id, completed, completed - timedelta(days=1),
                       completed - timedelta(days=4))
    elif state == "progress":
        service.update_task_progress(assignee["id"], task_id, 25 + (task_id % 3) * 20)
    elif state == "overdue":
        with service.db.transaction() as connection:
            connection.execute("UPDATE tasks SET deadline = ? WHERE id = ?",
                               ((now - timedelta(days=1 + offset)).isoformat(timespec="seconds"), task_id))
    return task


def seed_tasks(service: WorkforceService, users: dict[str, dict]) -> int:
    admin = users["demo.admin"]
    employees = [item for item in PEOPLE if item[2] == "Employee"]
    task_count = 0
    for index, (username, name, _, supervisor_name) in enumerate(employees):
        employee = users[username]
        manager = users[supervisor_name]
        hr_name = "demo.hr.rayan" if supervisor_name == "demo.manager.samira" else "demo.hr.mina"
        hr = users[hr_name]
        first_name = name.split()[0]
        specifications = (
            (manager, f"Review {first_name}'s weekly deliverables", "Confirm work completed and record outcomes.",
             "Medium", "completed", index % 7),
            (manager, f"Prepare {first_name}'s project update", "Summarize milestones, blockers, and next steps.",
             "High", "progress", 0),
            (hr, f"Complete {first_name}'s onboarding checklist", "Check required documents and training status.",
             "Low", "pending", 0),
            (admin, f"Resolve {first_name}'s outstanding request", "Review the outstanding item and attach a clear resolution.",
             "High", "overdue", index % 3),
        )
        for assigner, title, description, priority, state, offset in specifications:
            task = add_task(service, assigner, employee, title, description, priority, state, offset)
            task_count += 1
            if state in ("completed", "progress"):
                service.add_task_comment(employee["id"], task["id"],
                                         "Update added for review." if state == "progress" else "Completed and ready for review.")
    for index, manager_name in enumerate(("demo.manager.nadia", "demo.manager.tariq", "demo.manager.samira")):
        manager = users[manager_name]
        hr = users["demo.hr.rayan" if index == 2 else "demo.hr.mina"]
        add_task(service, hr, manager, "Submit monthly team summary", "Share team progress and risks.",
                 "High", "completed", index + 1)
        add_task(service, manager, manager, "Plan next sprint", "Prepare priorities and capacity for the team.",
                 "Medium", "progress")
        add_task(service, hr, manager, "Close delayed approval", "Record the final decision and owner.",
                 "Medium", "late")
        task_count += 3
    for hr_name in ("demo.hr.mina", "demo.hr.rayan"):
        hr = users[hr_name]
        add_task(service, admin, hr, "Publish workforce review", "Summarize staffing, engagement, and follow-ups.",
                 "High", "completed", 4)
        add_task(service, hr, hr, "Prepare quarterly people plan", "Draft goals and hiring priorities.",
                 "Medium", "pending")
        task_count += 2
    add_task(service, admin, admin, "Review organization dashboard", "Check delivery trends and upcoming priorities.",
             "Low", "progress")
    task_count += 1
    service.refresh_overdue_tasks()
    return task_count


def seed_activity(service: WorkforceService, users: dict[str, dict]) -> None:
    admin_id = users["demo.admin"]["id"]
    announcements = (
        ("Welcome to EMPlify", "Explore your profile, tasks, notifications, and reports.", None),
        ("Quarterly planning starts Monday", "Managers should confirm team priorities and delivery dates.", "Manager"),
        ("Employee development week", "Please review your learning goals with your manager.", "Employee"),
        ("HR policy review", "Please check the draft policy updates before Friday.", "HR"),
    )
    for title, body, role in announcements:
        service.create_announcement(admin_id, title, body, role)
    for index, user in enumerate(users.values()):
        service.create_note(user["id"], "This week's focus", "Review priorities and follow up on open tasks.", True)
        if index % 3 == 0:
            service.create_note(user["id"], "Meeting notes", "Discuss progress, blockers, and next actions.")
        if index % 2 == 0:
            items = service.list_announcements(user["id"])
            if items:
                service.mark_announcement_read(user["id"], items[-1]["id"])
        with service.db.transaction() as connection:
            connection.execute(
                """UPDATE notifications SET is_read = 1 WHERE user_id = ? AND id NOT IN
                   (SELECT id FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 3)""",
                (user["id"], user["id"]),
            )


def write_reports(service: WorkforceService, admin_id: int, database: Path) -> None:
    reports = database.parent / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    service.export_performance_csv(admin_id, reports / "team_performance.csv")
    team = service.team_performance(admin_id)
    trend = service.completion_trend(admin_id, 7)
    charts = (
        "TEAM COMPLETIONS\n" + service.bar_chart([(row["full_name"], row["completed"]) for row in team])
        + "\n\nTEAM REWARD POINTS\n"
        + service.bar_chart([(row["full_name"], row["reward_points"]) for row in team])
        + "\n\nLAST 7 DAYS\n"
        + service.bar_chart([(row["day"], row["completed"]) for row in trend]) + "\n"
    )
    (reports / "charts.txt").write_text(charts, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE,
                        help="Demo database path (default: data/demo/emplify.db)")
    parser.add_argument("--reset", action="store_true", help="Rebuild an existing marked demo database")
    args = parser.parse_args()
    database = args.database.resolve()
    service = WorkforceService(Database(database))
    with service.db.connect() as connection:
        marker = connection.execute("SELECT value FROM system_settings WHERE key = ?", (SEED_MARKER,)).fetchone()
        existing_users = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_users and not marker:
        parser.error(f"Refusing to seed an existing non-demo database: {database}")
    if marker and not args.reset:
        if marker["value"] != SEED_VERSION:
            parser.error(f"Demo seed is incomplete or outdated at {database}; use --reset to rebuild it")
        print(f"Demo already exists at {database}. Use --reset to rebuild it.")
        return
    if args.reset and marker:
        database.unlink()
        if database == DEFAULT_DATABASE:
            shutil.rmtree(database.parent / "profile_pictures", ignore_errors=True)
        service = WorkforceService(Database(database))
    elif args.reset and existing_users:
        parser.error("Only a marked demo database can be reset.")
    with service.db.transaction() as connection:
        connection.execute("INSERT OR REPLACE INTO system_settings(key, value, updated_at) VALUES (?, ?, ?)",
                           (SEED_MARKER, "in_progress", datetime.now().astimezone().isoformat()))
    users = seed_profiles(service)
    service.set_reward_points(users["demo.admin"]["id"], 25)
    count = seed_tasks(service, users)
    seed_activity(service, users)
    write_reports(service, users["demo.admin"]["id"], database)
    with service.db.transaction() as connection:
        connection.execute("UPDATE system_settings SET value = ? WHERE key = ?", (SEED_VERSION, SEED_MARKER))
    print(f"Demo ready: {len(users)} profiles, {count} tasks at {database}")
    print(f"Login: demo.admin / {DEMO_PASSWORD} (Admin portal)")
    print(f"Other roles: demo.hr.mina, demo.manager.nadia, demo.asha (same password)")
    print(f"Run: python3 main.py --database {database}")


if __name__ == "__main__":
    main()
