"""Presentation seed regression checks."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from database.connection import Database
from backend.services import WorkforceService


class DemoSeedTests(unittest.TestCase):
    def test_seed_builds_isolated_reportable_demo_and_is_idempotent(self) -> None:
        script = Path(__file__).resolve().parents[1] / "scripts" / "seed_demo.py"
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "demo" / "emplify.db"
            command = [sys.executable, str(script), "--database", str(database)]
            first = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn("15 profiles, 50 tasks", first.stdout)
            service = WorkforceService(Database(database))
            admin = service.authenticate("DEMO.ADMIN", "DemoPass123!", "Admin")
            employee = service.authenticate("demo.asha", "DemoPass123!", "Employee")
            self.assertTrue((database.parent / "profile_pictures").is_dir())
            self.assertTrue((database.parent / "reports" / "team_performance.csv").is_file())
            self.assertTrue((database.parent / "reports" / "charts.txt").is_file())
            self.assertTrue(any(row["completed"] for row in service.completion_trend(admin["id"], 7)))
            self.assertTrue(any(row["reward_points"] for row in service.team_performance(admin["id"])))
            self.assertTrue(any(row["kind"] == "Announcement"
                                for row in service.list_notifications(employee["id"])))
            with service.db.connect() as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 15)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 50)
                self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            second = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn("Demo already exists", second.stdout)
            with service.db.connect() as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 50)


if __name__ == "__main__":
    unittest.main()
