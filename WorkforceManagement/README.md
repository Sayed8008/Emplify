# Employee's Workforce Management System

An offline, terminal-based Python 3 and SQLite application implementing the SDP-II proposal. It has separate Admin, HR, Manager, and Employee portals with reporting-scope authorization.

## Run

```bash
python3 main.py
```

On the first run, the setup wizard creates the initial Admin account. The database is stored as `data/workforce.db` by default; choose another path with `python3 main.py --database path/to/file.db`.

## Project layout

| Folder | Purpose |
| --- | --- |
| `workforce/frontend/` | Terminal menus and user interaction |
| `workforce/backend/` | Business rules, authorization, security, and SQLite access |
| `tests/` | Automated CLI and service tests |
| `data/` | Live database, generated reports, and backups |

Run commands from this directory (`WorkforceManagement`). Proposal documents and their build script are in the parent directory's `docs/` and `scripts/` folders.

## Portal capabilities

- Admin: organization-wide hierarchy, user access, delegated/personal tasks, reports, reward rules, announcements, audit history, and backup/restore.
- HR: delegated tasks for authorized Managers/Employees, personal tasks, lower-scope reports, graphs, notes, and alerts.
- Manager: delegated tasks for authorized Employees, personal tasks, team reports, graphs, notes, and alerts.
- Employee: assigned task progress/completion, personal performance and rewards, notes, and alerts. Employees cannot assign tasks.

All roles can change their own password, comment on accessible tasks, read relevant announcements, and manage private notes. Self-assigned tasks are always worth zero points. The application intentionally excludes leave, attendance, payroll, and employee-record administration.

## Dates, reports, and backups

Deadlines accept `YYYY-MM-DD`, `DD-MM-YYYY`, or ISO date/time values. Dates without a time expire at 23:59:59 local time. CSV reports and database backups default to `data/reports/` and `data/backups/`; destinations can be changed in the menus. Restore validates SQLite integrity and required tables before replacing current data.

## Tests

The test suite uses temporary databases and does not affect operational data:

```bash
python3 -m unittest discover -s tests -v
```

## Known limitations

- **Overdue detection runs on every task read.** The system checks and marks overdue tasks each time `get_task()` or `list_tasks()` is called. This keeps statuses accurate without a background scheduler, but involves a small write on every read. It is an intentional trade-off for a single-organization offline deployment.
- **Single-file SQLite database.** The application is designed for one organization on one machine. Concurrent multi-user access is not supported.
- **No network layer.** Web, mobile, cloud sync, and email/SMS delivery are reserved for future development as stated in the project boundary.

