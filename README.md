# EMPlify

EMPlify is an offline workforce task management application built with Python and SQLite. Its terminal interface provides separate Admin, HR, Manager, and Employee portals, with access to tasks and reports limited by the organization's reporting hierarchy.

## What it does

- Assign and track tasks, progress, deadlines, comments, and completion history.
- View personal and team performance, charts, rewards, and CSV reports.
- Manage profiles, private notes, announcements, and notifications.
- Administer users, reward rules, audit history, and database backups.

The application runs locally for one organization. It does not provide a web interface or multi-user network access.

## Get started

Requires Python 3.10 or newer. Run these commands from the repository root:

```bash
cd WorkforceManagement
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python main.py
```

On first run, create the initial Admin account when prompted. The default database is `WorkforceManagement/data/workforce.db`; this folder is ignored by Git. To use another database, run `python main.py --database path/to/file.db` from `WorkforceManagement/`.

## Try the presentation demo

From `WorkforceManagement/`, after installing the dependencies:

```bash
python scripts/seed_demo.py
python main.py --database data/demo/emplify.db
```

Select the Admin portal and sign in as `demo.admin` with password `DemoPass123!`. Other sample accounts and reset instructions are in the [application guide](WorkforceManagement/README.md#presentation-demo). The demo database is separate from the default database.

## Run tests

From `WorkforceManagement/`:

```bash
python -m unittest discover -s tests -v
```

The tests use temporary databases. See [CONTRIBUTING.md](CONTRIBUTING.md) for the maintenance workflow.

Code files are assigned to the five team members in [Code file ownership](CODE_OWNERSHIP.md), with exactly one owner per file.

## Repository layout

| Path | Purpose |
| --- | --- |
| [`WorkforceManagement/workforce/frontend/`](WorkforceManagement/workforce/frontend/) | Terminal menus and display |
| [`WorkforceManagement/workforce/backend/`](WorkforceManagement/workforce/backend/) | Business rules, authorization, security, and SQLite storage |
| [`WorkforceManagement/tests/`](WorkforceManagement/tests/) | Automated tests |
| [`WorkforceManagement/scripts/`](WorkforceManagement/scripts/) | Presentation data generator |
| [`scripts/`](scripts/) | Optional proposal document generator; requires local proposal sources |

For portal behavior, reporting, backups, and limitations, read the [application guide](WorkforceManagement/README.md).

Academic proposals, supporting images, report templates, and viva materials stay locally under `docs/`, which is ignored by Git. They are not needed to install, run, or test the application.
