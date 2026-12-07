"""Small native inline profile images for compatible terminals."""

from __future__ import annotations

import base64
import os
import sys
from io import BytesIO
from pathlib import Path
from typing import Mapping, TextIO

from PIL import Image, ImageOps


AVATAR_SIZE = (120, 120)


def supports_inline_images(stream: TextIO, environment: Mapping[str, str]) -> bool:
    """Use iTerm2 images only in a direct Warp session on Linux."""
    return (
        sys.platform.startswith("linux")
        and stream.isatty()
        and environment.get("TERM_PROGRAM") == "WarpTerminal"
        and not any(environment.get(key) for key in ("TMUX", "STY", "SSH_CONNECTION", "SSH_TTY"))
    )


def render_profile_picture(
    path: str | Path,
    *,
    stream: TextIO | None = None,
    environment: Mapping[str, str] | None = None,
) -> bool:
    """Write a 120px square avatar inline; return False if unsupported."""
    output_stream = stream if stream is not None else sys.stdout
    current_environment = environment if environment is not None else os.environ
    if not supports_inline_images(output_stream, current_environment):
        return False

    with Image.open(path) as original:
        avatar = ImageOps.fit(
            ImageOps.exif_transpose(original).convert("RGBA"),
            AVATAR_SIZE,
            method=Image.Resampling.LANCZOS,
        )
        buffer = BytesIO()
        avatar.save(buffer, format="PNG", optimize=True)
    png = buffer.getvalue()
    payload = base64.b64encode(png).decode("ascii")
    output_stream.write(
        f"\x1b]1337;File=inline=1;size={len(png)};width=120px;height=120px;"
        f"preserveAspectRatio=1:{payload}\x07\n"
    )
    output_stream.flush()
    return True
