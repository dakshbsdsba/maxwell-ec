"""Terminal progress bars with an estimated time to completion."""

from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass, field
from typing import TextIO


def format_duration(seconds: float) -> str:
    """Format a duration as ``MM:SS`` or ``HH:MM:SS``.

    Args:
        seconds: Duration in seconds. Negative or non-finite values are
            shown as ``--:--``.

    Returns:
        A compact duration string.
    """
    if not math.isfinite(seconds) or seconds < 0.0:
        return "--:--"
    total = int(round(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def render_bar(completed: int, total: int, width: int = 26) -> str:
    """Return the filled and empty bar characters.

    Args:
        completed: Completed units.
        total: Total units.
        width: Number of characters in the bar.

    Returns:
        A string of ``#`` and ``-`` characters.
    """
    if total <= 0:
        raise ValueError("total must be positive")
    fraction = min(1.0, max(0.0, completed / total))
    filled = int(round(width * fraction))
    return "#" * filled + "-" * (width - filled)


def progress_callback(bar: "ProgressBar | None", offset: int = 0):
    """Return a callback for a progress bar with an optional offset."""
    if bar is None:
        return None
    return lambda done, total: bar.update(offset + done)


@dataclass
class ProgressBar:
    """A terminal progress bar that reports percentage and ETA.

    The bar writes to ``stderr`` by default so a command's JSON output on
    ``stdout`` stays clean. On a terminal it redraws one line with a
    carriage return. When the stream is not a terminal it prints a line at
    each quarter of the run instead of flickering.
    """

    total: int
    label: str
    stream: TextIO = sys.stderr
    width: int = 26
    interactive: bool = field(default_factory=lambda: sys.stderr.isatty())
    _start: float = field(default_factory=time.monotonic)
    _last_print: float = 0.0
    _completed: int = 0
    _last_quarter: int = -1
    _closed: bool = False

    def __post_init__(self) -> None:
        """Validate the total and draw the initial state."""
        if self.total <= 0:
            raise ValueError("total must be positive")
        self.update(0)

    def update(self, completed: int, detail: str = "") -> None:
        """Update the bar.

        Args:
            completed: Number of completed units.
            detail: Optional short label for the current phase.
        """
        if self._closed:
            return
        self._completed = max(0, min(self.total, int(completed)))
        now = time.monotonic()
        percent = int(100 * self._completed / self.total)
        quarter = percent // 25
        if not self.interactive:
            if quarter == self._last_quarter and self._completed != self.total:
                return
            self._last_quarter = quarter
        elif now - self._last_print < 0.05 and self._completed != self.total:
            return
        self._last_print = now
        elapsed = now - self._start
        if self._completed > 0:
            eta = elapsed * (self.total - self._completed) / self._completed
        else:
            eta = float("inf")
        line = (
            f"{self.label:<18} [{render_bar(self._completed, self.total, self.width)}]"
            f" {percent:3d}%  {self._completed}/{self.total}"
            f"  ETA {format_duration(eta)}"
        )
        if detail:
            line += f"  {detail}"
        if self.interactive:
            self.stream.write("\r" + line + "    ")
        else:
            self.stream.write(line + "\n")
        self.stream.flush()

    def advance(self, amount: int = 1, detail: str = "") -> None:
        """Advance the bar by ``amount`` units."""
        self.update(self._completed + amount, detail)

    def close(self) -> None:
        """Finish the bar and move to a new line on a terminal."""
        if self._closed:
            return
        if self._completed < self.total:
            self.update(self.total)
        if self.interactive:
            self.stream.write("\n")
        self.stream.flush()
        self._closed = True
