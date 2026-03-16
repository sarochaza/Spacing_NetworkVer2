"""Terminal logger helpers for the backend simulation.

This file is intentionally small and self-contained:
- All terminal formatting lives here.
- A global print lock prevents overlapping logs from async tasks.
- Helper functions give the backend colorful, readable output.
"""

from __future__ import annotations

import threading
import time

LOCK = threading.Lock()

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
WHITE = "\033[97m"

BG_GREEN = "\033[42m"
BG_BLUE = "\033[44m"
BG_MAGENTA = "\033[45m"
BG_CYAN = "\033[46m"
BG_YELLOW = "\033[43m"


def iso_now() -> str:
    """Return current local time in HH:MM:SS format for logs."""
    return time.strftime("%H:%M:%S")


def banner(title: str, color: str = BG_BLUE) -> None:
    """Print a highlighted banner line to separate major sections."""
    with LOCK:
        print(f"\n{color}{WHITE}{BOLD}  {title}  {RESET}")


def log(prefix: str, message: str, color: str = WHITE) -> None:
    """Print one structured log line with a stable prefix column."""
    with LOCK:
        print(f"{DIM}[{iso_now()}]{RESET} {color}{BOLD}{prefix:<8}{RESET} {message}")


def color_for_state(state: str) -> str:
    """Choose a color based on telemetry severity / kind."""
    return {
        "nominal": GREEN,
        "warning": YELLOW,
        "emergency": RED,
        "science": CYAN,
        "media": MAGENTA,
    }.get(state, WHITE)
