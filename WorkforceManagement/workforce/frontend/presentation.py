"""Rich renderers for the existing numbered CLI; no application state lives here."""

from __future__ import annotations

import locale
import math
import os
import sys
from pathlib import Path
from typing import Any, Iterable, TextIO

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule
from rich.segment import ControlType, Segment
from rich.table import Table
from rich.text import Text

from .terminal_image import profile_picture_sequence, supports_inline_images


CYAN = "#22D3EE"
WHITE = "#E2E8F0"
SLATE = "#94A3B8"
GREEN = "#34D399"
BLUE = "#60A5FA"
AMBER = "#FBBF24"
RED = "#F87171"
PURPLE = "#C4B5FD"

STATUS_STYLES = {
    "Completed": GREEN,
    "Completed Late": AMBER,
    "In Progress": BLUE,
    "Pending": AMBER,
    "Overdue": RED,
}
PRIORITY_STYLES = {"High": RED, "Medium": AMBER, "Low": SLATE}
PROFILE_ACTIONS = ("Change profile picture", "Edit Gmail", "Edit phone number",
                   "Edit active hours", "Change password", "Change name")


def enabled(stream: TextIO | None = None) -> bool:
    """Keep noninteractive and limited terminals on the original plain renderer."""
    output = stream if stream is not None else sys.stdout
    encoding = getattr(output, "encoding", None) or locale.getpreferredencoding(False)
    return bool(output.isatty() and os.environ.get("TERM") != "dumb" and "utf" in encoding.lower())


def _console(stream: TextIO | None = None) -> Console:
    return Console(file=stream if stream is not None else sys.stdout, highlight=False, emoji=False,
                   color_system="auto", safe_box=True)


def show_brand() -> bool:
    if not enabled():
        return False
    _console().print(Panel.fit(Text("EMPlify", style=f"bold {CYAN}"),
                               border_style=CYAN, padding=(0, 2)))
    return True


def show_heading(title: str) -> bool:
    if not enabled():
        return False
    _console().rule(Text(title, style=f"bold {CYAN}"), style="dim")
    return True


def show_menu(title: str, choices: list[str], back_label: str) -> bool:
    if not enabled():
        return False
    lines = Text()
    for number, label in enumerate(choices, 1):
        lines.append(f" {number}. ", style=f"bold {CYAN}")
        lines.append(label, style=WHITE)
        lines.append("\n")
    lines.append(" 0. ", style=SLATE)
    lines.append(back_label, style=SLATE)
    _console().print(Panel.fit(lines, title=Text(title, style=f"bold {CYAN}"),
                               border_style="dim", padding=(0, 1)))
    return True


def show_message(message: str, kind: str = "info") -> bool:
    if not enabled():
        return False
    style = {"success": GREEN, "error": RED, "warning": AMBER, "info": SLATE}[kind]
    _console().print(Text(message, style=style))
    return True


def _cell(key: str, value: Any) -> Text:
    plain = "" if value is None else str(value)
    if key == "progress" and plain.isdigit():
        amount = max(0, min(100, int(plain)))
        filled = round(amount / 20)
        result = Text(f"{amount}% ", style=BLUE)
        result.append("━" * filled, style=BLUE)
        result.append("─" * (5 - filled), style=SLATE)
        return result
    style = STATUS_STYLES.get(plain, PRIORITY_STYLES.get(plain, WHITE))
    if key in {"reward_points", "points"}:
        style = PURPLE
    elif key in {"progress", "completion_rate", "on_time_rate"}:
        style = BLUE
    return Text(plain, style=style)


def show_table(rows: list[dict[str, Any]], fields: list[tuple[str, str, int]]) -> bool:
    if not enabled():
        return False
    if not rows:
        show_message("No records found.")
        return True
    numeric = {"id", "user_id", "progress", "reward_points", "points", "total_assigned",
               "completed", "overdue", "users", "completion_rate", "on_time_rate", "is_read", "active", "pinned"}
    tab = Table(box=box.SIMPLE_HEAD, show_edge=False, padding=(0, 1), expand=False,
                header_style=f"bold {CYAN}", border_style=SLATE)
    for key, label, suggested_width in fields:
        tab.add_column(label, justify="right" if key in numeric else "left",
                       max_width=max(11 if key == "progress" else suggested_width, len(label)),
                       overflow="fold")
    for row in rows:
        tab.add_row(*(_cell(key, row.get(key)) for key, _, _ in fields))
    _console().print(tab)
    return True


def show_fields(title: str, fields: list[tuple[str, Any]]) -> bool:
    if not enabled():
        return False
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style=SLATE, no_wrap=True)
    grid.add_column()
    for label, value in fields:
        grid.add_row(label + ":", _cell(label.lower().replace(" ", "_"), value if value not in (None, "") else "-"))
    _console().print(Panel(grid, title=Text(title, style=f"bold {CYAN}"),
                           border_style="dim", padding=(0, 1), expand=False))
    return True


class _InlineAvatar:
    """Reserve terminal cells for the existing Warp image inside a Rich grid."""

    def __init__(self, sequence: str) -> None:
        self.sequence = sequence

    def __rich_console__(self, console: Console, options: Any) -> Iterable[Segment]:
        yield Segment(self.sequence, control=((ControlType.CURSOR_FORWARD, 0),))
        yield Segment(" " * 18 + "\n")
        for _ in range(7):
            yield Segment(" " * 18 + "\n")


def _profile_avatar(picture_path: Path | None, *, width: int = 18,
                    allow_inline: bool = True) -> Any:
    if picture_path and picture_path.is_file():
        if allow_inline and supports_inline_images(sys.stdout, os.environ):
            try:
                return _InlineAvatar(profile_picture_sequence(picture_path, stay_in_place=True))
            except (OSError, ValueError):
                pass
        caption = "PHOTO SAVED\nWarp preview"
    else:
        caption = "NO PHOTO" if picture_path is None else "PHOTO MISSING"
    return Panel(Text(caption, style=SLATE, justify="center"), box=box.ROUNDED,
                 border_style=CYAN, width=width, height=8 if width >= 18 else 5,
                 padding=(2, 0) if width >= 18 else (0, 0))


def show_profile(profile: dict[str, Any], picture_path: Path | None,
                 notice: tuple[str, str] | None = None) -> bool:
    """Draw the complete profile screen in one responsive panel."""
    if not enabled():
        return False
    con = _console()
    con.clear()
    compact = con.width < 30
    details = Table.grid(padding=(0, 1))
    if compact:
        details.add_column(overflow="fold")
    else:
        details.add_column(width=12, no_wrap=True, style=SLATE)
        details.add_column(width=1, no_wrap=True, style=SLATE)
        details.add_column(style=WHITE, overflow="fold")
    for label, key in (("Role", "role"), ("Gmail", "gmail"),
                       ("Phone", "phone"), ("Active hours", "active_hours")):
        value = profile.get(key)
        value_style = GREEN if key == "role" and value == "Admin" else WHITE
        rendered_value = Text(str(value), style=value_style) if value else Text("Not set", style="dim")
        if compact:
            details.add_row(Text(label + ":", style=SLATE))
            details.add_row(rendered_value)
        else:
            details.add_row(label, ":", rendered_value)
    identity = Group(Text(str(profile["full_name"]), style="bold white"),
                     Text("@" + str(profile["username"]), style=CYAN),
                     Text(""), details)
    avatar = _profile_avatar(picture_path, width=min(18, max(10, con.width - 4)),
                             allow_inline=con.width >= 24)
    if con.width >= 62:
        top = Table.grid(padding=(0, 3))
        top.add_column(width=18, no_wrap=True)
        top.add_column(ratio=1)
        top.add_row(avatar, identity)
    else:
        top = Group(avatar, identity)
    actions = Table.grid(padding=(0, 1))
    actions.add_column(width=3, no_wrap=True)
    actions.add_column()
    for number, label in enumerate(PROFILE_ACTIONS, 1):
        actions.add_row(Text(f"[{number}]", style=CYAN), Text(label, style="bright_white"))
    actions.add_row(Text("[0]", style=SLATE), Text("Back to dashboard", style=SLATE))
    section_title = "SETTINGS" if con.width < 28 else "PROFILE SETTINGS"
    contents = [top, Rule(Text(section_title, style=f"bold {CYAN}"), style=CYAN), actions]
    if notice:
        message, kind = notice
        contents.append(Text(message, style=GREEN if kind == "success" else RED))
    con.print(Panel(Group(*contents), title=Text("USER PROFILE", style=f"bold {CYAN}"),
                    title_align="center", border_style=CYAN, box=box.ROUNDED,
                    padding=(0, 1) if con.width < 45 else (1, 2),
                    width=min(con.width, 78)))
    return True


def profile_prompt() -> str:
    if enabled():
        return Prompt.ask(Text("❯ Select an option", style=CYAN), console=_console()).strip()
    return input("Select an option: ").strip()


def show_performance(data: dict[str, Any]) -> bool:
    if not enabled():
        return False
    fields = [
        ("Total assigned", data["total_assigned"]), ("Completed", data["completed"]),
        ("Pending", data["pending"]), ("In progress", data["in_progress"]),
        ("Overdue", data["overdue"]), ("On time", data["completed_on_time"]),
        ("Late", data["completed_late"]), ("Completion rate", f"{data['completion_rate']}%"),
        ("On-time rate", f"{data['on_time_rate']}%"), ("Reward points", data["reward_points"]),
    ]
    return show_fields(f"Performance — {data['full_name']} ({data['role']})", fields)


def show_horizontal_chart(title: str, items: Iterable[tuple[str, int]], *, unit: str = "tasks") -> bool:
    if not enabled():
        return False
    values = list(items)
    con = _console()
    if not values:
        show_message("No records found.")
        return True
    maximum = max(value for _, value in values)
    label_width = min(max((len(label) for label, _ in values), default=1), 24)
    bar_width = max(8, min(36, con.width - label_width - 16))
    grid = Table.grid(padding=(0, 1))
    grid.add_column(min_width=label_width)
    grid.add_column()
    grid.add_column(justify="right")
    for label, value in values:
        length = max(1, round(value / maximum * bar_width)) if value and maximum else 0
        color = STATUS_STYLES.get(label, PURPLE if unit == "points" else BLUE)
        bar = Text("█" * length if value else "·", style=color if value else SLATE)
        grid.add_row(Text(label, style=WHITE), bar, Text(f"{value} {unit}", style=WHITE))
    con.print(Panel(grid, title=Text(title, style=f"bold {CYAN}"),
                    border_style="dim", padding=(0, 1), expand=False))
    return True


def show_task_chart(data: dict[str, Any]) -> bool:
    if not enabled():
        return False
    show_horizontal_chart("My tasks · status", [
        ("Completed", data["completed"]), ("Pending", data["pending"]),
        ("In Progress", data["in_progress"]), ("Overdue", data["overdue"]),
    ])
    show_horizontal_chart("Completion timing", [
        ("On-time", data["completed_on_time"]), ("Completed Late", data["completed_late"]),
    ])
    return True


def show_trend_chart(trend: list[dict[str, Any]]) -> bool:
    """Show every daily value in chronological, terminal-width-sized column groups."""
    if not enabled():
        return False
    if not trend:
        show_message("No records found.")
        return True
    con = _console()
    group_size = max(1, min(14, (con.width - 10) // 11))
    for start in range(0, len(trend), group_size):
        group = trend[start:start + group_size]
        peak = max(row["completed"] for row in group)
        height = min(6, max(1, peak))
        lines: list[Text] = []
        for level in range(height, 0, -1):
            threshold = math.ceil(peak * level / height) if peak else 0
            line = Text(f"{threshold:>3} │ ", style=SLATE)
            for row in group:
                filled = math.ceil(row["completed"] / peak * height) if peak else 0
                line.append("     █     " if filled >= level and row["completed"] else "           ",
                            style=BLUE)
            lines.append(line)
        axis = Text("  0 └" + "───────────" * len(group), style=SLATE)
        labels = Text("     " + "".join(f"{row['day']:<11}" for row in group), style=SLATE)
        counts = Text("     " + "".join(f"{row['completed']:^11}" for row in group), style=WHITE)
        lines.extend((axis, labels, counts))
        title = f"Completion trend · tasks/day · {group[0]['day']} to {group[-1]['day']}"
        con.print(Panel(Group(*lines), title=Text(title, style=f"bold {CYAN}"),
                        border_style="dim", padding=(0, 1), expand=False))
    return True
