# EMPlify application guide

EMPlify is an offline Python 3.10+ and SQLite terminal application with Admin, HR, Manager, and Employee portals. This guide covers daily use and local data. For an overview of the whole repository, start with the [project README](../README.md).

## Install and run

Run commands in this directory (`WorkforceManagement/`):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python main.py
```

The first run prompts you to create an Admin account. The database defaults to `data/workforce.db`; choose another path with `python main.py --database path/to/file.db`. Once installed, the `emplify` command is also available and accepts the same `--database` option.

The terminal uses Rich for menus, tables, and charts when supported. Noninteractive terminals, limited encodings, and `TERM=dumb` fall back to plain text. `NO_COLOR` is respected. Profile pictures can appear inline in a supported Warp session on Linux.

## Presentation demo

Create a separate database with fictional users, a reporting hierarchy, 50 tasks, comments, announcements, notifications, notes, rewards, and reports:

```bash
python scripts/seed_demo.py
python main.py --database data/demo/emplify.db
```

| Portal | Username | Password |
| --- | --- | --- |
| Admin | `demo.admin` | `DemoPass123!` |
| HR | `demo.hr.mina` | `DemoPass123!` |
| Manager | `demo.manager.nadia` | `DemoPass123!` |
| Employee | `demo.asha` | `DemoPass123!` |

The seed command leaves an existing demo untouched. Run `python scripts/seed_demo.py --reset` to rebuild it. All generated demo data, including avatars and sample exports, stays in `data/demo/`. The normal `data/workforce.db` is unaffected. The sample password is only for presentation data.

## Using the portals

After signing in, the main menu provides **Profile**, **Tasks**, **Reports**, **Inbox**, and **Notes**. Admin users also have **Admin options**. Enter `0` to return to the previous menu, log out from the main menu, or exit from portal selection. Invalid menu choices and field values allow three attempts before returning to the menu. Usernames are case insensitive.

| Role | Access |
| --- | --- |
| Admin | Organization-wide user and hierarchy management, tasks, reports, reward rules, announcements, audit history, and backup/restore |
| HR | Authorized lower-scope task assignment and reports, plus personal tasks |
| Manager | Authorized employee task assignment and team reports, plus personal tasks |
| Employee | Assigned task progress and completion, personal performance and rewards |

All roles can change their own password, comment on accessible tasks, manage private notes, and read relevant announcements. Employees cannot assign tasks. Self-assigned tasks earn zero reward points. The application does not include leave, attendance, payroll, or employee-record administration.

### Tasks and reports

Admin, HR, and Manager users can view **My tasks**, **Assigned tasks**, and **Create tasks**. Admin also has a read-only **All tasks** list. Employees see task filters directly. Lists support All, Active, Overdue, and Completed filters. Open a task by its displayed code to see details and comments; assignees can update progress or complete it from their own list.

Task codes use the assigner's role prefix and a shared sequence starting at 101, such as `A101`, `M102`, and `H103`. Codes are case insensitive. Deadlines accept `YYYY-MM-DD`, `DD-MM-YYYY`, or ISO date/time values. A date without a time expires at 23:59:59 local time.

Reports include personal and authorized team results, charts, and CSV export. The charts show exact counts alongside status, completion, reward, or dated trend bars. Announcements create notifications for their intended recipients.

### Profiles and local files

Profile settings include full name, Gmail, phone, daily active hours, password, and a PNG/JPEG picture up to 5 MB. Enter a normal file path, a quoted path, or a path with shell-escaped spaces. The original image is kept under `data/profile_pictures/`. On supported Warp terminals on Linux, it is shown as a 120 × 120 pixel inline avatar; elsewhere the app displays the saved path.

CSV exports default to `data/reports/` and database backups to `data/backups/`; both destinations can be changed in the menus. Restore checks SQLite integrity and required tables before replacing the current database. Backups do not contain the separate `data/profile_pictures/` files, so copy that folder when transferring an installation.

## Project layout

| Path | Purpose |
| --- | --- |
| `workforce/frontend/` | Terminal interaction and presentation |
| `workforce/backend/` | Business rules, permissions, password security, and SQLite access |
| `tests/` | Automated CLI and service tests |
| `scripts/seed_demo.py` | Isolated presentation data generator |
| `data/` | Local databases, images, reports, and backups; ignored by Git |

Academic documents stay in the ignored local `docs/` directory at the repository root. The optional proposal generator lives in [`scripts/`](../scripts/) and requires those local sources. Neither is needed to run the application.

## Tests

The test suite uses temporary databases and does not change operational data:

```bash
python -m unittest discover -s tests -v
```

## Limitations

- Overdue detection runs when a task is read, including a small write during `get_task()` or `list_tasks()`. There is no background scheduler.
- The single-file SQLite database is intended for one organization on one machine; concurrent multi-user access is unsupported.
- There is no network layer, web or mobile client, cloud sync, or email/SMS delivery.
