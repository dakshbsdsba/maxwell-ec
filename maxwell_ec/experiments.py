"""Run the three experiments and write figures plus machine-readable summaries."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

from . import figures_ratchet, figures_szilard
from .entropy_audit import ideal_cycle_audit
from .experiments_portfolio import run_portfolio
from .progress import ProgressBar
from .ratchet import RatchetConfig, record_trajectory, simulate_ratchet
from .szilard import simulate_cycles
from .szilard_sim import PistonConfig, simulate_piston


def _stage_dicts(kT: float) -> list[dict[str, float | str]]:
    """Return the ideal entropy audit as plain dictionaries."""
    return [
        {
            "name": stage.name,
            "delta_s_gas": stage.delta_s_gas,
            "delta_s_memory": stage.delta_s_memory,
            "delta_s_environment": stage.delta_s_environment,
            "work": stage.work,
            "heat": stage.heat,
            "total_entropy_change": stage.total_entropy_change,
        }
        for stage in ideal_cycle_audit(kT)
    ]


def _progress_callback(bar: ProgressBar | None, offset: int = 0):
    """Return a progress callback with an optional offset, or None."""
    if bar is None:
        return None
    return lambda done, total: bar.update(offset + done)


def _convergence_scan(
    main_config: PistonConfig, show_progress: bool
) -> list[dict[str, float]]:
    """Run the three finite-time convergence simulations."""
    bar = ProgressBar(3, "Convergence") if show_progress else None
    rows = []
    for index, n_steps in enumerate((25_000, 50_000, 100_000)):
        config = replace(main_config, n_steps=n_steps, n_cycles=300)
        result = simulate_piston(config)
        rows.append(
            {
                "protocol_time": n_steps * config.dt,
                "mean_work": result.mean_work,
                "stderr_work": result.standard_error,
                "hard_wall_estimate": result.hard_wall_estimate,
            }
        )
        if bar is not None:
            bar.update(index + 1)
    if bar is not None:
        bar.close()
    return rows


def run_szilard(output_dir: Path, show_progress: bool = True) -> dict:
    """Run the piston simulation and the cycle accounting.

    Args:
        output_dir: Directory for figures and the summary JSON.
        show_progress: Draw a terminal progress bar with an ETA.

    Returns:
        A dictionary with the main run, a convergence scan, and the cycle
        accounting.
    """
    main_config = PistonConfig()
    main_bar = (
        ProgressBar(main_config.n_steps, "Szilard piston") if show_progress else None
    )
    main = simulate_piston(main_config, on_step=_progress_callback(main_bar))
    if main_bar is not None:
        main_bar.close()
    convergence = _convergence_scan(main_config, show_progress)
    clean = simulate_cycles(20_000, main_config.kT, 0.0, seed=1)
    noisy = simulate_cycles(20_000, main_config.kT, 0.1, seed=1)
    summary = {
        "main": main.summary(),
        "convergence": convergence,
        "cycle_accounting": {
            "clean": clean.summary(),
            "noisy": noisy.summary(),
            "audit": _stage_dicts(main_config.kT),
        },
    }
    figures_szilard.plot_szilard(main, convergence, output_dir)
    return summary


def _ratchet_scan(base: RatchetConfig, periods, bar):
    """Run the period scan and update the progress bar."""
    scan = []
    for index, period in enumerate(periods):
        config = replace(base, period=period, seed=base.seed + index)
        scan.append(simulate_ratchet(config))
        if bar is not None:
            bar.update(index + 1, f"period {period:g}")
    return scan


def _ratchet_controls(base: RatchetConfig, periods, bar):
    """Run the three control experiments and update the bar."""
    controls = [
        ("static on", replace(base, mode="on")),
        ("static off", replace(base, mode="off")),
        ("symmetric", replace(base, potential="symmetric")),
    ]
    results = []
    for offset, (label, config) in enumerate(controls, start=1):
        results.append(simulate_ratchet(config))
        if bar is not None:
            bar.update(len(periods) + offset, label)
    return tuple(results)


def run_ratchet(output_dir: Path, show_progress: bool = True) -> dict:
    """Run the flashing ratchet scan and the control experiments.

    Args:
        output_dir: Directory for figures and the summary JSON.

    Returns:
        A dictionary with the period scan and the control currents.
    """
    base = RatchetConfig(n_particles=2_000, n_cycles=100)
    periods = (0.02, 0.05, 0.1, 0.2, 0.5, 1.0)
    total = len(periods) + 4
    bar = ProgressBar(total, "Ratchet") if show_progress else None
    scan = _ratchet_scan(base, periods, bar)
    static_on, static_off, symmetric = _ratchet_controls(base, periods, bar)
    trajectory = record_trajectory(replace(base, n_cycles=2), n_particles=3)
    if bar is not None:
        bar.update(total, "trajectory")
        bar.close()
    summary = {
        "scan": [
            {
                "period": result.config.period,
                "current": result.current,
                "stderr": result.current_stderr,
            }
            for result in scan
        ],
        "static_on": static_on.current,
        "static_off": static_off.current,
        "symmetric_flashing": symmetric.current,
    }
    figures_ratchet.plot_ratchet(
        scan, static_on, static_off, symmetric, trajectory, output_dir
    )
    return summary


def run_all(output_dir: Path, show_progress: bool = True) -> dict:
    """Run every experiment and write ``summary.json``.

    Args:
        output_dir: Directory for figures and the summary JSON.
        show_progress: Draw terminal progress bars with ETAs.

    Returns:
        The combined summary dictionary.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    if show_progress:
        print("\n=== Szilard engine ===", file=sys.stderr)
    szilard = run_szilard(output_dir, show_progress)
    if show_progress:
        print("\n=== Flashing ratchet ===", file=sys.stderr)
    ratchet = run_ratchet(output_dir, show_progress)
    if show_progress:
        print("\n=== Portfolio ===", file=sys.stderr)
    portfolio = run_portfolio(output_dir, show_progress)
    summary = {
        "szilard": szilard,
        "ratchet": ratchet,
        "portfolio": portfolio,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary
