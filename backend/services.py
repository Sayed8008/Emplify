"""Business rules and authorization for EMPlify."""

from __future__ import annotations

import csv
from io import BytesIO
import re
import shlex
import sqlite3
from uuid import uuid4
from contextlib import closing
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Iterable

from PIL import Image, UnidentifiedImageError

from database.connection import Database
from .errors import AuthenticationError, AuthorizationError, NotFoundError, ValidationError
from .security import hash_password, verify_password


ROLES = ("Admin", "HR", "Manager", "Employee")
ROLE_RANK = {"Admin": 4, "HR": 3, "Manager": 2, "Employee": 1}
PRIORITIES = ("Low", "Medium", "High")
OPEN_STATUSES = ("Pending", "In Progress", "Overdue")
FINAL_STATUSES = ("Completed", "Completed Late")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
GMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@gmail\.com$", re.IGNORECASE)
PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")
HOURS_RE = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$", re.ASCII)
DUMMY_PASSWORD_HASH = hash_password("not-a-real-user-password")
TASK_ROLE_PREFIX = {"Admin": "A", "Manager": "M", "HR": "H"}


def task_code(task_id: int, assigner_role: str) -> str:
    """Public task ID; the SQLite ID remains the internal foreign key."""
    return f"{TASK_ROLE_PREFIX[assigner_role]}{task_id + 100}"


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def parse_deadline(value: str) -> str:
    value = value.strip()
    parsed: datetime
    try:
        parsed = datetime.fromisoformat(value)
        if "T" not in value and " " not in value:
            parsed = datetime.combine(parsed.date(), time(23, 59, 59))
    except ValueError:
        try:
            parsed = datetime.combine(datetime.strptime(value, "%d-%m-%Y").date(), time(23, 59, 59))
        except ValueError as exc:
            raise ValidationError(
                "Deadline must be YYYY-MM-DD, DD-MM-YYYY, or an ISO date/time."
            ) from exc
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return parsed.isoformat(timespec="seconds")


class WorkforceService:
    def __init__(self, database: Database) -> None:
        self.db = database
        self.db.initialize()

    # ---------- shared helpers ----------
    @staticmethod
    def _audit(
        connection: sqlite3.Connection,
        actor_id: int | None,
        action: str,
        entity_type: str,
        entity_id: int | str | None = None,
        details: str = "",
    ) -> None:
        connection.execute(
            """INSERT INTO audit_logs(actor_id, action, entity_type, entity_id, details, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (actor_id, action, entity_type, str(entity_id) if entity_id is not None else None, details, now_iso()),
        )

    @staticmethod
    def _require_user(connection: sqlite3.Connection, user_id: int) -> sqlite3.Row:
        row = connection.execute(
            """SELECT u.*, r.rank FROM users u JOIN roles r ON r.name = u.role
               WHERE u.id = ?""",
            (user_id,),
        ).fetchone()
        if not row:
            raise NotFoundError("User not found.")
        return row

    @staticmethod
    def _require_active(user: sqlite3.Row) -> None:
        if not user["active"]:
            raise AuthorizationError("This user account is inactive.")

    @staticmethod
    def _is_descendant(connection: sqlite3.Connection, supervisor_id: int, target_id: int) -> bool:
        row = connection.execute(
            """WITH RECURSIVE scope(id) AS (
                   SELECT subordinate_id FROM reporting_relationships WHERE supervisor_id = ?
                   UNION ALL
                   SELECT rr.subordinate_id FROM reporting_relationships rr JOIN scope s ON rr.supervisor_id = s.id
               ) SELECT 1 FROM scope WHERE id = ? LIMIT 1""",
            (supervisor_id, target_id),
        ).fetchone()
        return row is not None

    @classmethod
    def _can_oversee(cls, connection: sqlite3.Connection, actor: sqlite3.Row, target: sqlite3.Row) -> bool:
        if actor["id"] == target["id"]:
            return True
        if actor["role"] == "Admin" and actor["rank"] > target["rank"]:
            return True
        return actor["rank"] > target["rank"] and cls._is_descendant(
            connection, actor["id"], target["id"]
        )

    @staticmethod
    def _setting(connection: sqlite3.Connection, key: str, default: str) -> str:
        row = connection.execute("SELECT value FROM system_settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    # ---------- authentication and users ----------
    def bootstrap_admin(self, username: str, full_name: str, password: str) -> dict[str, Any]:
        if not self.db.is_empty():
            raise ValidationError("Initial administrator already exists.")
        self._validate_user_fields(username, full_name, "Admin")
        timestamp = now_iso()
        with self.db.transaction() as connection:
            cursor = connection.execute(
                """INSERT INTO users(username, full_name, role, password_hash, created_at, updated_at)
                   VALUES (?, ?, 'Admin', ?, ?, ?)""",
                (username.strip(), full_name.strip(), hash_password(password), timestamp, timestamp),
            )
            user_id = cursor.lastrowid
            connection.execute(
                "INSERT INTO system_settings(key, value, updated_at) VALUES ('on_time_reward_points', '10', ?)",
                (timestamp,),
            )
            self._audit(connection, user_id, "bootstrap", "user", user_id, "Initial administrator created")
        return self.get_user(user_id)

    def authenticate(self, username: str, password: str, portal_role: str) -> dict[str, Any]:
        if portal_role not in ROLES:
            raise AuthenticationError("Unknown portal.")
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username.strip(),)
            ).fetchone()
            valid = bool(row and row["active"] and row["role"] == portal_role)
            password_ok = verify_password(password, row["password_hash"] if row else DUMMY_PASSWORD_HASH)
            if not valid or not password_ok:
                raise AuthenticationError("Invalid username, password, or portal.")
            user = dict(row)
        user.pop("password_hash", None)
        return user

    @staticmethod
    def _validate_user_fields(username: str, full_name: str, role: str) -> None:
        if not USERNAME_RE.fullmatch(username.strip()):
            raise ValidationError("Username must be 3-32 letters, numbers, dots, dashes, or underscores.")
        if not full_name.strip():
            raise ValidationError("Full name is required.")
        if role not in ROLES:
            raise ValidationError("Invalid role.")

    def validate_username_available(self, username: str) -> None:
        """Check a proposed username before collecting the rest of a new profile."""
        username = username.strip()
        if not USERNAME_RE.fullmatch(username):
            raise ValidationError("Username must be 3-32 letters, numbers, dots, dashes, or underscores.")
        with self.db.connect() as connection:
            existing = connection.execute(
                "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE LIMIT 1", (username,)
            ).fetchone()
        if existing:
            raise ValidationError("Username already exists.")

    def create_user(
        self,
        actor_id: int,
        username: str,
        full_name: str,
        role: str,
        password: str,
        supervisor_id: int | None = None,
    ) -> dict[str, Any]:
        self._validate_user_fields(username, full_name, role)
        if role == "Admin" and supervisor_id is not None:
            raise ValidationError("An Admin cannot have a reporting supervisor.")
        timestamp = now_iso()
        try:
            with self.db.transaction() as connection:
                actor = self._require_user(connection, actor_id)
                self._require_active(actor)
                if actor["role"] != "Admin":
                    raise AuthorizationError("Only Admin can create user accounts.")
                supervisor = None
                if role != "Admin":
                    if supervisor_id is None:
                        raise ValidationError("A reporting supervisor is required for this role.")
                    supervisor = self._require_user(connection, supervisor_id)
                    self._require_active(supervisor)
                    new_rank = connection.execute("SELECT rank FROM roles WHERE name = ?", (role,)).fetchone()[0]
                    if supervisor["rank"] <= new_rank:
                        raise ValidationError("Supervisor must have a higher role than the new user.")
                cursor = connection.execute(
                    """INSERT INTO users(username, full_name, role, password_hash, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (username.strip(), full_name.strip(), role, hash_password(password), timestamp, timestamp),
                )
                new_id = cursor.lastrowid
                if supervisor:
                    connection.execute(
                        """INSERT INTO reporting_relationships(supervisor_id, subordinate_id, created_at)
                           VALUES (?, ?, ?)""",
                        (supervisor["id"], new_id, timestamp),
                    )
                self._audit(connection, actor_id, "create", "user", new_id, f"role={role}")
        except sqlite3.IntegrityError as exc:
            raise ValidationError("Username already exists or reporting relationship is invalid.") from exc
        return self.get_user(new_id)

    def get_user(self, user_id: int) -> dict[str, Any]:
        with self.db.connect() as connection:
            row = connection.execute(
                """SELECT u.id, u.username, u.full_name, u.role, u.active, u.gmail, u.phone,
                          u.active_hours, u.profile_picture, u.created_at, u.updated_at,
                          rr.supervisor_id, s.full_name AS supervisor_name
                   FROM users u
                   LEFT JOIN reporting_relationships rr ON rr.subordinate_id = u.id
                   LEFT JOIN users s ON s.id = rr.supervisor_id WHERE u.id = ?""",
                (user_id,),
            ).fetchone()
        if not row:
            raise NotFoundError("User not found.")
        return dict(row)

    def list_users(self, actor_id: int, include_inactive: bool = False) -> list[dict[str, Any]]:
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            condition = "" if include_inactive else "AND u.active = 1"
            if actor["role"] == "Admin":
                rows = connection.execute(
                    f"""SELECT u.id, u.username, u.full_name, u.role, u.active,
                               s.full_name AS supervisor_name
                        FROM users u LEFT JOIN reporting_relationships rr ON rr.subordinate_id = u.id
                        LEFT JOIN users s ON s.id = rr.supervisor_id WHERE 1=1 {condition}
                        ORDER BY CASE u.role WHEN 'Admin' THEN 1 WHEN 'HR' THEN 2 WHEN 'Manager' THEN 3 ELSE 4 END,
                                 u.full_name"""
                ).fetchall()
            else:
                rows = connection.execute(
                    f"""WITH RECURSIVE scope(id) AS (
                            SELECT ? UNION
                            SELECT rr.subordinate_id FROM reporting_relationships rr JOIN scope s ON rr.supervisor_id = s.id
                        ) SELECT u.id, u.username, u.full_name, u.role, u.active,
                                 sup.full_name AS supervisor_name
                          FROM users u JOIN scope ON scope.id = u.id
                          LEFT JOIN reporting_relationships rr ON rr.subordinate_id = u.id
                          LEFT JOIN users sup ON sup.id = rr.supervisor_id WHERE 1=1 {condition}
                          ORDER BY CASE u.role WHEN 'HR' THEN 1 WHEN 'Manager' THEN 2 ELSE 3 END, u.full_name""",
                    (actor_id,),
                ).fetchall()
        return [dict(row) for row in rows]

    def eligible_supervisors(self, role: str) -> list[dict[str, Any]]:
        if role not in ROLES:
            raise ValidationError("Invalid role.")
        with self.db.connect() as connection:
            rows = connection.execute(
                """SELECT u.id, u.full_name, u.role FROM users u JOIN roles ur ON ur.name = u.role
                   JOIN roles nr ON nr.name = ? WHERE u.active = 1 AND ur.rank > nr.rank
                   ORDER BY ur.rank, u.full_name""",
                (role,),
            ).fetchall()
        return [dict(row) for row in rows]

    def update_user_role_and_supervisor(
        self,
        actor_id: int,
        user_id: int,
        role: str,
        supervisor_id: int | None,
    ) -> dict[str, Any]:
        if role not in ROLES:
            raise ValidationError("Invalid role.")
        timestamp = now_iso()
        with self.db.transaction() as connection:
            actor = self._require_user(connection, actor_id)
            target = self._require_user(connection, user_id)
            self._require_active(actor)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can change roles and reporting relationships.")
            if actor_id == user_id and role != target["role"]:
                raise ValidationError("You cannot change your own Admin role.")
            new_rank = ROLE_RANK[role]
            child = connection.execute(
                """SELECT u.full_name, r.rank FROM reporting_relationships rr
                   JOIN users u ON u.id = rr.subordinate_id JOIN roles r ON r.name = u.role
                   WHERE rr.supervisor_id = ? AND r.rank >= ? LIMIT 1""",
                (user_id, new_rank),
            ).fetchone()
            if child:
                raise ValidationError(
                    f"Cannot assign role {role}: direct subordinate {child['full_name']} must have a lower role."
                )
            if role == "Admin":
                if supervisor_id is not None:
                    raise ValidationError("An Admin cannot have a reporting supervisor.")
            else:
                if supervisor_id is None:
                    raise ValidationError("A reporting supervisor is required for this role.")
                if supervisor_id == user_id:
                    raise ValidationError("A user cannot supervise themselves.")
                supervisor = self._require_user(connection, supervisor_id)
                self._require_active(supervisor)
                if supervisor["rank"] <= new_rank:
                    raise ValidationError("Supervisor must have a higher role than the user.")
            connection.execute(
                "UPDATE users SET role = ?, updated_at = ? WHERE id = ?",
                (role, timestamp, user_id),
            )
            connection.execute("DELETE FROM reporting_relationships WHERE subordinate_id = ?", (user_id,))
            if role != "Admin":
                connection.execute(
                    """INSERT INTO reporting_relationships(supervisor_id, subordinate_id, created_at)
                       VALUES (?, ?, ?)""",
                    (supervisor_id, user_id, timestamp),
                )
            self._audit(
                connection, actor_id, "update_hierarchy", "user", user_id,
                f"role={target['role']}->{role}; supervisor={supervisor_id}",
            )
        return self.get_user(user_id)

    def set_user_active(self, actor_id: int, user_id: int, active: bool) -> None:
        with self.db.transaction() as connection:
            actor = self._require_user(connection, actor_id)
            target = self._require_user(connection, user_id)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can change account access.")
            if actor_id == user_id and not active:
                raise ValidationError("You cannot deactivate your own account.")
            connection.execute(
                "UPDATE users SET active = ?, updated_at = ? WHERE id = ?",
                (int(active), now_iso(), user_id),
            )
            self._audit(connection, actor_id, "activate" if active else "deactivate", "user", user_id)

    def change_password(self, user_id: int, old_password: str, new_password: str) -> None:
        with self.db.transaction() as connection:
            user = self._require_user(connection, user_id)
            self._require_active(user)
            if not verify_password(old_password, user["password_hash"]):
                raise AuthenticationError("Current password is incorrect.")
            connection.execute(
                "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                (hash_password(new_password), now_iso(), user_id),
            )
            self._audit(connection, user_id, "change_password", "user", user_id)

    def _update_profile_value(self, user_id: int, field: str, value: str | None) -> dict[str, Any]:
        if field not in {"full_name", "gmail", "phone", "active_hours"}:
            raise ValueError("Unsupported profile field.")
        with self.db.transaction() as connection:
            user = self._require_user(connection, user_id)
            self._require_active(user)
            connection.execute(
                f"UPDATE users SET {field} = ?, updated_at = ? WHERE id = ?",
                (value, now_iso(), user_id),
            )
            self._audit(connection, user_id, "update_profile", "user", user_id, field)
        return self.get_user(user_id)

    def update_gmail(self, user_id: int, gmail: str) -> dict[str, Any]:
        gmail = gmail.strip().lower()
        if gmail and (len(gmail) > 254 or not GMAIL_RE.fullmatch(gmail)):
            raise ValidationError("Enter a valid @gmail.com address.")
        return self._update_profile_value(user_id, "gmail", gmail or None)

    def update_full_name(self, user_id: int, full_name: str) -> dict[str, Any]:
        full_name = full_name.strip()
        if not full_name:
            raise ValidationError("Full name is required.")
        return self._update_profile_value(user_id, "full_name", full_name)

    def update_phone(self, user_id: int, phone: str) -> dict[str, Any]:
        phone = re.sub(r"[\s()\-]", "", phone)
        if phone and not PHONE_RE.fullmatch(phone):
            raise ValidationError("Phone must contain 7-15 digits, optionally starting with +.")
        return self._update_profile_value(user_id, "phone", phone or None)

    def update_active_hours(self, user_id: int, start: str, end: str) -> dict[str, Any]:
        start, end = start.strip(), end.strip()
        if not HOURS_RE.fullmatch(start) or not HOURS_RE.fullmatch(end) or start == end:
            raise ValidationError("Active hours need different start and end times in HH:MM format.")
        return self._update_profile_value(user_id, "active_hours", f"{start}-{end}")

    def update_profile_picture(self, user_id: int, source: str | Path) -> dict[str, Any]:
        source_path = Path(source).expanduser()
        if isinstance(source, str) and not source_path.is_file():
            # Warp's copied paths may contain shell-escaped spaces or surrounding quotes.
            try:
                parts = shlex.split(source)
            except ValueError:
                parts = []
            if len(parts) == 1:
                source_path = Path(parts[0]).expanduser()
        try:
            if not source_path.is_file():
                raise ValidationError("Image file not found. Check the path and filename.")
            if source_path.stat().st_size > 5 * 1024 * 1024:
                raise ValidationError("Image file is larger than 5 MB.")
            data = source_path.read_bytes()
        except OSError as exc:
            raise ValidationError("Could not read that image file.") from exc
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            extension = ".png"
        elif data.startswith(b"\xff\xd8\xff"):
            extension = ".jpg"
        else:
            raise ValidationError("Profile pictures must be PNG or JPEG files.")
        try:
            with Image.open(BytesIO(data)) as picture:
                if picture.width * picture.height > 20_000_000:
                    raise ValidationError("Profile picture dimensions are too large.")
                picture.verify()
        except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
            raise ValidationError("Profile picture is not a valid image.") from exc
        folder = self.db.path.parent / "profile_pictures"
        folder.mkdir(parents=True, exist_ok=True)
        filename = f"{user_id}_{uuid4().hex}{extension}"
        destination = folder / filename
        try:
            destination.write_bytes(data)
            with self.db.transaction() as connection:
                user = self._require_user(connection, user_id)
                self._require_active(user)
                old_picture = user["profile_picture"]
                connection.execute(
                    "UPDATE users SET profile_picture = ?, updated_at = ? WHERE id = ?",
                    (f"profile_pictures/{filename}", now_iso(), user_id),
                )
                self._audit(connection, user_id, "update_profile_picture", "user", user_id)
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        if old_picture:
            old_path = (self.db.path.parent / old_picture).resolve()
            if old_path.parent == folder.resolve():
                old_path.unlink(missing_ok=True)
        return self.get_user(user_id)

    # ---------- tasks ----------
    def assignable_users(self, actor_id: int) -> list[dict[str, Any]]:
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            if actor["role"] == "Employee":
                return []
            if actor["role"] == "Admin":
                rows = connection.execute(
                    """SELECT u.id, u.username, u.full_name, u.role FROM users u JOIN roles r ON r.name = u.role
                       WHERE u.active = 1 AND r.rank < ? ORDER BY r.rank DESC, u.full_name""",
                    (actor["rank"],),
                ).fetchall()
            else:
                rows = connection.execute(
                    """WITH RECURSIVE scope(id) AS (
                           SELECT subordinate_id FROM reporting_relationships WHERE supervisor_id = ?
                           UNION ALL
                           SELECT rr.subordinate_id FROM reporting_relationships rr JOIN scope s ON rr.supervisor_id = s.id
                       ) SELECT u.id, u.username, u.full_name, u.role FROM users u
                         JOIN roles r ON r.name = u.role JOIN scope ON scope.id = u.id
                         WHERE u.active = 1 AND r.rank < ? ORDER BY r.rank DESC, u.full_name""",
                    (actor_id, actor["rank"]),
                ).fetchall()
        return [dict(row) for row in rows]

    def create_task(
        self,
        actor_id: int,
        assignee_id: int,
        title: str,
        description: str,
        priority: str,
        deadline: str,
    ) -> dict[str, Any]:
        title = title.strip()
        if not title:
            raise ValidationError("Task title is required.")
        if priority not in PRIORITIES:
            raise ValidationError("Priority must be Low, Medium, or High.")
        deadline_iso = parse_deadline(deadline)
        if datetime.fromisoformat(deadline_iso) <= datetime.now().astimezone():
            raise ValidationError("Deadline must be in the future.")
        timestamp = now_iso()
        with self.db.transaction() as connection:
            actor = self._require_user(connection, actor_id)
            assignee = self._require_user(connection, assignee_id)
            self._require_active(actor)
            self._require_active(assignee)
            self_assigned = actor_id == assignee_id
            if self_assigned:
                if actor["role"] == "Employee":
                    raise AuthorizationError("Employee users cannot create self-assigned tasks.")
            elif not self._can_oversee(connection, actor, assignee) or actor["rank"] <= assignee["rank"]:
                raise AuthorizationError("The assignee is outside your authorized lower-level scope.")
            cursor = connection.execute(
                """INSERT INTO tasks(title, description, assigner_id, assignee_id, priority, deadline,
                                     status, progress, created_at, updated_at, reward_eligible)
                   VALUES (?, ?, ?, ?, ?, ?, 'Pending', 0, ?, ?, ?)""",
                (title, description.strip(), actor_id, assignee_id, priority, deadline_iso,
                 timestamp, timestamp, int(not self_assigned)),
            )
            task_id = cursor.lastrowid
            connection.execute(
                """INSERT INTO task_history(task_id, actor_id, action, new_value, created_at)
                   VALUES (?, ?, 'Created', ?, ?)""",
                (task_id, actor_id, "Self-assigned" if self_assigned else "Delegated", timestamp),
            )
            if not self_assigned:
                self._notify(connection, assignee_id, "Task",
                             f"New task {task_code(task_id, actor['role'])} assigned: {title}", task_id)
            self._audit(connection, actor_id, "create", "task", task_id,
                        f"assignee={assignee_id}; reward_eligible={int(not self_assigned)}")
        return self.get_task(actor_id, task_id)

    @staticmethod
    def _notify(
        connection: sqlite3.Connection,
        user_id: int,
        kind: str,
        message: str,
        task_id: int | None = None,
    ) -> None:
        connection.execute(
            """INSERT INTO notifications(user_id, kind, message, related_task_id, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, kind, message, task_id, now_iso()),
        )

    def refresh_overdue_tasks(self) -> int:
        timestamp = now_iso()
        with self.db.transaction() as connection:
            rows = connection.execute(
                "SELECT id, assignee_id, title FROM tasks WHERE status IN ('Pending', 'In Progress') AND deadline < ?",
                (timestamp,),
            ).fetchall()
            for row in rows:
                connection.execute(
                    "UPDATE tasks SET status = 'Overdue', updated_at = ? WHERE id = ?",
                    (timestamp, row["id"]),
                )
                connection.execute(
                    """INSERT INTO task_history(task_id, actor_id, action, old_value, new_value, created_at)
                       VALUES (?, ?, 'Status changed automatically', 'Open', 'Overdue', ?)""",
                    (row["id"], row["assignee_id"], timestamp),
                )
                self._notify(connection, row["assignee_id"], "Deadline", f"Task overdue: {row['title']}", row["id"])
            return len(rows)

    def _require_task_access(
        self, connection: sqlite3.Connection, actor_id: int, task_id: int
    ) -> tuple[sqlite3.Row, sqlite3.Row]:
        actor = self._require_user(connection, actor_id)
        task = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise NotFoundError("Task not found.")
        assignee = self._require_user(connection, task["assignee_id"])
        if actor["role"] != "Admin" and actor_id not in (task["assigner_id"], task["assignee_id"]) and not self._can_oversee(
            connection, actor, assignee
        ):
            raise AuthorizationError("You cannot access this task.")
        return actor, task

    def get_task(self, actor_id: int, task_id: int) -> dict[str, Any]:
        self.refresh_overdue_tasks()
        with self.db.connect() as connection:
            self._require_task_access(connection, actor_id, task_id)
            row = connection.execute(
                """SELECT t.*, a.full_name AS assigner_name, a.role AS assigner_role,
                          e.full_name AS assignee_name,
                          COALESCE(rt.points, 0) AS reward_points
                   FROM tasks t JOIN users a ON a.id = t.assigner_id JOIN users e ON e.id = t.assignee_id
                   LEFT JOIN reward_transactions rt ON rt.task_id = t.id WHERE t.id = ?""",
                (task_id,),
            ).fetchone()
        result = dict(row)
        result["task_code"] = task_code(result["id"], result["assigner_role"])
        return result

    def list_tasks(self, actor_id: int, status: str | None = None) -> list[dict[str, Any]]:
        self.refresh_overdue_tasks()
        if status and status not in (*OPEN_STATUSES, *FINAL_STATUSES):
            raise ValidationError("Invalid task status filter.")
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            params: list[Any] = []
            if actor["role"] == "Admin":
                scope = "1 = 1"
            elif actor["role"] == "Employee":
                scope = "t.assignee_id = ?"
                params.append(actor_id)
            else:
                scope = """(t.assignee_id = ? OR t.assigner_id = ? OR t.assignee_id IN (
                    WITH RECURSIVE scope(id) AS (
                        SELECT subordinate_id FROM reporting_relationships WHERE supervisor_id = ?
                        UNION ALL SELECT rr.subordinate_id FROM reporting_relationships rr JOIN scope s ON rr.supervisor_id = s.id
                    ) SELECT id FROM scope))"""
                params.extend((actor_id, actor_id, actor_id))
            status_clause = ""
            if status:
                status_clause = " AND t.status = ?"
                params.append(status)
            rows = connection.execute(
                f"""SELECT t.id, t.title, t.assigner_id, t.assignee_id, t.priority, t.deadline, t.status, t.progress,
                           t.reward_eligible, a.full_name AS assigner_name, a.role AS assigner_role,
                           e.full_name AS assignee_name,
                           COALESCE(rt.points, 0) AS reward_points
                    FROM tasks t JOIN users a ON a.id = t.assigner_id JOIN users e ON e.id = t.assignee_id
                    LEFT JOIN reward_transactions rt ON rt.task_id = t.id
                    WHERE {scope}{status_clause}
                    ORDER BY CASE t.status WHEN 'Overdue' THEN 1 WHEN 'In Progress' THEN 2
                              WHEN 'Pending' THEN 3 ELSE 4 END, t.deadline""",
                params,
            ).fetchall()
        return [dict(row) | {"task_code": task_code(row["id"], row["assigner_role"])} for row in rows]

    def update_task_progress(self, actor_id: int, task_id: int, progress: int) -> dict[str, Any]:
        if progress < 0 or progress > 100:
            raise ValidationError("Progress must be between 0 and 100.")
        if progress == 100:
            return self.complete_task(actor_id, task_id)
        with self.db.transaction() as connection:
            _, task = self._require_task_access(connection, actor_id, task_id)
            if actor_id != task["assignee_id"]:
                raise AuthorizationError("Only the assignee can update task progress.")
            if task["status"] in FINAL_STATUSES:
                raise ValidationError("A completed task cannot be changed.")
            old = task["progress"]
            status = "In Progress" if progress > 0 else "Pending"
            if datetime.fromisoformat(task["deadline"]) < datetime.now().astimezone():
                status = "Overdue"
            timestamp = now_iso()
            connection.execute(
                "UPDATE tasks SET progress = ?, status = ?, updated_at = ? WHERE id = ?",
                (progress, status, timestamp, task_id),
            )
            connection.execute(
                """INSERT INTO task_history(task_id, actor_id, action, old_value, new_value, created_at)
                   VALUES (?, ?, 'Progress updated', ?, ?, ?)""",
                (task_id, actor_id, str(old), str(progress), timestamp),
            )
            self._audit(connection, actor_id, "update_progress", "task", task_id, f"{old}->{progress}")
        return self.get_task(actor_id, task_id)

    def complete_task(self, actor_id: int, task_id: int) -> dict[str, Any]:
        completed = datetime.now().astimezone()
        completed_iso = completed.isoformat(timespec="seconds")
        with self.db.transaction() as connection:
            _, task = self._require_task_access(connection, actor_id, task_id)
            if actor_id != task["assignee_id"]:
                raise AuthorizationError("Only the assignee can complete a task.")
            if task["status"] in FINAL_STATUSES:
                raise ValidationError("Task is already completed.")
            on_time = completed <= datetime.fromisoformat(task["deadline"])
            new_status = "Completed" if on_time else "Completed Late"
            connection.execute(
                """UPDATE tasks SET status = ?, progress = 100, completed_at = ?, updated_at = ?
                   WHERE id = ?""",
                (new_status, completed_iso, completed_iso, task_id),
            )
            points = 0
            if task["reward_eligible"] and on_time:
                try:
                    points = int(self._setting(connection, "on_time_reward_points", "10"))
                except ValueError:
                    points = 10
                if points > 0:
                    connection.execute(
                        """INSERT INTO reward_transactions(task_id, user_id, points, reason, created_at)
                           VALUES (?, ?, ?, 'Eligible task completed on time', ?)""",
                        (task_id, task["assignee_id"], points, completed_iso),
                    )
            connection.execute(
                """INSERT INTO task_history(task_id, actor_id, action, old_value, new_value, created_at)
                   VALUES (?, ?, 'Task completed', ?, ?, ?)""",
                (task_id, actor_id, task["status"], new_status, completed_iso),
            )
            if task["assigner_id"] != task["assignee_id"]:
                assigner_role = self._require_user(connection, task["assigner_id"])["role"]
                self._notify(connection, task["assigner_id"], "Task", f"Task {task_code(task_id, assigner_role)} completed: {task['title']}", task_id)
            self._audit(connection, actor_id, "complete", "task", task_id, f"status={new_status}; points={points}")
        return self.get_task(actor_id, task_id)

    def add_task_comment(self, actor_id: int, task_id: int, body: str) -> None:
        if not body.strip():
            raise ValidationError("Comment cannot be empty.")
        with self.db.transaction() as connection:
            _, task = self._require_task_access(connection, actor_id, task_id)
            timestamp = now_iso()
            connection.execute(
                "INSERT INTO task_comments(task_id, author_id, body, created_at) VALUES (?, ?, ?, ?)",
                (task_id, actor_id, body.strip(), timestamp),
            )
            connection.execute(
                "INSERT INTO task_history(task_id, actor_id, action, new_value, created_at) VALUES (?, ?, 'Comment added', ?, ?)",
                (task_id, actor_id, body.strip(), timestamp),
            )
            recipient = task["assignee_id"] if actor_id != task["assignee_id"] else task["assigner_id"]
            if recipient != actor_id:
                assigner_role = self._require_user(connection, task["assigner_id"])["role"]
                self._notify(connection, recipient, "Comment",
                             f"New comment on task {task_code(task_id, assigner_role)}", task_id)
            self._audit(connection, actor_id, "comment", "task", task_id)

    def task_timeline(self, actor_id: int, task_id: int) -> dict[str, list[dict[str, Any]]]:
        with self.db.connect() as connection:
            self._require_task_access(connection, actor_id, task_id)
            history = connection.execute(
                """SELECT h.*, u.full_name AS actor_name FROM task_history h JOIN users u ON u.id = h.actor_id
                   WHERE h.task_id = ? ORDER BY h.created_at, h.id""",
                (task_id,),
            ).fetchall()
            comments = connection.execute(
                """SELECT c.*, u.full_name AS author_name FROM task_comments c JOIN users u ON u.id = c.author_id
                   WHERE c.task_id = ? ORDER BY c.created_at, c.id""",
                (task_id,),
            ).fetchall()
        return {"history": [dict(row) for row in history], "comments": [dict(row) for row in comments]}

    # ---------- performance and reports ----------
    def performance(self, actor_id: int, target_id: int | None = None) -> dict[str, Any]:
        self.refresh_overdue_tasks()
        target_id = actor_id if target_id is None else target_id
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            target = self._require_user(connection, target_id)
            if not self._can_oversee(connection, actor, target):
                raise AuthorizationError("Performance data is outside your authorized scope.")
            row = connection.execute(
                """SELECT COUNT(*) AS total_assigned,
                          SUM(CASE WHEN status IN ('Completed','Completed Late') THEN 1 ELSE 0 END) AS completed,
                          SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                          SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress,
                          SUM(CASE WHEN status = 'Overdue' THEN 1 ELSE 0 END) AS overdue,
                          SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_on_time,
                          SUM(CASE WHEN status = 'Completed Late' THEN 1 ELSE 0 END) AS completed_late
                   FROM tasks WHERE assignee_id = ?""",
                (target_id,),
            ).fetchone()
            rewards = connection.execute(
                "SELECT COALESCE(SUM(points), 0) AS points FROM reward_transactions WHERE user_id = ?",
                (target_id,),
            ).fetchone()["points"]
        result = {key: (value or 0) for key, value in dict(row).items()}
        result.update({"user_id": target_id, "full_name": target["full_name"], "role": target["role"], "reward_points": rewards})
        result["completion_rate"] = round(result["completed"] * 100 / result["total_assigned"], 2) if result["total_assigned"] else 0.0
        result["on_time_rate"] = round(result["completed_on_time"] * 100 / result["completed"], 2) if result["completed"] else 0.0
        return result

    def team_performance(self, actor_id: int) -> list[dict[str, Any]]:
        self.refresh_overdue_tasks()
        actor = self.get_user(actor_id)
        actor_rank = ROLE_RANK[actor["role"]]
        users = [
            u for u in self.list_users(actor_id)
            if u["id"] != actor_id and ROLE_RANK[u["role"]] < actor_rank
        ]
        if not users:
            return []
        ids = [u["id"] for u in users]
        placeholders = ",".join("?" for _ in ids)
        with self.db.connect() as connection:
            rows = connection.execute(
                f"""SELECT u.id AS user_id, u.full_name, u.role,
                           COUNT(t.id)                                                           AS total_assigned,
                           SUM(CASE WHEN t.status IN ('Completed','Completed Late') THEN 1 ELSE 0 END) AS completed,
                           SUM(CASE WHEN t.status = 'Pending'     THEN 1 ELSE 0 END)            AS pending,
                           SUM(CASE WHEN t.status = 'In Progress' THEN 1 ELSE 0 END)            AS in_progress,
                           SUM(CASE WHEN t.status = 'Overdue'     THEN 1 ELSE 0 END)            AS overdue,
                           SUM(CASE WHEN t.status = 'Completed'   THEN 1 ELSE 0 END)            AS completed_on_time,
                           SUM(CASE WHEN t.status = 'Completed Late' THEN 1 ELSE 0 END)         AS completed_late,
                           COALESCE((SELECT SUM(rt.points) FROM reward_transactions rt
                                     WHERE rt.user_id = u.id), 0)                                AS reward_points
                    FROM users u
                    LEFT JOIN tasks t  ON t.assignee_id = u.id
                    WHERE u.id IN ({placeholders})
                    GROUP BY u.id, u.full_name, u.role
                    ORDER BY CASE u.role WHEN 'HR' THEN 1 WHEN 'Manager' THEN 2 ELSE 3 END, u.full_name""",
                ids,
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["completion_rate"] = (
                round(item["completed"] * 100 / item["total_assigned"], 2) if item["total_assigned"] else 0.0
            )
            item["on_time_rate"] = (
                round(item["completed_on_time"] * 100 / item["completed"], 2) if item["completed"] else 0.0
            )
            result.append(item)
        return result

    def role_performance(self, actor_id: int) -> list[dict[str, Any]]:
        grouped: dict[str, dict[str, Any]] = {}
        count_fields = (
            "total_assigned", "completed", "pending", "in_progress", "overdue",
            "completed_on_time", "completed_late", "reward_points",
        )
        for item in self.team_performance(actor_id):
            group = grouped.setdefault(
                item["role"], {"role": item["role"], "users": 0, **{field: 0 for field in count_fields}}
            )
            group["users"] += 1
            for field in count_fields:
                group[field] += item[field]
        for group in grouped.values():
            group["completion_rate"] = (
                round(group["completed"] * 100 / group["total_assigned"], 2)
                if group["total_assigned"] else 0.0
            )
            group["on_time_rate"] = (
                round(group["completed_on_time"] * 100 / group["completed"], 2)
                if group["completed"] else 0.0
            )
        return sorted(grouped.values(), key=lambda row: ROLE_RANK[row["role"]], reverse=True)

    def completion_trend(self, actor_id: int, days: int = 7) -> list[dict[str, Any]]:
        if days < 1 or days > 365:
            raise ValidationError("Trend period must be between 1 and 365 days.")
        users = self.list_users(actor_id)
        ids = [user["id"] for user in users]
        if not ids:
            ids = [actor_id]
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        placeholders = ",".join("?" for _ in ids)
        with self.db.connect() as connection:
            rows = connection.execute(
                f"""SELECT substr(completed_at, 1, 10) AS day, COUNT(*) AS completed
                    FROM tasks WHERE assignee_id IN ({placeholders}) AND completed_at IS NOT NULL
                    AND substr(completed_at, 1, 10) >= ? GROUP BY day ORDER BY day""",
                (*ids, start),
            ).fetchall()
        values = {row["day"]: row["completed"] for row in rows}
        return [
            {"day": (date.today() - timedelta(days=offset)).isoformat(),
             "completed": values.get((date.today() - timedelta(days=offset)).isoformat(), 0)}
            for offset in range(days - 1, -1, -1)
        ]

    @staticmethod
    def bar_chart(items: Iterable[tuple[str, int]], width: int = 30) -> str:
        values = list(items)
        maximum = max((value for _, value in values), default=0)
        lines = []
        for label, value in values:
            size = round(value / maximum * width) if maximum else 0
            lines.append(f"{label:<20} {'#' * size:<{width}} {value}")
        return "\n".join(lines)

    def export_performance_csv(self, actor_id: int, destination: str | Path) -> Path:
        rows = [self.performance(actor_id)] + self.team_performance(actor_id)
        target = Path(destination).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        fields = ["user_id", "full_name", "role", "total_assigned", "completed", "pending", "in_progress",
                  "overdue", "completed_on_time", "completed_late", "completion_rate", "on_time_rate", "reward_points"]
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        with self.db.transaction() as connection:
            self._audit(connection, actor_id, "export", "performance_report", details=str(target))
        return target

    # ---------- notes ----------
    def create_note(self, owner_id: int, title: str, description: str, pinned: bool = False) -> dict[str, Any]:
        if not title.strip():
            raise ValidationError("Note title is required.")
        timestamp = now_iso()
        with self.db.transaction() as connection:
            user = self._require_user(connection, owner_id)
            self._require_active(user)
            cursor = connection.execute(
                """INSERT INTO notes(owner_id, title, description, pinned, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (owner_id, title.strip(), description.strip(), int(pinned), timestamp, timestamp),
            )
            note_id = cursor.lastrowid
            self._audit(connection, owner_id, "create", "note", note_id)
        return self.get_note(owner_id, note_id)

    def get_note(self, owner_id: int, note_id: int) -> dict[str, Any]:
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT * FROM notes WHERE id = ? AND owner_id = ?", (note_id, owner_id)
            ).fetchone()
        if not row:
            raise NotFoundError("Note not found.")
        return dict(row)

    def list_notes(self, owner_id: int, search: str = "") -> list[dict[str, Any]]:
        # Escape SQL LIKE special characters so user input is treated as a literal substring.
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        with self.db.connect() as connection:
            rows = connection.execute(
                """SELECT * FROM notes WHERE owner_id = ? AND (title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\')
                   ORDER BY pinned DESC, updated_at DESC""",
                (owner_id, pattern, pattern),
            ).fetchall()
        return [dict(row) for row in rows]

    def update_note(
        self, owner_id: int, note_id: int, title: str, description: str, pinned: bool
    ) -> dict[str, Any]:
        if not title.strip():
            raise ValidationError("Note title is required.")
        with self.db.transaction() as connection:
            row = connection.execute(
                "SELECT id FROM notes WHERE id = ? AND owner_id = ?", (note_id, owner_id)
            ).fetchone()
            if not row:
                raise NotFoundError("Note not found.")
            connection.execute(
                "UPDATE notes SET title = ?, description = ?, pinned = ?, updated_at = ? WHERE id = ?",
                (title.strip(), description.strip(), int(pinned), now_iso(), note_id),
            )
            self._audit(connection, owner_id, "update", "note", note_id)
        return self.get_note(owner_id, note_id)

    def delete_note(self, owner_id: int, note_id: int) -> None:
        with self.db.transaction() as connection:
            cursor = connection.execute("DELETE FROM notes WHERE id = ? AND owner_id = ?", (note_id, owner_id))
            if cursor.rowcount == 0:
                raise NotFoundError("Note not found.")
            self._audit(connection, owner_id, "delete", "note", note_id)

    # ---------- notifications and announcements ----------
    def approaching_deadlines(self, user_id: int, hours: int = 24) -> int:
        cutoff = (datetime.now().astimezone() + timedelta(hours=hours)).isoformat(timespec="seconds")
        current = now_iso()
        created = 0
        with self.db.transaction() as connection:
            rows = connection.execute(
                """SELECT id, title FROM tasks WHERE assignee_id = ? AND status IN ('Pending','In Progress')
                   AND deadline BETWEEN ? AND ?""",
                (user_id, current, cutoff),
            ).fetchall()
            for row in rows:
                exists = connection.execute(
                    """SELECT 1 FROM notifications WHERE user_id = ? AND related_task_id = ?
                       AND kind = 'Deadline approaching'""",
                    (user_id, row["id"]),
                ).fetchone()
                if not exists:
                    self._notify(connection, user_id, "Deadline approaching", f"Deadline approaching: {row['title']}", row["id"])
                    created += 1
        return created

    def list_notifications(self, user_id: int, unread_only: bool = False) -> list[dict[str, Any]]:
        self.approaching_deadlines(user_id)
        clause = "AND is_read = 0" if unread_only else ""
        with self.db.connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM notifications WHERE user_id = ? {clause} ORDER BY created_at DESC, id DESC",
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def mark_notification_read(self, user_id: int, notification_id: int) -> None:
        with self.db.transaction() as connection:
            cursor = connection.execute(
                "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
                (notification_id, user_id),
            )
            if cursor.rowcount == 0:
                raise NotFoundError("Notification not found.")

    def create_announcement(
        self, actor_id: int, title: str, body: str, target_role: str | None = None
    ) -> dict[str, Any]:
        if not title.strip() or not body.strip():
            raise ValidationError("Announcement title and body are required.")
        if target_role and target_role not in ROLES:
            raise ValidationError("Invalid target role.")
        with self.db.transaction() as connection:
            actor = self._require_user(connection, actor_id)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can publish announcements.")
            cursor = connection.execute(
                """INSERT INTO announcements(author_id, title, body, target_role, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (actor_id, title.strip(), body.strip(), target_role, now_iso()),
            )
            announcement_id = cursor.lastrowid
            recipients = connection.execute(
                "SELECT id FROM users WHERE active = 1 AND id <> ? AND (? IS NULL OR role = ?)",
                (actor_id, target_role, target_role),
            ).fetchall()
            for recipient in recipients:
                self._notify(connection, recipient["id"], "Announcement",
                             f"New announcement: {title.strip()}")
            self._audit(connection, actor_id, "publish", "announcement", announcement_id,
                        f"target={target_role or 'All'}")
        return self.get_announcement(actor_id, announcement_id)

    def get_announcement(self, user_id: int, announcement_id: int) -> dict[str, Any]:
        with self.db.connect() as connection:
            user = self._require_user(connection, user_id)
            row = connection.execute(
                """SELECT a.*, u.full_name AS author_name FROM announcements a JOIN users u ON u.id = a.author_id
                   WHERE a.id = ? AND a.active = 1
                     AND (a.target_role IS NULL OR a.target_role = ? OR ? = 'Admin')""",
                (announcement_id, user["role"], user["role"]),
            ).fetchone()
        if not row:
            raise NotFoundError("Announcement not found.")
        return dict(row)

    def list_announcements(self, user_id: int) -> list[dict[str, Any]]:
        with self.db.connect() as connection:
            user = self._require_user(connection, user_id)
            rows = connection.execute(
                """SELECT a.*, u.full_name AS author_name,
                          CASE WHEN ar.user_id IS NULL THEN 0 ELSE 1 END AS is_read
                   FROM announcements a JOIN users u ON u.id = a.author_id
                   LEFT JOIN announcement_reads ar ON ar.announcement_id = a.id AND ar.user_id = ?
                   WHERE a.active = 1 AND (a.target_role IS NULL OR a.target_role = ? OR ? = 'Admin')
                   ORDER BY a.created_at DESC, a.id DESC""",
                (user_id, user["role"], user["role"]),
            ).fetchall()
        return [dict(row) for row in rows]

    def mark_announcement_read(self, user_id: int, announcement_id: int) -> None:
        self.get_announcement(user_id, announcement_id)
        with self.db.transaction() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO announcement_reads(announcement_id, user_id, read_at) VALUES (?, ?, ?)",
                (announcement_id, user_id, now_iso()),
            )

    # ---------- settings, audit, backup ----------
    def set_reward_points(self, actor_id: int, points: int) -> None:
        if points <= 0 or points > 10000:
            raise ValidationError("Reward points must be between 1 and 10000.")
        with self.db.transaction() as connection:
            actor = self._require_user(connection, actor_id)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can configure reward rules.")
            connection.execute(
                """INSERT INTO system_settings(key, value, updated_at) VALUES ('on_time_reward_points', ?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
                (str(points), now_iso()),
            )
            self._audit(connection, actor_id, "configure", "reward_rule", details=f"points={points}")

    def get_reward_points(self) -> int:
        with self.db.connect() as connection:
            return int(self._setting(connection, "on_time_reward_points", "10"))

    def audit_logs(self, actor_id: int, limit: int = 100) -> list[dict[str, Any]]:
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can view audit logs.")
            rows = connection.execute(
                """SELECT a.*, u.full_name AS actor_name FROM audit_logs a
                   LEFT JOIN users u ON u.id = a.actor_id ORDER BY a.created_at DESC, a.id DESC LIMIT ?""",
                (max(1, min(limit, 1000)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_backup(self, actor_id: int, destination: str | Path) -> Path:
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can create system backups.")
        try:
            target = self.db.backup(destination)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        valid, message = self.db.validate_database(target)
        if not valid:
            target.unlink(missing_ok=True)
            raise ValidationError(message)
        with self.db.transaction() as connection:
            self._audit(connection, actor_id, "backup", "database", details=str(target))
        return target

    def restore_backup(self, actor_id: int, source: str | Path) -> None:
        source_path = Path(source).resolve()
        if source_path == self.db.path:
            raise ValidationError("Restore source must differ from the live database.")
        valid, message = self.db.validate_database(source)
        if not valid:
            raise ValidationError(message)
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can restore system backups.")
        with closing(sqlite3.connect(source_path)) as backup, closing(sqlite3.connect(self.db.path)) as destination:
            backup.backup(destination)
        with self.db.transaction() as connection:
            restored_actor = connection.execute("SELECT id FROM users WHERE id = ?", (actor_id,)).fetchone()
            self._audit(
                connection, actor_id if restored_actor else None, "restore", "database", details=str(source_path)
            )

    def system_summary(self, actor_id: int) -> dict[str, Any]:
        with self.db.connect() as connection:
            actor = self._require_user(connection, actor_id)
            if actor["role"] != "Admin":
                raise AuthorizationError("Only Admin can view the organization summary.")
            return {
                "active_users": connection.execute("SELECT COUNT(*) FROM users WHERE active = 1").fetchone()[0],
                "tasks": connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
                "reward_points": connection.execute("SELECT COALESCE(SUM(points),0) FROM reward_transactions").fetchone()[0],
                "notes": connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
            }
