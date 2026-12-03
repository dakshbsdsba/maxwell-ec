"""Parameter validation helpers for the local simulation UI."""

from __future__ import annotations

import math


def number(params: dict, key: str, default: float, low: float, high: float) -> float:
    """Read a finite float from ``params`` and enforce its range."""
    try:
        value = float(params.get(key, default))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a number") from exc
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{key} must lie in [{low}, {high}]")
    return value


def integer(params: dict, key: str, default: int, low: int, high: int) -> int:
    """Read an integer from ``params`` and enforce its range."""
    return int(round(number(params, key, float(default), low, high)))
