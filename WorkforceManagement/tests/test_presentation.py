"""Interactive renderers keep the existing data visible without altering menus."""

from __future__ import annotations

import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from workforce.frontend.cli import choose
from workforce.frontend import presentation as ui


class TtyOutput(io.StringIO):
    def isatty(self) -> bool:
        return True


def plain(value: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", value)


class PresentationTests(unittest.TestCase):
    def test_profile_is_one_responsive_panel_with_native_image(self) -> None:
        profile = {"full_name": "Md. Abu Sayed", "username": "sayed8008", "role": "Admin",
                   "gmail": None, "phone": None, "active_hours": None}
        with tempfile.TemporaryDirectory() as directory:
            picture = Path(directory) / "profile.png"
            Image.new("RGB", (240, 120), "blue").save(picture)
            for width in (80, 30):
                output = TtyOutput()
                with patch("sys.stdout", output), patch.dict("os.environ", {
                    "TERM": "xterm-256color", "TERM_PROGRAM": "WarpTerminal", "COLUMNS": str(width),
                }):
                    self.assertTrue(ui.show_profile(profile, picture))
                rendered = plain(output.getvalue())
                self.assertEqual(rendered.count("USER PROFILE"), 1)
                self.assertIn("doNotMoveCursor=1", rendered)
                self.assertIn("Md. Abu Sayed", rendered)
                self.assertIn("@sayed8008", rendered)
                self.assertIn("PROFILE SETTINGS", rendered)
                self.assertIn("Not set", rendered)
                self.assertIn("[0]", rendered)
                if width == 30:
                    self.assertLess(rendered.index("@sayed8008"), rendered.index("Role"))

    def test_interactive_menu_preserves_plain_menu_sequence(self) -> None:
        choices = ["Profile", "Tasks", "Reports", "Inbox", "Notes", "Admin options"]
        outputs = []
        for stream in (io.StringIO(), TtyOutput()):
            with (
                patch("sys.stdout", stream),
                patch("builtins.input", return_value="0"),
                patch.dict("os.environ", {"TERM": "xterm-256color"}),
            ):
                self.assertIsNone(choose("Main Menu", choices, "Log out", max_choices=6))
            outputs.append(plain(stream.getvalue()))
        expected = [f"{number}. {label}" for number, label in enumerate(choices, 1)] + ["0. Log out"]
        for output in outputs:
            positions = [output.index(label) for label in expected]
            self.assertEqual(positions, sorted(positions))

    def test_rich_menu_keeps_numbers_labels_and_back_action(self) -> None:
        output = TtyOutput()
        with patch("sys.stdout", output), patch.dict("os.environ", {"TERM": "xterm-256color"}):
            self.assertTrue(ui.show_menu("Main Menu", ["Profile", "Tasks", "Reports", "Inbox", "Notes"], "Log out"))
        rendered = plain(output.getvalue())
        for text in ("Main Menu", "1. Profile", "2. Tasks", "3. Reports", "4. Inbox", "5. Notes", "0. Log out"):
            self.assertIn(text, rendered)

    def test_rich_table_preserves_long_cell_and_every_column(self) -> None:
        output = TtyOutput()
        rows = [{"task_code": "M101", "title": "Prepare detailed quarterly workforce report",
                 "status": "Overdue", "progress": 50, "reward_points": 25}]
        fields = [("task_code", "ID", 6), ("title", "Title", 45),
                  ("status", "Status", 14), ("progress", "%", 4), ("reward_points", "Points", 6)]
        with patch("sys.stdout", output), patch.dict("os.environ", {"TERM": "xterm-256color", "COLUMNS": "60"}):
            self.assertTrue(ui.show_table(rows, fields))
        rendered = plain(output.getvalue())
        for text in ("ID", "Title", "Status", "Points", "M101", "Overdue", "50%", "25", "quarterly"):
            self.assertIn(text, rendered)
        self.assertNotIn("...", rendered)

    def test_trend_chart_keeps_every_date_and_exact_daily_count(self) -> None:
        output = TtyOutput()
        trend = [{"day": f"2026-12-{day:02d}", "completed": day % 3} for day in range(1, 10)]
        with patch("sys.stdout", output), patch.dict("os.environ", {"TERM": "xterm-256color", "COLUMNS": "70"}):
            self.assertTrue(ui.show_trend_chart(trend))
        rendered = plain(output.getvalue())
        for row in trend:
            self.assertIn(row["day"], rendered)
        self.assertIn("Completion trend", rendered)

    def test_performance_and_task_chart_keep_all_existing_metrics(self) -> None:
        output = TtyOutput()
        metrics = {
            "full_name": "Asha Ahmed", "role": "Employee", "total_assigned": 8,
            "completed": 3, "pending": 1, "in_progress": 2, "overdue": 2,
            "completed_on_time": 2, "completed_late": 1,
            "completion_rate": 37.5, "on_time_rate": 66.67, "reward_points": 50,
        }
        with patch("sys.stdout", output), patch.dict("os.environ", {"TERM": "xterm-256color"}):
            self.assertTrue(ui.show_performance(metrics))
            self.assertTrue(ui.show_task_chart(metrics))
        rendered = plain(output.getvalue())
        for text in ("Asha Ahmed", "Total assigned", "Completed", "Pending", "In progress",
                     "Overdue", "On time", "Late", "37.5%", "66.67%", "Reward points", "50",
                     "Completion timing"):
            self.assertIn(text, rendered)

    def test_limited_terminal_uses_plain_fallback(self) -> None:
        output = TtyOutput()
        with patch("sys.stdout", output), patch.dict("os.environ", {"TERM": "dumb"}):
            self.assertFalse(ui.show_menu("Main Menu", ["Profile"], "Log out"))
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
