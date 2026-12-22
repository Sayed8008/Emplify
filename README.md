# EMPlify

**Offline workforce task management with role-based access and performance reporting.**

EMPlify is a Python and SQLite terminal application developed as a university Software Development Project II (SDP-II). It brings task assignment, progress tracking, deadline management, and performance reporting into a single local application for an organization's Admin, HR, Manager, and Employee users.

## Academic context

| Item | Details |
| --- | --- |
| University | Bangladesh University of Business and Technology (BUBT) |
| Department | Computer Science and Engineering |
| Course | Software Development Project II (SDP-II) |
| Semester | Fall 2026 |
| Supervisor | Ali Azgar, Assistant Professor, Department of CSE |

## Project objectives

- Replace scattered task records with a consistent assignment and tracking workflow.
- Control access through user roles and organizational reporting relationships.
- Preserve task progress, comments, and activity history for accountability.
- Calculate performance metrics and reward eligible on-time completions.
- Apply modular design, relational data modeling, input validation, and automated testing.

## Features

| Area | Implemented capabilities |
| --- | --- |
| Accounts and access | Role-specific login, reporting hierarchy, account activation, and password changes |
| Task management | Assignment, priorities, deadlines, progress updates, status filters, comments, and history |
| Performance | Personal and authorized team reports, completion metrics, terminal charts, and CSV export |
| Rewards | Configurable points for eligible delegated tasks completed on time; self-assigned tasks earn no points |
| Profiles | Full name, Gmail, phone, active hours, and PNG/JPEG profile pictures |
| Communication | Role-targeted announcements, in-app notifications, and private notes |
| Administration | User and hierarchy management, audit history, reward settings, and database backup/restore |

### User roles

| Role | Access |
| --- | --- |
| Admin | Organization-wide administration, user and hierarchy management, tasks, reports, audit history, and backups |
| HR | Task assignment and performance reporting within authorized lower-role reporting scope, plus personal tasks |
| Manager | Task assignment and team reporting within authorized employee reporting scope, plus personal tasks |
| Employee | Assigned task progress and completion, personal performance, and reward history |

All roles can manage their own profiles and private notes, comment on accessible tasks, and read relevant announcements. Employees cannot assign tasks. Only a task's assignee can update its progress or complete it. The backend enforces access rules independently of menu visibility.

## Technology stack

| Component | Technology |
| --- | --- |
| Language | Python 3.10 or newer |
| Database | SQLite through Python's `sqlite3` module |
| Terminal presentation | Rich |
| Image processing | Pillow |
| Password storage | PBKDF2-HMAC-SHA256 with per-password random salts |
| Automated testing | Python `unittest` and `unittest.mock` |
| Packaging | `pyproject.toml` with setuptools |

## Architecture

The project separates terminal interaction, business rules, and persistence into top-level packages.

```text
main.py
   |
   v
frontend/  ----->  backend/  ----->  database/  ----->  SQLite
menus and         validation,      schema,
display           permissions,     connections,
                  workflows        transactions
```

The frontend collects input and displays results. The backend validates actions, checks permissions, and coordinates business operations. The database layer manages SQLite connections, schema initialization, transactions, and backup primitives. Related writes, such as task completion and reward creation, are grouped in transactions.

### Repository structure

```text
Emplify/
├── main.py                  # Application entry point
├── pyproject.toml           # Dependencies and package configuration
├── README.md
├── .gitignore
├── frontend/
│   ├── __init__.py
│   ├── cli.py               # Menus, input, and user workflows
│   ├── presentation.py      # Rich panels, tables, and charts
│   └── terminal_image.py    # Supported inline profile images
├── backend/
│   ├── __init__.py
│   ├── services.py          # Business rules and authorization
│   ├── security.py          # Password hashing and verification
│   └── errors.py            # Application exceptions
├── database/
│   ├── __init__.py
│   └── connection.py        # Schema, transactions, and backups
├── scripts/
│   └── seed_demo.py         # Isolated presentation dataset
└── tests/
    ├── __init__.py
    ├── test_cli.py
    ├── test_demo_seed.py
    ├── test_presentation.py
    └── test_workforce.py
```

Local application data is generated under `data/` and ignored by Git. Academic documents, supporting images, and viva materials remain locally under the ignored `docs/` directory; they are not required to run the application.

## Getting started

### Prerequisites

- Python 3.10 or newer with `pip` and virtual environment support.
- Git to clone the repository.
- A terminal. A UTF-8 interactive terminal provides the best presentation; plain text output is available for limited terminals.

### Installation

```bash
git clone https://github.com/Sayed8008/Emplify.git
cd Emplify
python3 -m venv .venv
```

Activate the virtual environment:

```bash
# Linux / macOS
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the application and start it from the repository root:

```bash
python -m pip install -e .
python main.py
```

On systems where Python is available as `python` rather than `python3`, use `python -m venv .venv` when creating the environment.

The first run prompts you to create the initial Admin account. There are no default credentials for the normal application database. After installation, `emplify` is also available as a command.

### Database selection

The default database is `data/workforce.db`, relative to the working directory. Run commands from the repository root to use the same location consistently.

```bash
python main.py --database path/to/workforce.db
```

### Basic workflow

1. Create the initial Admin account, then sign in through the Admin portal.
2. Create user accounts and configure their roles and reporting relationships.
3. Sign in as an authorized supervisor and assign a task with a priority and deadline.
4. Sign in as the assignee to update progress, add comments, and complete the task.
5. Review task history, performance reports, notifications, and eligible reward points.

Enter `0` to go back, cancel a field, log out, or exit, depending on the current screen. Invalid menu choices and field values allow three attempts in the documented input flows. Usernames are case insensitive.

## Presentation demo

A separate fictional dataset supports project demonstrations without changing the normal application database. It includes 15 profiles, 50 tasks, a reporting hierarchy, comments, announcements, notes, rewards, avatars, and sample reports.

```bash
python scripts/seed_demo.py
python main.py --database data/demo/emplify.db
```

Select the matching portal and use one of these demo accounts:

| Portal | Username | Password |
| --- | --- | --- |
| Admin | `demo.admin` | `DemoPass123!` |
| HR | `demo.hr.mina` | `DemoPass123!` |
| Manager | `demo.manager.nadia` | `DemoPass123!` |
| Employee | `demo.asha` | `DemoPass123!` |

These credentials are for fictional demonstration accounts only. The normal application defaults to 10 points per eligible on-time completion; the demo configures 25 points.

Running the seed again preserves an existing completed demo. To discard demo changes and rebuild its dataset:

```bash
python scripts/seed_demo.py --reset
```

The default seed writes under `data/demo/` and leaves `data/workforce.db` unchanged.

## Data, reports, and backups

| Default location | Contents |
| --- | --- |
| `data/workforce.db` | Normal application database |
| `data/demo/` | Separate demo database, avatars, and generated reports |
| `data/profile_pictures/` | Profile images for the default database |
| `data/reports/` | CSV exports |
| `data/backups/` | SQLite backups |

Export and backup destinations can be changed in the menus. Profile pictures accept PNG or JPEG files up to 5 MB. Supported direct Warp sessions on Linux display an inline avatar; other terminals display the saved image path.

Database restore validates SQLite integrity and required tables before copying the backup into the current database. Database backups do not include separately stored profile images; preserve the adjacent `profile_pictures/` folder when transferring an installation.

## Testing

Run the complete test suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

Run a focused suite when working on a particular area:

```bash
python -m unittest tests.test_cli -v
python -m unittest tests.test_presentation -v
python -m unittest tests.test_workforce -v
python -m unittest tests.test_demo_seed -v
```

Tests use temporary databases and cover terminal workflows, permissions, task lifecycle, rewards, profiles, reports, backup/restore, rendering, and repeatable demo generation.

## Scope and limitations

- Intended for one organization on one machine; concurrent multi-user access is unsupported.
- Overdue detection runs during relevant service operations, including task reads. There is no background scheduler.
- Notifications are in-app; email and SMS delivery are not implemented.
- No web/mobile interface, network service, or cloud synchronization.
- Attendance, leave, payroll, recruitment, and full employee-record administration are outside the project scope.

## Team contributions

The table records the team's assigned responsibilities and current code ownership.

| Team member | Student ID | Assigned responsibilities | Assigned files |
| --- | --- | --- | --- |
| Md. Abu Sayed | 20255103162 | Business rules, authorization, password handling, and application errors | `backend/services.py`<br>`backend/security.py`<br>`backend/errors.py`<br>`backend/__init__.py` |
| Inteshar Al Islam | 20255103168 | CLI regression tests, demo verification, and terminal image rendering | `tests/test_cli.py`<br>`tests/test_demo_seed.py`<br>`frontend/terminal_image.py`<br>`tests/__init__.py` |
| Md. Shaharia Islam | 20255103200 | Application startup and terminal interaction | `main.py`<br>`frontend/cli.py`<br>`frontend/__init__.py` |
| Md. Muztahid Hossain Abir | 20255103177 | Demo dataset, Rich presentation, and presentation tests | `scripts/seed_demo.py`<br>`frontend/presentation.py`<br>`tests/test_presentation.py` |
| Majarul Islam Biplob | 20255103174 | SQLite schema and persistence, transactions, backups, and backend tests | `database/connection.py`<br>`database/__init__.py`<br>`tests/test_workforce.py` |
