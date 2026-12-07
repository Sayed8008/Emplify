# EMPlify

An offline, terminal-based Python 3 and SQLite application implementing the SDP-II proposal. It has separate Admin, HR, Manager, and Employee portals with reporting-scope authorization.

## Run

```bash
python3 -m pip install -e .
python3 main.py
```

Interactive terminals use Rich for compact menus, readable tables, profile and task details, report metrics, and colored task states. The four existing chart choices render as proportional status, completion, and reward bars or a dated completion-trend column chart, with exact counts shown. The terminal's own background is retained. Output falls back to plain text when the terminal is not interactive, uses a limited character encoding, or has `TERM=dumb`; `NO_COLOR` is respected by Rich. Profile pictures continue to use the existing 120 × 120 pixel Warp inline-image path when supported.

When adding a profile picture, paste a normal path, a path with shell-escaped spaces (as Warp may copy it), or a quoted path. Missing files and files over 5 MB produce separate error messages.

On the first run, the setup wizard creates the initial Admin account. The database is stored as `data/workforce.db` by default; choose another path with `python3 main.py --database path/to/file.db`.

## Presentation demo

Build an isolated sample database with fictional profiles, avatar pictures, a reporting hierarchy, 50 tasks in different states, comments, announcements, notifications, notes, rewards, and populated reports:

```bash
python3 scripts/seed_demo.py
python3 main.py --database data/demo/emplify.db
```

Use the **Admin** portal with username `demo.admin` and password `DemoPass123!`. The **HR**, **Manager**, and **Employee** portals have sample users `demo.hr.mina`, `demo.manager.nadia`, and `demo.asha`, all with the same demo password. The seed command is safe to rerun: it leaves an existing demo unchanged. To rebuild the sample data, run `python3 scripts/seed_demo.py --reset`. Generated data and avatars stay under `data/demo/`; the normal `data/workforce.db` and its profiles are untouched. The demo includes `data/demo/reports/team_performance.csv` and `data/demo/reports/charts.txt`, and the Reports menu calculates live figures from the demo database. The sample password is only for presentation data.

## Project layout

| Folder | Purpose |
| --- | --- |
| `workforce/frontend/` | Terminal menus and user interaction |
| `workforce/backend/` | Business rules, authorization, security, and SQLite access |
| `tests/` | Automated CLI and service tests |
| `data/` | Live database, generated reports, and backups |

Run commands from this directory (`WorkforceManagement`). Proposal documents and their build script are in the parent directory's `docs/` and `scripts/` folders.

## Portal capabilities

After signing in, the main menu shows **Profile**, **Tasks**, **Reports**, **Inbox**, and **Notes**, plus **Admin options** for Admin users and `0` to log out. Profile shows your role, Gmail, phone, daily active hours, and an inline preview of your picture. It lets you add a PNG/JPEG picture (up to 5 MB), edit Gmail and phone, set a daily availability window in `HH:MM` format, and change your password. The original PNG/JPEG file is preserved in `data/profile_pictures/`. In a direct Warp session on Linux, Profile crops it to a square 120 × 120 pixel avatar using LANCZOS and displays it with the iTerm2 inline image protocol. Other terminal sessions show a short explanation and the saved file path. No character-art preview is used. For Admin, HR, and Manager, Tasks contains **My tasks** (assigned to you), **Assigned tasks** (assigned by you to others), and **Create tasks**. Admin also has **All tasks**, which shows every task in the system with only a Show details action. My tasks, Assigned tasks, and Admin's All tasks each offer All, Active, Overdue, and Completed filters. Employees still see those four filters directly in Tasks. After opening a category, use an ID shown in its list to show details; the assignee can also update progress or complete the task from their own task list. The details screen offers Add comment and Back. Reports groups personal and team results, charts, and CSV export. Inbox contains notifications and announcements. Admin options contains people and system tools. The Admin main menu has six actions; other menus have at most five actions, plus `0` to go back.

Task lists show both the assigner and assignee. Task IDs use the assigner's role prefix and a shared sequence starting at 101: `A101` for Admin, `M102` for Manager, and `H103` for HR when created in that order. Enter the shown code to open a task; letter case does not matter. Announcements appear in the intended recipients' notifications.

Enter `0` to leave the current screen; at the main menu it logs out, and at the portal selection it exits the app. Invalid menu choices and field values allow three attempts before returning to the menu. Usernames are case insensitive. Password prompts show one `*` for each character typed in an interactive terminal.

- Admin: organization-wide hierarchy, user access, delegated/personal tasks, reports, reward rules, announcements, audit history, and backup/restore.
- HR: delegated tasks for authorized Managers/Employees, personal tasks, lower-scope reports, graphs, notes, and alerts.
- Manager: delegated tasks for authorized Employees, personal tasks, team reports, graphs, notes, and alerts.
- Employee: assigned task progress/completion, personal performance and rewards, notes, and alerts. Employees cannot assign tasks.

All roles can change their own password, comment on accessible tasks, read relevant announcements, and manage private notes. Self-assigned tasks are always worth zero points. The application intentionally excludes leave, attendance, payroll, and employee-record administration.

## Dates, reports, and backups

Deadlines accept `YYYY-MM-DD`, `DD-MM-YYYY`, or ISO date/time values. Dates without a time expire at 23:59:59 local time. CSV reports and database backups default to `data/reports/` and `data/backups/`; destinations can be changed in the menus. Restore validates SQLite integrity and required tables before replacing current data. Database backups do not include the separate `data/profile_pictures/` files; copy that folder as well when moving or restoring an installation.

## Tests

The test suite uses temporary databases and does not affect operational data:

```bash
python3 -m unittest discover -s tests -v
```

## Known limitations

- **Overdue detection runs on every task read.** The system checks and marks overdue tasks each time `get_task()` or `list_tasks()` is called. This keeps statuses accurate without a background scheduler, but involves a small write on every read. It is an intentional trade-off for a single-organization offline deployment.
- **Single-file SQLite database.** The application is designed for one organization on one machine. Concurrent multi-user access is not supported.
- **No network layer.** Web, mobile, cloud sync, and email/SMS delivery are reserved for future development as stated in the project boundary.

