"""Figures for the Szilard engine simulation."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from .figure_style import BLUE, GREEN, GREY, ORANGE, prepare, save
from .szilard_sim import PistonResult


def _histogram(result: PistonResult, output_dir: Path) -> None:
    """Plot the distribution of work from the piston simulation."""
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    ax.hist(
        result.work,
        bins=40,
        density=True,
        color=BLUE,
        alpha=0.72,
        edgecolor="white",
    )
    ax.axvline(
        result.mean_work,
        color=GREY,
        linewidth=1.6,
        label=f"measured mean {result.mean_work:.3f}",
    )
    ax.axvline(
        result.exact_soft_wall,
        color=ORANGE,
        linestyle="--",
        linewidth=1.6,
        label=f"soft-wall exact {result.exact_soft_wall:.3f}",
    )
    ax.axvline(
        result.hard_wall_exact,
        color=GREEN,
        linestyle=":",
        linewidth=2.0,
        label=f"hard-wall $kT\\ln 2$ {result.hard_wall_exact:.3f}",
    )
    ax.set_xlabel("work extracted per cycle ($kT$)")
    ax.set_ylabel("probability density")
    ax.set_title("Szilard engine: work distribution over 600 cycles")
    ax.legend(loc="upper left")
    save(fig, output_dir / "fig_szilard_work_hist.png")


def _convergence(
    result: PistonResult,
    convergence: list[dict[str, float]],
    output_dir: Path,
) -> None:
    """Plot the hard-wall estimate against the protocol time."""
    times = [item["protocol_time"] for item in convergence]
    values = [item["hard_wall_estimate"] for item in convergence]
    errors = [item["stderr_work"] for item in convergence]
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    ax.errorbar(
        times,
        values,
        yerr=errors,
        marker="o",
        color=BLUE,
        capsize=4,
        label="measured, corrected to hard wall",
    )
    ax.axhline(
        result.hard_wall_exact,
        color=GREEN,
        linestyle=":",
        linewidth=2.0,
        label="$kT\\ln 2$",
    )
    ax.set_xlabel("protocol time (dimensionless)")
    ax.set_ylabel("work per cycle ($kT$)")
    ax.set_title("Szilard engine: finite-time convergence")
    ax.legend(loc="lower right")
    save(fig, output_dir / "fig_szilard_convergence.png")


def plot_szilard(
    result: PistonResult,
    convergence: list[dict[str, float]],
    output_dir: Path,
) -> None:
    """Write both Szilard figures."""
    prepare()
    _histogram(result, output_dir)
    _convergence(result, convergence, output_dir)
