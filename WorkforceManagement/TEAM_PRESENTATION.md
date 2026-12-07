# EMPlify Viva Prep — Five Member Guide

Replace **Member 1–5** with your names. Each person should be able to explain their feature in their own words, point to the relevant code, and run the demo without reading a script.

## Member 1 — Access control, hierarchy, and administration

**Study these files:** `workforce/backend/services.py`, `workforce/backend/database.py`, `workforce/backend/security.py`, `workforce/frontend/cli.py`.

**Understand before the viva:**

- The four roles: Admin, HR, Manager, and Employee, and how reporting relationships determine who can oversee or assign work to whom.
- How `_can_oversee`, `_is_descendant`, and `_require_task_access` enforce access in the service layer. The CLI hides options, but the backend checks permission too.
- How accounts are created, roles or supervisors changed, and accounts enabled or disabled.
- What audit logs record, and how database backup validation and restore work.
- How password hashes are stored and verified; passwords are not kept as plain text.

**Rehearse:** sign in as Admin, show the people list and hierarchy, explain why an Employee cannot administer accounts, then show reward settings, audit history, and a backup operation. If time is short, show one admin control and explain where the other controls live.

**Likely viva question:** *Where is authorization enforced?* Explain that service methods validate the actor and reporting scope before database changes, rather than relying only on hidden menu choices.

## Member 2 — Profiles and account security

**Study these files:** `workforce/frontend/cli.py`, `workforce/frontend/terminal_image.py`, `workforce/backend/services.py`, `workforce/backend/security.py`, `workforce/backend/database.py`.

**Understand before the viva:**

- Which profile fields are saved in the `users` table and how Gmail, phone, active hours, and picture updates are validated.
- How profile images are checked, stored as original files, and referenced from the database.
- How Pillow crops a square preview with LANCZOS, and how the terminal displays it through Warp’s inline image protocol when available.
- Why password input is masked and how password changes verify the old password before saving a new hash.

**Rehearse:** open Profile, point out role and contact details, update one safe field, and show the picture. If image preview is unavailable in the demo terminal, explain the saved path fallback.

**Likely viva question:** *Does resizing the preview reduce the uploaded original quality?* No. The original file is retained; only the inline preview is resized.

## Member 3 — Task management

**Study these files:** `workforce/frontend/cli.py`, `workforce/backend/services.py`, `workforce/backend/database.py`.

**Understand before the viva:**

- How a task stores its assigner, assignee, priority, deadline, status, and progress.
- How task assignment respects the role hierarchy, and why an Employee cannot assign tasks.
- How task IDs are displayed with the assigner’s role prefix while SQLite keeps its numeric key for relationships.
- How progress changes create history, completion may create a reward transaction, and comments are stored with their author and time.
- How list filters select All, Active, Overdue, or Completed tasks.

**Rehearse:** create or select a demo task, show who assigned it and who owns it, open its details, update progress as its assignee, and add a comment. Avoid completing a shared demo task unless you intend to change its state.

**Likely viva question:** *How do you preserve task history?* Explain that status and progress operations insert task history records alongside updating the current task.

## Member 4 — Notifications and announcements

**Study these files:** `workforce/frontend/cli.py`, `workforce/backend/services.py`, `workforce/backend/database.py`.

**Understand before the viva:**

- How Admin announcements can target a role or the whole organization.
- How matching active users receive announcement notifications.
- The difference between an announcement and its notification: the announcement stores its full title and body, while the notification alerts the recipient.
- How unread notifications are listed and marked as read, and how task events can also create notifications.

**Rehearse:** publish a short role-targeted announcement from the Admin portal, sign into a matching demo user, show the alert, then show the announcement and mark a notification read.

**Likely viva question:** *How does a recipient see only relevant announcements?* Explain that announcement queries check the target role, while an announcement with no target role is visible to all roles.

## Member 5 — Reports, charts, and terminal presentation

**Study these files:** `workforce/frontend/cli.py`, `workforce/frontend/presentation.py`, `workforce/backend/services.py`, `workforce/backend/database.py`.

**Understand before the viva:**

- What the completion rate, on-time rate, overdue count, and reward total mean, and which service query supplies each value.
- How team and role reports respect the viewer’s authorized reporting scope.
- How chart bars scale to the data while retaining exact counts, and how the completion trend keeps dates in chronological order.
- How the CSV export uses the same performance data as the reports.
- How Rich formats terminal output while plain output remains available in noninteractive or limited terminals.

**Rehearse:** show My performance, one team report, the task status chart, the completion trend, and (if time allows) a CSV export. Use the seeded demo database to ensure there is enough sample activity to make charts meaningful.

**Likely viva question:** *Are chart values made up or calculated separately?* No. They are rendered from values returned by the existing reporting services; the visualization changes the display, not the calculation.

## Shared preparation for everyone

- Be ready to describe the project simply: a Python terminal application backed by SQLite, with role-aware workforce tasks and reports.
- Know the difference between the frontend (`workforce/frontend/`), business rules (`workforce/backend/services.py`), and persistence (`workforce/backend/database.py`).
- Run the project once before the viva: `python3 main.py --database data/demo/emplify.db`.
- Demo credentials: `demo.admin`, `demo.hr.mina`, `demo.manager.nadia`, or `demo.asha`; all use `DemoPass123!` in their matching role portal.
- Practice your section and transition: aim for about two minutes per member, then leave time for questions.
- If asked about a detail you do not know, point to the relevant file or method and explain what you have verified rather than guessing.
