# Bangladesh University of Business and Technology (BUBT)

## Department of Computer Science and Engineering

### Fall 2026

<br>

# Project Proposal on SDP-II

## Employee's Workforce Management System

**Submitted by**

- Md. Abu Sayed — ID: 20255103162
- Md. Shaharia Islam — ID: 20255103200
- Inteshar Al Islam — ID: 20255103168
- Md. Muztahid Hossain Abir — ID: 20255103177
- Majarul Islam Biplob — ID: 20255103174

**Supervised by**

Ali Azgar  
Assistant Professor  
Department of CSE, BUBT

<!-- pagebreak -->

# Introduction

Organizations depend on coordinated work across people with different responsibilities. In many small and medium organizations, tasks are distributed through informal messages, spreadsheets, or verbal instructions. This makes it difficult to know who assigned a task, who is responsible for it, whether the deadline was met, and how individuals or teams are performing over time.

The **Employee's Workforce Management System** is a terminal-based application that brings task planning, hierarchical assignment, progress tracking, rewards, performance monitoring, notes, notifications, and reporting into one workspace. It provides four role-specific portals: **Admin, HR, Manager, and Employee**. The roles form a controlled hierarchy in which a higher role can assign work to permitted lower roles and view their performance information. Employees receive and complete assigned work but cannot assign tasks to themselves. Admin, HR, and Manager users may create self-assigned tasks for personal organization; however, self-assigned tasks never increase or decrease reward points.

This proposal deliberately excludes general employee-administration functions. The system will not manage attendance, leave, payroll, recruitment, benefits, or employee lifecycle processes. Basic user identity, role, and reporting relationships will be stored only to support login, access control, task routing, and performance reporting.

The application will be developed in Python and will use SQLite for local data storage. Python provides a standard interface to SQLite, while SQLite is a lightweight, disk-based database that does not require a separate database server [1]. A layered design will separate the terminal interface, business rules, authorization services, reporting logic, repositories, and database operations.

## Project Scope

The first version is intended for one organization using a local SQLite database. Every account has one assigned role and enters through the matching Admin, HR, Manager, or Employee portal. Selecting a portal does not grant permission; the stored role is verified during login and again before sensitive actions.

The role hierarchy for task assignment and reporting is:

**Admin → HR → Manager → Employee**

A higher role may view the task-performance status and statistical reports of users below it, subject to organizational scope. Users may view their own task dashboard. Admin, HR, and Manager users may self-assign work, while Employee users cannot.

## Project Boundary

| Included in the Proposed System | Excluded from the Proposed System |
|---|---|
| Authentication and four role-specific portals | Attendance, check-in/check-out, and overtime |
| Hierarchical task assignment and delegation | Leave requests, balances, and approvals |
| Self-assignment for Admin, HR, and Manager | Payroll, salary, tax, and benefits |
| Task priority, deadline, progress, status, and history | Recruitment and applicant tracking |
| Comments, task activity, notifications, and reminders | Employee onboarding/offboarding and full personnel records |
| Automatic reward calculation for eligible tasks | Biometric attendance, GPS tracking, and surveillance |
| Performance dashboards and statistical graphs | Chat servers, video meetings, and cloud synchronization |
| Private notes, reports, CSV export, audit logs, and backup | Mobile/web applications and multiple branches in version one |

This boundary keeps the project achievable within an SDP-II schedule while allowing the team to demonstrate secure authorization, connected workflows, analytics, and reliable data handling.

<!-- pagebreak -->

# Motivation

The project is motivated by the need for a transparent and dependable way to distribute work, follow deadlines, and assess performance. The proposed system is not intended to reproduce a complete human-resource management platform. It concentrates on task-based workforce coordination and provides evidence-based performance information from recorded task activity.

## Existing Problems

- Tasks may be assigned through unrelated messages or spreadsheets and can easily be missed.
- Employees may not know the priority, deadline, or current expectation for a task.
- Managers may have no single view of pending, completed, and overdue team tasks.
- Verbal status updates provide little history or accountability.
- Performance evaluation may become subjective when reliable completion data is unavailable.
- Reward points can be manipulated if users are allowed to award points through their own tasks.
- Senior roles may struggle to compare lower-level performance or identify workload bottlenecks.
- Personal reminders and work notes may be scattered across separate applications or paper.
- Weak permission checks may expose task details, private notes, or reports to unauthorized users.

## Why the Proposed Solution Is Appropriate

| Operational Feasibility | Technical Feasibility |
|---|---|
| Familiar numbered terminal menus | Modular Python development |
| No continuous internet requirement | Embedded SQLite database [1] |
| Separate role-specific workspaces | Layered and testable architecture |
| Clear assignment and escalation paths | Parameterized SQL and foreign keys [1][2] |
| Automatic deadlines, rewards, and notifications | Server-side authorization rules |
| Centralized performance summaries | Exportable reports and chart generation |

## Expected Value

The system should make responsibilities and deadlines easier to understand, provide a traceable history of task activity, and give authorized leaders a consistent view of lower-role performance. The reward policy encourages timely completion while protecting fairness by excluding self-assigned work from point changes. Statistical reports and graphs should make trends, workloads, completion rates, and overdue work easier to interpret. The project will also provide practical experience in requirements analysis, relational database design, authorization, validation, analytics, automated testing, and software documentation.

<!-- pagebreak -->

# Objectives

## General Objective

To design and develop a secure, user-friendly, offline, terminal-based workforce system that coordinates tasks across a four-role hierarchy and provides fair reward calculation, performance monitoring, statistical reporting, and personal notes.

## Specific Objectives

1. Provide separate Admin, HR, Manager, and Employee portals with account, active-status, and role verification.
2. Enforce the role hierarchy for task assignment, performance visibility, and report access.
3. Allow authorized higher roles to create tasks for lower roles within their permitted scope.
4. Allow Admin, HR, and Manager users to assign tasks to themselves while preventing Employee self-assignment.
5. Store task title, description, priority, deadline, assignee, assigner, progress, status, comments, and status history.
6. Calculate reward changes from eligible task completion, distinguishing on-time and overdue completion.
7. Guarantee that a self-assigned task causes no reward-point increase or deduction.
8. Provide personal and lower-role performance dashboards based on authorized hierarchy and scope.
9. Generate statistical summaries and graphs for completion rate, on-time rate, overdue tasks, rewards, workload, and performance trends.
10. Provide a private Notes feature for creating, viewing, searching, pinning, editing, and deleting personal notes.
11. Generate notifications and reminders for new assignments, approaching deadlines, overdue tasks, comments, and status changes.
12. Protect data through validation, database constraints, authorization checks, audit logs, and validated backup and restore.

## Expected Outcome

At project completion, the team expects to deliver a working Python application with the following outcomes:

- A central SQLite database containing consistent task, hierarchy, reward, note, notification, and audit records.
- Four isolated portals that open only after successful authentication and role matching.
- A complete task lifecycle from assignment through progress updates, completion, deadline evaluation, reward processing, and reporting.
- Fair rewards that cannot be changed by completing a self-assigned task.
- Hierarchy-based dashboards that show lower-role performance only to authorized users.
- Statistical reports and graphs that summarize workforce task performance.
- Private notes visible only to their owner.
- Traceable task events, comments, notifications, point transactions, reports, and administrative actions.

**Success criterion:** A complete scenario—from role-based login and hierarchical task assignment to task completion, reward evaluation, lower-role performance reporting, graph generation, and note management—must execute without unauthorized access, inconsistent records, or reward changes from self-assigned work.

<!-- pagebreak -->

# Features

| Module | Main Functions |
|---|---|
| Authentication and Portals | Separate role entry points; login, logout, password change, active-account check, temporary-password handling, and role matching. |
| Role Hierarchy | Enforce Admin → HR → Manager → Employee authority; maintain reporting relationships and limit access to permitted lower-role users. |
| Task Management | Create, assign, view, filter, update, cancel, and complete tasks; record priority, deadline, progress, status, and history. |
| Self-Assignment | Permit Admin, HR, and Manager users to assign work to themselves; prevent Employee self-assignment; mark self-assigned tasks as reward-ineligible. |
| Task Collaboration | Add shared task comments and preserve an ordered activity trail for assignments, edits, progress, and completion. |
| Reward System | Evaluate eligible tasks at completion; apply configurable on-time rewards and overdue outcomes; record an immutable point transaction and reason. |
| Performance Dashboard | Show personal summaries and authorized lower-role summaries, including totals, completion rate, on-time rate, overdue count, active workload, and reward balance. |
| Statistical Graphs | Produce bar, line, and pie charts for status distribution, completion trends, on-time versus overdue work, role/team comparisons, and reward trends. |
| Notes | Create, search, pin, edit, archive, and delete private notes owned only by the logged-in user. |
| Notifications and Reminders | Alert users about assignments, comments, approaching deadlines, overdue tasks, completion, and relevant reward events. |
| Reports and Export | Generate individual, team, role, deadline, reward, and task-status reports; filter by date and export data to CSV. |
| Audit and Backup | Record sensitive actions and reward events; create dated local backups and validate data before restoration. |

## Key Business Rules

1. **Role verification:** Permissions are based on the authenticated account, not on a menu selected by the user.
2. **Downward assignment:** A role may assign tasks only to permitted users below it and within its organizational scope.
3. **Self-assignment:** Admin, HR, and Manager may self-assign; Employee may not self-assign.
4. **Reward eligibility:** Only a task assigned by another authorized user can affect the assignee's reward points.
5. **On-time completion:** An eligible task completed on or before its deadline receives the configured positive reward.
6. **Overdue completion:** An eligible task completed after its deadline receives the configured overdue result, such as no reward or a controlled deduction.
7. **No self-awarding:** A self-assigned task always produces a zero-point change, even when completed on time or late.
8. **Immutable reward history:** Reward transactions cannot be edited directly. Any authorized correction creates a separate audited adjustment.
9. **Performance scope:** A user may see personal performance and the performance of permitted lower-role users; no user may view peer or higher-role details without explicit authorization.
10. **Note privacy:** Notes are private to their owner and are excluded from task and performance reports.

## Role and Permission Summary

| Role | Task Assignment | Self-Assignment | Performance and Statistical Visibility |
|---|---|---|---|
| Admin | HR, Manager, and Employee | Allowed; no point change | Organization-wide lower-role summaries and reports |
| HR | Manager and Employee within scope | Allowed; no point change | Manager and Employee summaries within scope |
| Manager | Employee within assigned team | Allowed; no point change | Assigned employees and team reports |
| Employee | Cannot create or assign tasks | Not allowed | Own task and performance dashboard only |

## Usability and Reliability Requirements

- English, ASCII-friendly terminal menus with numbered choices and a consistent Back option.
- Clear validation messages instead of database exceptions or Python tracebacks.
- Search and filtering by user, task code, title, priority, status, deadline, note title, or date.
- Confirmation before task cancellation, reward adjustment, or backup restoration.
- Consistent date/time formatting and deadline comparison.
- Unique task identifiers, valid foreign-key references, and controlled status transitions [2].
- Pagination for long task lists, reports, activity histories, and notifications.
- Reports must clearly identify their date range, scope, and applied filters.

<!-- pagebreak -->

# Method and Workflow

## Development Method

An iterative development method will be used. The team will confirm business rules and acceptance tests, design the database and role-specific menus, implement one module at a time, integrate related modules, test complete hierarchy-based scenarios, and prepare deployment and user documentation.

The planned iterations are:

1. Authentication, role hierarchy, account scope, and core database structure.
2. Task creation, assignment, status changes, comments, history, and notifications.
3. Self-assignment rules, reward calculation, and immutable reward transactions.
4. Performance dashboards, reports, CSV export, and statistical graphs.
5. Notes, audit logging, backup/restore, integration testing, and usability refinement.

## Main Task Workflow

```text
Login and role verification
            |
Open role-specific portal
            |
Create and assign a task
  - Higher role → permitted lower role
  - Admin/HR/Manager → self (reward-ineligible)
            |
Assignee views task and updates progress
            |
Task is completed
            |
System compares completion time with deadline
            |
Check reward eligibility
  - Assigned by another user → reward rule applies
  - Self-assigned → zero point change
            |
Update dashboard, notifications, history, and reports
            |
Authorized higher roles view lower-role statistics and graphs
```

## System Architecture

| Layer | Responsibility |
|---|---|
| Role-Specific Terminal Interface | Menus, forms, filters, tables, messages, and report selection. |
| Service and Authorization Layer | Task rules, hierarchy checks, scope validation, status transitions, rewards, note privacy, notifications, and audit events. |
| Analytics and Reporting Layer | Performance calculations, summaries, CSV exports, and graph-ready datasets. |
| Repository and Data Layer | Parameterized SQL, transactions, foreign keys, and SQLite persistence. |

## Core Data Entities

- Users and Roles
- Reporting Relationships and Scope
- Tasks and Task Assignments
- Task Status History and Comments
- Reward Rules and Reward Transactions
- Notes
- Notifications and Reminders
- Report Filters and Export Records
- Settings and Audit Logs

## Testing Strategy

- **Unit tests** will verify hierarchy rules, task transitions, deadline comparison, reward eligibility, reward calculations, and note ownership.
- **Integration tests** will verify database transactions, notifications, report totals, graph datasets, backup, and restoration.
- **Authorization tests** will attempt peer access, upward assignment, Employee self-assignment, unauthorized report viewing, note access, and direct reward manipulation.
- **Scenario tests** will cover on-time completion, overdue completion, self-assigned completion, reassignment, cancellation, and performance reporting over a selected date range.

<!-- pagebreak -->

# Usage

## Target Users and Environment

The system is intended for Admin, HR, Manager, and Employee users in one organization. It will run locally from a terminal on Windows or Linux using Python 3 and SQLite. Internet access is not required for normal operation.

## Typical Task Cycle

1. A user starts the application and selects the portal matching the assigned role.
2. The system validates the email, password, active-account status, and portal-role match.
3. A Manager creates a high-priority task for an Employee and sets a deadline.
4. The Employee receives a notification, opens the task, adds a comment, and updates progress.
5. The Employee completes the task; the system records the completion time and compares it with the deadline.
6. Because another authorized user assigned the task, the reward engine records the appropriate on-time or overdue result.
7. The Manager's team dashboard and the Employee's personal dashboard are updated.
8. The Manager views a task-status chart and an on-time completion report for the team.
9. An authorized higher role may view the same lower-role performance within its permitted scope.
10. The Employee uses Notes to save a private work reminder that does not appear in management reports.

## Self-Assigned Task Example

A Manager creates a task for personal planning. The task follows the same priority, deadline, progress, comment, and history workflow as other tasks. When it is completed, the system records the outcome for workload statistics but creates **no reward-point change** because the assigner and assignee are the same user.

## Example Performance Summary

```text
User              : EMP-0124 — Rahim Ahmed
Role              : Employee
Reporting Period  : 01-10-2026 to 31-10-2026

Assigned Tasks    : 18          Completed       : 15
In Progress       : 2           Pending         : 1
Completed On Time : 13          Completed Late  : 2
Completion Rate   : 83.33%      On-Time Rate    : 86.67%
Eligible Rewards  : 130 points  Overdue Result  : -10 points
Net Reward        : 120 points
```

The related statistical view may include a task-status pie chart, a weekly completion line chart, an on-time versus overdue bar chart, and a reward trend chart. Higher roles see aggregated or individual data only for lower-role users inside their authorized scope.

## Minimum Requirements

- Computer capable of running Python 3
- Keyboard and terminal or command prompt
- Approximately 100 MB free disk space, excluding exported graph images and backups
- SQLite support through Python's standard library
- Matplotlib package for exported statistical graphs [4]
- External drive or separate folder recommended for backup copies

<!-- pagebreak -->

# Proposed Technologies

| Area | Selected Technology or Approach | Reason |
|---|---|---|
| Programming | Python 3 | Readable, modular, and suitable for rapid development. |
| Database | SQLite through Python's `sqlite3` module | Offline, lightweight, serverless, and relational [1][2]. |
| User Interface | English terminal menus with role-specific portals | Low-resource, keyboard-friendly, testable, and achievable. |
| Security | Password hashing, parameterized SQL, and role/scope checks | Protects credentials and limits unauthorized access [1][3]. |
| Analytics | Python aggregation functions and validated queries | Produces consistent performance measures from task records. |
| Graphs | Matplotlib-generated bar, line, and pie charts | Creates clear, exportable statistical visuals [4]. |
| Testing | Unit, integration, authorization, and scenario tests | Verifies rules, permissions, calculations, and workflows. |
| Reporting | Terminal summaries, graph images, and CSV export | Provides readable results and portable data. |
| Backup | Dated local SQLite backups | Supports recovery without internet or cloud services. |

## Staged Implementation Note

Authentication, hierarchy enforcement, and task management form the first milestone. Reward rules, dashboards, reports, graphs, notes, notifications, audit logging, and backup will then be integrated incrementally and verified through complete workforce scenarios.

# References

[1] Python Software Foundation, “sqlite3 — DB-API 2.0 interface for SQLite databases,” *Python 3 Documentation*. Available: https://docs.python.org/3/library/sqlite3.html (accessed October 10, 2026).

[2] SQLite Project, “SQLite Foreign Key Support,” *SQLite Documentation*. Available: https://www.sqlite.org/foreignkeys.html (accessed October 10, 2026).

[3] OWASP Foundation, “Password Storage Cheat Sheet,” *OWASP Cheat Sheet Series*. Available: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (accessed October 10, 2026).

[4] Matplotlib Development Team, “Matplotlib Documentation,” *Matplotlib*. Available: https://matplotlib.org/stable/ (accessed October 10, 2026).
