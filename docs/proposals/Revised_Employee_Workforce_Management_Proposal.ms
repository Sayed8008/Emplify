.\" Generated proposal
.nr PS 11
.nr VS 14
.po 0.75i
.ll 7i
.nr HM 0.65i
.nr FM 0.65i
.hy 1
.de PP
.in 0
.sp 0.45v
.ne 2
..
.de IP
.sp 0.2v
.in 0.35i
.ti -0.35i
\\$1\h'0.12i'\c
..
.in 0
.sp 0.5
.ce
.ps 18
.ft B
Bangladesh University of Business and Technology (BUBT)
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.5
.ce
.ps 15
.ft B
Department of Computer Science and Engineering
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.5
.ce
.ps 12
.ft B
Fall 2026
.ft R
.ps 11
.sp 0.2
.sp 2
.in 0
.sp 0.5
.ce
.ps 18
.ft B
Project Proposal on SDP\-II
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.5
.ce
.ps 15
.ft B
Employee's Workforce Management System
.ft R
.ps 11
.sp 0.2
.ce 1
Submitted by
.IP "\(bu" 0.35i
Md. Abu Sayed — ID: 20255103162
.IP "\(bu" 0.35i
Md. Shaharia Islam — ID: 20255103200
.IP "\(bu" 0.35i
Inteshar Al Islam — ID: 20255103168
.IP "\(bu" 0.35i
Md. Muztahid Hossain Abir — ID: 20255103177
.IP "\(bu" 0.35i
Majarul Islam Biplob — ID: 20255103174
.ce 1
Supervised by
.ce 3
Ali Azgar
.br
Assistant Professor
.br
Department of CSE, BUBT
.bp
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
Introduction
.ft R
.ps 11
.sp 0.2
.PP
Organizations depend on coordinated work across people with different responsibilities. In many small and medium organizations, tasks are distributed through informal messages, spreadsheets, or verbal instructions. This makes it difficult to know who assigned a task, who is responsible for it, whether the deadline was met, and how individuals or teams are performing over time.
.PP
The Employee's Workforce Management System is a terminal\-based application that brings task planning, hierarchical assignment, progress tracking, rewards, performance monitoring, notes, notifications, and reporting into one workspace. It provides four role\-specific portals: Admin, HR, Manager, and Employee. The roles form a controlled hierarchy in which a higher role can assign work to permitted lower roles and view their performance information. Employees receive and complete assigned work but cannot assign tasks to themselves. Admin, HR, and Manager users may create self\-assigned tasks for personal organization; however, self\-assigned tasks never increase or decrease reward points.
.PP
This proposal deliberately excludes general employee\-administration functions. The system will not manage attendance, leave, payroll, recruitment, benefits, or employee lifecycle processes. Basic user identity, role, and reporting relationships will be stored only to support login, access control, task routing, and performance reporting.
.PP
The application will be developed in Python and will use SQLite for local data storage. Python provides a standard interface to SQLite, while SQLite is a lightweight, disk\-based database that does not require a separate database server [1]. A layered design will separate the terminal interface, business rules, authorization services, reporting logic, repositories, and database operations.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Project Scope
.ft R
.ps 11
.sp 0.2
.PP
The first version is intended for one organization using a local SQLite database. Every account has one assigned role and enters through the matching Admin, HR, Manager, or Employee portal. Selecting a portal does not grant permission; the stored role is verified during login and again before sensitive actions.
.PP
The role hierarchy for task assignment and reporting is:
.PP
Admin → HR → Manager → Employee
.PP
A higher role may view the task\-performance status and statistical reports of users below it, subject to organizational scope. Users may view their own task dashboard. Admin, HR, and Manager users may self\-assign work, while Employee users cannot.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Project Boundary
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.2
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Authentication and four role\-specific portals
.br
.ft B
Excluded from the Proposed System:
.ft R
Attendance, check\-in/check\-out, and overtime
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Hierarchical task assignment and delegation
.br
.ft B
Excluded from the Proposed System:
.ft R
Leave requests, balances, and approvals
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Self\-assignment for Admin, HR, and Manager
.br
.ft B
Excluded from the Proposed System:
.ft R
Payroll, salary, tax, and benefits
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Task priority, deadline, progress, status, and history
.br
.ft B
Excluded from the Proposed System:
.ft R
Recruitment and applicant tracking
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Comments, task activity, notifications, and reminders
.br
.ft B
Excluded from the Proposed System:
.ft R
Employee onboarding/offboarding and full personnel records
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Automatic reward calculation for eligible tasks
.br
.ft B
Excluded from the Proposed System:
.ft R
Biometric attendance, GPS tracking, and surveillance
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Performance dashboards and statistical graphs
.br
.ft B
Excluded from the Proposed System:
.ft R
Chat servers, video meetings, and cloud synchronization
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Included in the Proposed System:
.ft R
Private notes, reports, CSV export, audit logs, and backup
.br
.ft B
Excluded from the Proposed System:
.ft R
Mobile/web applications and multiple branches in version one
.br
.sp 0.12
.sp 0.25
.PP
This boundary keeps the project achievable within an SDP\-II schedule while allowing the team to demonstrate secure authorization, connected workflows, analytics, and reliable data handling.
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
Motivation
.ft R
.ps 11
.sp 0.2
.PP
The project is motivated by the need for a transparent and dependable way to distribute work, follow deadlines, and assess performance. The proposed system is not intended to reproduce a complete human\-resource management platform. It concentrates on task\-based workforce coordination and provides evidence\-based performance information from recorded task activity.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Existing Problems
.ft R
.ps 11
.sp 0.2
.IP "\(bu" 0.35i
Tasks may be assigned through unrelated messages or spreadsheets and can easily be missed.
.IP "\(bu" 0.35i
Employees may not know the priority, deadline, or current expectation for a task.
.IP "\(bu" 0.35i
Managers may have no single view of pending, completed, and overdue team tasks.
.IP "\(bu" 0.35i
Verbal status updates provide little history or accountability.
.IP "\(bu" 0.35i
Performance evaluation may become subjective when reliable completion data is unavailable.
.IP "\(bu" 0.35i
Reward points can be manipulated if users are allowed to award points through their own tasks.
.IP "\(bu" 0.35i
Senior roles may struggle to compare lower\-level performance or identify workload bottlenecks.
.IP "\(bu" 0.35i
Personal reminders and work notes may be scattered across separate applications or paper.
.IP "\(bu" 0.35i
Weak permission checks may expose task details, private notes, or reports to unauthorized users.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Why the Proposed Solution Is Appropriate
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.2
.ne 4
.sp 0.25
.ft B
Operational Feasibility:
.ft R
Familiar numbered terminal menus
.br
.ft B
Technical Feasibility:
.ft R
Modular Python development
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Operational Feasibility:
.ft R
No continuous internet requirement
.br
.ft B
Technical Feasibility:
.ft R
Embedded SQLite database [1]
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Operational Feasibility:
.ft R
Separate role\-specific workspaces
.br
.ft B
Technical Feasibility:
.ft R
Layered and testable architecture
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Operational Feasibility:
.ft R
Clear assignment and escalation paths
.br
.ft B
Technical Feasibility:
.ft R
Parameterized SQL and foreign keys [1][2]
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Operational Feasibility:
.ft R
Automatic deadlines, rewards, and notifications
.br
.ft B
Technical Feasibility:
.ft R
Server\-side authorization rules
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Operational Feasibility:
.ft R
Centralized performance summaries
.br
.ft B
Technical Feasibility:
.ft R
Exportable reports and chart generation
.br
.sp 0.12
.sp 0.25
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Expected Value
.ft R
.ps 11
.sp 0.2
.PP
The system should make responsibilities and deadlines easier to understand, provide a traceable history of task activity, and give authorized leaders a consistent view of lower\-role performance. The reward policy encourages timely completion while protecting fairness by excluding self\-assigned work from point changes. Statistical reports and graphs should make trends, workloads, completion rates, and overdue work easier to interpret. The project will also provide practical experience in requirements analysis, relational database design, authorization, validation, analytics, automated testing, and software documentation.
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
Objectives
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
General Objective
.ft R
.ps 11
.sp 0.2
.PP
To design and develop a secure, user\-friendly, offline, terminal\-based workforce system that coordinates tasks across a four\-role hierarchy and provides fair reward calculation, performance monitoring, statistical reporting, and personal notes.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Specific Objectives
.ft R
.ps 11
.sp 0.2
.IP "1." 0.35i
Provide separate Admin, HR, Manager, and Employee portals with account, active\-status, and role verification.
.IP "2." 0.35i
Enforce the role hierarchy for task assignment, performance visibility, and report access.
.IP "3." 0.35i
Allow authorized higher roles to create tasks for lower roles within their permitted scope.
.IP "4." 0.35i
Allow Admin, HR, and Manager users to assign tasks to themselves while preventing Employee self\-assignment.
.IP "5." 0.35i
Store task title, description, priority, deadline, assignee, assigner, progress, status, comments, and status history.
.IP "6." 0.35i
Calculate reward changes from eligible task completion, distinguishing on\-time and overdue completion.
.IP "7." 0.35i
Guarantee that a self\-assigned task causes no reward\-point increase or deduction.
.IP "8." 0.35i
Provide personal and lower\-role performance dashboards based on authorized hierarchy and scope.
.IP "9." 0.35i
Generate statistical summaries and graphs for completion rate, on\-time rate, overdue tasks, rewards, workload, and performance trends.
.IP "10." 0.35i
Provide a private Notes feature for creating, viewing, searching, pinning, editing, and deleting personal notes.
.IP "11." 0.35i
Generate notifications and reminders for new assignments, approaching deadlines, overdue tasks, comments, and status changes.
.IP "12." 0.35i
Protect data through validation, database constraints, authorization checks, audit logs, and validated backup and restore.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Expected Outcome
.ft R
.ps 11
.sp 0.2
.PP
At project completion, the team expects to deliver a working Python application with the following outcomes:
.IP "\(bu" 0.35i
A central SQLite database containing consistent task, hierarchy, reward, note, notification, and audit records.
.IP "\(bu" 0.35i
Four isolated portals that open only after successful authentication and role matching.
.IP "\(bu" 0.35i
A complete task lifecycle from assignment through progress updates, completion, deadline evaluation, reward processing, and reporting.
.IP "\(bu" 0.35i
Fair rewards that cannot be changed by completing a self\-assigned task.
.IP "\(bu" 0.35i
Hierarchy\-based dashboards that show lower\-role performance only to authorized users.
.IP "\(bu" 0.35i
Statistical reports and graphs that summarize workforce task performance.
.IP "\(bu" 0.35i
Private notes visible only to their owner.
.IP "\(bu" 0.35i
Traceable task events, comments, notifications, point transactions, reports, and administrative actions.
.PP
Success criterion: A complete scenario—from role\-based login and hierarchical task assignment to task completion, reward evaluation, lower\-role performance reporting, graph generation, and note management—must execute without unauthorized access, inconsistent records, or reward changes from self\-assigned work.
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
Features
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.2
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Authentication and Portals
.br
.ft B
Main Functions:
.ft R
Separate role entry points; login, logout, password change, active\-account check, temporary\-password handling, and role matching.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Role Hierarchy
.br
.ft B
Main Functions:
.ft R
Enforce Admin → HR → Manager → Employee authority; maintain reporting relationships and limit access to permitted lower\-role users.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Task Management
.br
.ft B
Main Functions:
.ft R
Create, assign, view, filter, update, cancel, and complete tasks; record priority, deadline, progress, status, and history.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Self\-Assignment
.br
.ft B
Main Functions:
.ft R
Permit Admin, HR, and Manager users to assign work to themselves; prevent Employee self\-assignment; mark self\-assigned tasks as reward\-ineligible.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Task Collaboration
.br
.ft B
Main Functions:
.ft R
Add shared task comments and preserve an ordered activity trail for assignments, edits, progress, and completion.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Reward System
.br
.ft B
Main Functions:
.ft R
Evaluate eligible tasks at completion; apply configurable on\-time rewards and overdue outcomes; record an immutable point transaction and reason.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Performance Dashboard
.br
.ft B
Main Functions:
.ft R
Show personal summaries and authorized lower\-role summaries, including totals, completion rate, on\-time rate, overdue count, active workload, and reward balance.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Statistical Graphs
.br
.ft B
Main Functions:
.ft R
Produce bar, line, and pie charts for status distribution, completion trends, on\-time versus overdue work, role/team comparisons, and reward trends.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Notes
.br
.ft B
Main Functions:
.ft R
Create, search, pin, edit, archive, and delete private notes owned only by the logged\-in user.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Notifications and Reminders
.br
.ft B
Main Functions:
.ft R
Alert users about assignments, comments, approaching deadlines, overdue tasks, completion, and relevant reward events.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Reports and Export
.br
.ft B
Main Functions:
.ft R
Generate individual, team, role, deadline, reward, and task\-status reports; filter by date and export data to CSV.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Module:
.ft R
Audit and Backup
.br
.ft B
Main Functions:
.ft R
Record sensitive actions and reward events; create dated local backups and validate data before restoration.
.br
.sp 0.12
.sp 0.25
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Key Business Rules
.ft R
.ps 11
.sp 0.2
.IP "1." 0.35i
Role verification: Permissions are based on the authenticated account, not on a menu selected by the user.
.IP "2." 0.35i
Downward assignment: A role may assign tasks only to permitted users below it and within its organizational scope.
.IP "3." 0.35i
Self\-assignment: Admin, HR, and Manager may self\-assign; Employee may not self\-assign.
.IP "4." 0.35i
Reward eligibility: Only a task assigned by another authorized user can affect the assignee's reward points.
.IP "5." 0.35i
On\-time completion: An eligible task completed on or before its deadline receives the configured positive reward.
.IP "6." 0.35i
Overdue completion: An eligible task completed after its deadline receives the configured overdue result, such as no reward or a controlled deduction.
.IP "7." 0.35i
No self\-awarding: A self\-assigned task always produces a zero\-point change, even when completed on time or late.
.IP "8." 0.35i
Immutable reward history: Reward transactions cannot be edited directly. Any authorized correction creates a separate audited adjustment.
.IP "9." 0.35i
Performance scope: A user may see personal performance and the performance of permitted lower\-role users; no user may view peer or higher\-role details without explicit authorization.
.IP "10." 0.35i
Note privacy: Notes are private to their owner and are excluded from task and performance reports.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Role and Permission Summary
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.2
.ne 4
.sp 0.25
.ft B
Role:
.ft R
Admin
.br
.ft B
Task Assignment:
.ft R
HR, Manager, and Employee
.br
.ft B
Self\-Assignment:
.ft R
Allowed; no point change
.br
.ft B
Performance and Statistical Visibility:
.ft R
Organization\-wide lower\-role summaries and reports
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Role:
.ft R
HR
.br
.ft B
Task Assignment:
.ft R
Manager and Employee within scope
.br
.ft B
Self\-Assignment:
.ft R
Allowed; no point change
.br
.ft B
Performance and Statistical Visibility:
.ft R
Manager and Employee summaries within scope
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Role:
.ft R
Manager
.br
.ft B
Task Assignment:
.ft R
Employee within assigned team
.br
.ft B
Self\-Assignment:
.ft R
Allowed; no point change
.br
.ft B
Performance and Statistical Visibility:
.ft R
Assigned employees and team reports
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Role:
.ft R
Employee
.br
.ft B
Task Assignment:
.ft R
Cannot create or assign tasks
.br
.ft B
Self\-Assignment:
.ft R
Not allowed
.br
.ft B
Performance and Statistical Visibility:
.ft R
Own task and performance dashboard only
.br
.sp 0.12
.sp 0.25
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Usability and Reliability Requirements
.ft R
.ps 11
.sp 0.2
.IP "\(bu" 0.35i
English, ASCII\-friendly terminal menus with numbered choices and a consistent Back option.
.IP "\(bu" 0.35i
Clear validation messages instead of database exceptions or Python tracebacks.
.IP "\(bu" 0.35i
Search and filtering by user, task code, title, priority, status, deadline, note title, or date.
.IP "\(bu" 0.35i
Confirmation before task cancellation, reward adjustment, or backup restoration.
.IP "\(bu" 0.35i
Consistent date/time formatting and deadline comparison.
.IP "\(bu" 0.35i
Unique task identifiers, valid foreign\-key references, and controlled status transitions [2].
.IP "\(bu" 0.35i
Pagination for long task lists, reports, activity histories, and notifications.
.IP "\(bu" 0.35i
Reports must clearly identify their date range, scope, and applied filters.
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
Method and Workflow
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Development Method
.ft R
.ps 11
.sp 0.2
.PP
An iterative development method will be used. The team will confirm business rules and acceptance tests, design the database and role\-specific menus, implement one module at a time, integrate related modules, test complete hierarchy\-based scenarios, and prepare deployment and user documentation.
.PP
The planned iterations are:
.IP "1." 0.35i
Authentication, role hierarchy, account scope, and core database structure.
.IP "2." 0.35i
Task creation, assignment, status changes, comments, history, and notifications.
.IP "3." 0.35i
Self\-assignment rules, reward calculation, and immutable reward transactions.
.IP "4." 0.35i
Performance dashboards, reports, CSV export, and statistical graphs.
.IP "5." 0.35i
Notes, audit logging, backup/restore, integration testing, and usability refinement.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Main Task Workflow
.ft R
.ps 11
.sp 0.2
.in 0
.nf
.ft CW
.ps 9
Login and role verification
            |
Open role\-specific portal
            |
Create and assign a task
  \- Higher role → permitted lower role
  \- Admin/HR/Manager → self (reward\-ineligible)
            |
Assignee views task and updates progress
            |
Task is completed
            |
System compares completion time with deadline
            |
Check reward eligibility
  \- Assigned by another user → reward rule applies
  \- Self\-assigned → zero point change
            |
Update dashboard, notifications, history, and reports
            |
Authorized higher roles view lower\-role statistics and graphs
.ps 11
.ft R
.fi
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
System Architecture
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.2
.ne 4
.sp 0.25
.ft B
Layer:
.ft R
Role\-Specific Terminal Interface
.br
.ft B
Responsibility:
.ft R
Menus, forms, filters, tables, messages, and report selection.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Layer:
.ft R
Service and Authorization Layer
.br
.ft B
Responsibility:
.ft R
Task rules, hierarchy checks, scope validation, status transitions, rewards, note privacy, notifications, and audit events.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Layer:
.ft R
Analytics and Reporting Layer
.br
.ft B
Responsibility:
.ft R
Performance calculations, summaries, CSV exports, and graph\-ready datasets.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Layer:
.ft R
Repository and Data Layer
.br
.ft B
Responsibility:
.ft R
Parameterized SQL, transactions, foreign keys, and SQLite persistence.
.br
.sp 0.12
.sp 0.25
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Core Data Entities
.ft R
.ps 11
.sp 0.2
.IP "\(bu" 0.35i
Users and Roles
.IP "\(bu" 0.35i
Reporting Relationships and Scope
.IP "\(bu" 0.35i
Tasks and Task Assignments
.IP "\(bu" 0.35i
Task Status History and Comments
.IP "\(bu" 0.35i
Reward Rules and Reward Transactions
.IP "\(bu" 0.35i
Notes
.IP "\(bu" 0.35i
Notifications and Reminders
.IP "\(bu" 0.35i
Report Filters and Export Records
.IP "\(bu" 0.35i
Settings and Audit Logs
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Testing Strategy
.ft R
.ps 11
.sp 0.2
.IP "\(bu" 0.35i
Unit tests will verify hierarchy rules, task transitions, deadline comparison, reward eligibility, reward calculations, and note ownership.
.IP "\(bu" 0.35i
Integration tests will verify database transactions, notifications, report totals, graph datasets, backup, and restoration.
.IP "\(bu" 0.35i
Authorization tests will attempt peer access, upward assignment, Employee self\-assignment, unauthorized report viewing, note access, and direct reward manipulation.
.IP "\(bu" 0.35i
Scenario tests will cover on\-time completion, overdue completion, self\-assigned completion, reassignment, cancellation, and performance reporting over a selected date range.
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
Usage
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Target Users and Environment
.ft R
.ps 11
.sp 0.2
.PP
The system is intended for Admin, HR, Manager, and Employee users in one organization. It will run locally from a terminal on Windows or Linux using Python 3 and SQLite. Internet access is not required for normal operation.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Typical Task Cycle
.ft R
.ps 11
.sp 0.2
.IP "1." 0.35i
A user starts the application and selects the portal matching the assigned role.
.IP "2." 0.35i
The system validates the email, password, active\-account status, and portal\-role match.
.IP "3." 0.35i
A Manager creates a high\-priority task for an Employee and sets a deadline.
.IP "4." 0.35i
The Employee receives a notification, opens the task, adds a comment, and updates progress.
.IP "5." 0.35i
The Employee completes the task; the system records the completion time and compares it with the deadline.
.IP "6." 0.35i
Because another authorized user assigned the task, the reward engine records the appropriate on\-time or overdue result.
.IP "7." 0.35i
The Manager's team dashboard and the Employee's personal dashboard are updated.
.IP "8." 0.35i
The Manager views a task\-status chart and an on\-time completion report for the team.
.IP "9." 0.35i
An authorized higher role may view the same lower\-role performance within its permitted scope.
.IP "10." 0.35i
The Employee uses Notes to save a private work reminder that does not appear in management reports.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Self\-Assigned Task Example
.ft R
.ps 11
.sp 0.2
.PP
A Manager creates a task for personal planning. The task follows the same priority, deadline, progress, comment, and history workflow as other tasks. When it is completed, the system records the outcome for workload statistics but creates no reward\-point change because the assigner and assignee are the same user.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Example Performance Summary
.ft R
.ps 11
.sp 0.2
.in 0
.nf
.ft CW
.ps 9
User              : EMP\-0124 — Rahim Ahmed
Role              : Employee
Reporting Period  : 01\-10\-2026 to 31\-10\-2026

Assigned Tasks    : 18          Completed       : 15
In Progress       : 2           Pending         : 1
Completed On Time : 13          Completed Late  : 2
Completion Rate   : 83.33%      On\-Time Rate    : 86.67%
Eligible Rewards  : 130 points  Overdue Result  : \-10 points
Net Reward        : 120 points
.ps 11
.ft R
.fi
.PP
The related statistical view may include a task\-status pie chart, a weekly completion line chart, an on\-time versus overdue bar chart, and a reward trend chart. Higher roles see aggregated or individual data only for lower\-role users inside their authorized scope.
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Minimum Requirements
.ft R
.ps 11
.sp 0.2
.IP "\(bu" 0.35i
Computer capable of running Python 3
.IP "\(bu" 0.35i
Keyboard and terminal or command prompt
.IP "\(bu" 0.35i
Approximately 100 MB free disk space, excluding exported graph images and backups
.IP "\(bu" 0.35i
SQLite support through Python's standard library
.IP "\(bu" 0.35i
Matplotlib package for exported statistical graphs [4]
.IP "\(bu" 0.35i
External drive or separate folder recommended for backup copies
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
Proposed Technologies
.ft R
.ps 11
.sp 0.2
.in 0
.sp 0.2
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Programming
.br
.ft B
Selected Technology or Approach:
.ft R
Python 3
.br
.ft B
Reason:
.ft R
Readable, modular, and suitable for rapid development.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Database
.br
.ft B
Selected Technology or Approach:
.ft R
SQLite through Python's sqlite3 module
.br
.ft B
Reason:
.ft R
Offline, lightweight, serverless, and relational [1][2].
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
User Interface
.br
.ft B
Selected Technology or Approach:
.ft R
English terminal menus with role\-specific portals
.br
.ft B
Reason:
.ft R
Low\-resource, keyboard\-friendly, testable, and achievable.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Security
.br
.ft B
Selected Technology or Approach:
.ft R
Password hashing, parameterized SQL, and role/scope checks
.br
.ft B
Reason:
.ft R
Protects credentials and limits unauthorized access [1][3].
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Analytics
.br
.ft B
Selected Technology or Approach:
.ft R
Python aggregation functions and validated queries
.br
.ft B
Reason:
.ft R
Produces consistent performance measures from task records.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Graphs
.br
.ft B
Selected Technology or Approach:
.ft R
Matplotlib\-generated bar, line, and pie charts
.br
.ft B
Reason:
.ft R
Creates clear, exportable statistical visuals [4].
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Testing
.br
.ft B
Selected Technology or Approach:
.ft R
Unit, integration, authorization, and scenario tests
.br
.ft B
Reason:
.ft R
Verifies rules, permissions, calculations, and workflows.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Reporting
.br
.ft B
Selected Technology or Approach:
.ft R
Terminal summaries, graph images, and CSV export
.br
.ft B
Reason:
.ft R
Provides readable results and portable data.
.br
.sp 0.12
.ne 4
.sp 0.25
.ft B
Area:
.ft R
Backup
.br
.ft B
Selected Technology or Approach:
.ft R
Dated local SQLite backups
.br
.ft B
Reason:
.ft R
Supports recovery without internet or cloud services.
.br
.sp 0.12
.sp 0.25
.in 0
.sp 0.5
.ne 3
.ps 13
.ft B
Staged Implementation Note
.ft R
.ps 11
.sp 0.2
.PP
Authentication, hierarchy enforcement, and task management form the first milestone. Reward rules, dashboards, reports, graphs, notes, notifications, audit logging, and backup will then be integrated incrementally and verified through complete workforce scenarios.
.in 0
.sp 0.5
.ne 3
.ps 16
.ft B
References
.ft R
.ps 11
.sp 0.2
.PP
[1] Python Software Foundation, “sqlite3 — DB\-API 2.0 interface for SQLite databases,” Python 3 Documentation. Available: https://docs.python.org/3/library/sqlite3.html (accessed October 10, 2026).
.PP
[2] SQLite Project, “SQLite Foreign Key Support,” SQLite Documentation. Available: https://www.sqlite.org/foreignkeys.html (accessed October 10, 2026).
.PP
[3] OWASP Foundation, “Password Storage Cheat Sheet,” OWASP Cheat Sheet Series. Available: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (accessed October 10, 2026).
.PP
[4] Matplotlib Development Team, “Matplotlib Documentation,” Matplotlib. Available: https://matplotlib.org/stable/ (accessed October 10, 2026).
