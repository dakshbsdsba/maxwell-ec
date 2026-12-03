"""Figures for the flashing ratchet simulation."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from .figure_style import BLUE, GREEN, GREY, ORANGE, prepare, save
from .ratchet import RatchetResult, Trajectory


def _current_series(
    scan: list[RatchetResult],
) -> tuple[list[float], list[float], list[float]]:
    """Return periods, currents, and standard errors from a scan."""
    periods = [item.config.period for item in scan]
    currents = [item.current for item in scan]
    errors = [item.current_stderr for item in scan]
    return periods, currents, errors


def _add_controls(
    ax: plt.Axes,
    static_on: RatchetResult,
    static_off: RatchetResult,
    symmetric: RatchetResult,
) -> None:
    """Add the three control currents as horizontal lines."""
    ax.axhline(
        symmetric.current,
        color=ORANGE,
        linestyle="--",
        linewidth=1.4,
        label=f"symmetric, flashing ({symmetric.current:.3f})",
    )
    ax.axhline(
        static_on.current,
        color=GREY,
        linestyle=":",
        linewidth=1.4,
        label=f"static on ({static_on.current:.3f})",
    )
    ax.axhline(
        static_off.current,
        color=GREEN,
        linestyle="-.",
        linewidth=1.2,
        label=f"static off ({static_off.current:.3f})",
    )


def _plot_current(
    scan: list[RatchetResult],
    static_on: RatchetResult,
    static_off: RatchetResult,
    symmetric: RatchetResult,
    output_dir: Path,
) -> None:
    """Plot the current against the flashing period."""
    periods, currents, errors = _current_series(scan)
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    ax.errorbar(
        periods,
        currents,
        yerr=errors,
        marker="o",
        color=BLUE,
        capsize=4,
        label="asymmetric, flashing",
    )
    _add_controls(ax, static_on, static_off, symmetric)
    ax.set_xscale("log")
    ax.set_xlabel("flashing period (dimensionless)")
    ax.set_ylabel("mean current (periods per unit time)")
    ax.set_title("Brownian ratchet: current requires flashing and asymmetry")
    ax.legend(loc="upper right", fontsize=9)
    save(fig, output_dir / "fig_ratchet_current.png")


def _plot_trajectory(trajectory: Trajectory, output_dir: Path) -> None:
    """Plot a few particle trajectories with the on phases shaded."""
    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    for index in range(trajectory.position.shape[1]):
        ax.plot(
            trajectory.time,
            trajectory.position[:, index],
            linewidth=1.2,
            color=BLUE if index == 0 else GREY,
            alpha=0.9 if index == 0 else 0.6,
        )
    on = trajectory.potential_on.astype(float)
    ax.fill_between(
        trajectory.time,
        ax.get_ylim()[0],
        ax.get_ylim()[1],
        where=on > 0.5,
        color=ORANGE,
        alpha=0.08,
        step="mid",
    )
    ax.set_xlabel("time (dimensionless)")
    ax.set_ylabel("position (unwrapped periods)")
    ax.set_title("Flashing ratchet: trajectories and on phases")
    save(fig, output_dir / "fig_ratchet_trajectory.png")


def plot_ratchet(
    scan: list[RatchetResult],
    static_on: RatchetResult,
    static_off: RatchetResult,
    symmetric: RatchetResult,
    trajectory: Trajectory,
    output_dir: Path,
) -> None:
    """Write both ratchet figures."""
    prepare()
    _plot_current(scan, static_on, static_off, symmetric, output_dir)
    _plot_trajectory(trajectory, output_dir)
