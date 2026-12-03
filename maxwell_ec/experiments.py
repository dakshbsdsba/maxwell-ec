"""Run the three experiments and write figures plus machine-readable summaries."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from . import figures_growth, figures_portfolio, figures_ratchet, figures_szilard
from .analytics import (
    excess_growth,
    expected_log_growth,
    simulate_with_costs,
)
from .entropy_audit import ideal_cycle_audit
from .portfolio import (
    MarketConfig,
    MarketResult,
    RoundTrip,
    simulate_market,
    two_asset_round_trip,
)
from .ratchet import (
    RatchetConfig,
    record_trajectory,
    scan_periods,
    simulate_ratchet,
)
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


def run_szilard(output_dir: Path) -> dict:
    """Run the piston simulation and the cycle accounting.

    Args:
        output_dir: Directory for figures and the summary JSON.

    Returns:
        A dictionary with the main run, a convergence scan, and the cycle
        accounting.
    """
    main_config = PistonConfig()
    main = simulate_piston(main_config)
    convergence = []
    for n_steps in (25_000, 50_000, 100_000):
        config = replace(main_config, n_steps=n_steps, n_cycles=300)
        result = simulate_piston(config)
        convergence.append(
            {
                "protocol_time": n_steps * config.dt,
                "mean_work": result.mean_work,
                "stderr_work": result.standard_error,
                "hard_wall_estimate": result.hard_wall_estimate,
            }
        )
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


def run_ratchet(output_dir: Path) -> dict:
    """Run the flashing ratchet scan and the control experiments.

    Args:
        output_dir: Directory for figures and the summary JSON.

    Returns:
        A dictionary with the period scan and the control currents.
    """
    base = RatchetConfig(n_particles=2_000, n_cycles=100)
    periods = (0.02, 0.05, 0.1, 0.2, 0.5, 1.0)
    scan = scan_periods(periods, base)
    static_on = simulate_ratchet(replace(base, mode="on"))
    static_off = simulate_ratchet(replace(base, mode="off"))
    symmetric = simulate_ratchet(replace(base, potential="symmetric"))
    trajectory = record_trajectory(replace(base, n_cycles=2), n_particles=3)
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


def _cost_grid(
    config: MarketConfig,
    intervals: tuple[int, ...],
    cost_rates: tuple[float, ...],
    n_seeds: int,
) -> list[list[float]]:
    """Return mean annualized growth for every cost and interval pair."""
    grid = []
    for interval in intervals:
        row = []
        for cost_rate in cost_rates:
            growths = [
                simulate_with_costs(
                    config, cost_rate, interval, seed=seed
                ).annualized_growth
                for seed in range(n_seeds)
            ]
            row.append(float(np.mean(growths)))
        grid.append(row)
    return grid


def _market_pair(
    config: MarketConfig,
) -> tuple[MarketResult, MarketResult, RoundTrip]:
    """Return the zero-log and zero-arithmetic markets and the round trip."""
    market = simulate_market(config, n_paths=2_000)
    arithmetic = replace(config, drift="zero_arithmetic")
    arithmetic_market = simulate_market(arithmetic, n_paths=2_000)
    round_trip = two_asset_round_trip()
    return market, arithmetic_market, round_trip


def _premium_curves(
    config: MarketConfig,
) -> tuple[list[tuple[float, float]], list[tuple[int, float]]]:
    """Return the analytic correlation and asset-count curves."""
    correlations = np.linspace(-0.5, 1.0, 31)
    correlation_curve = [
        (
            float(rho),
            excess_growth(config.weights, config.volatilities, float(rho)),
        )
        for rho in correlations
    ]
    asset_count_curve = [
        (count, 0.5 * 0.4**2 * (1.0 - 1.0 / count)) for count in range(1, 11)
    ]
    return correlation_curve, asset_count_curve


def _theory(config: MarketConfig) -> dict[str, float]:
    """Return the closed-form growth values."""
    return {
        "excess_growth": excess_growth(
            config.weights, config.volatilities, config.correlation
        ),
        "expected_zero_log": expected_log_growth(
            config.weights,
            config.volatilities,
            config.correlation,
            "zero_log",
        ),
        "expected_zero_arithmetic": expected_log_growth(
            config.weights,
            config.volatilities,
            config.correlation,
            "zero_arithmetic",
        ),
    }


def _portfolio_summary(
    market: MarketResult,
    arithmetic_market: MarketResult,
    round_trip: RoundTrip,
    config: MarketConfig,
    intervals: tuple[int, ...],
    cost_rates: tuple[float, ...],
    cost_grid: list[list[float]],
) -> dict:
    """Return the portfolio summary dictionary."""
    return {
        "market": market.summary(),
        "zero_arithmetic": arithmetic_market.summary(),
        "round_trip": {
            "asset_total_returns": round_trip.asset_total_returns.tolist(),
            "rebalanced_total_return": round_trip.rebalanced_total_return,
            "rebalanced_log_growth_per_period": (
                round_trip.rebalanced_log_growth_per_period
            ),
        },
        "theory": _theory(config),
        "cost_scan": {
            "intervals": list(intervals),
            "cost_rates": list(cost_rates),
            "annualized_growth": cost_grid,
        },
    }


def run_portfolio(output_dir: Path) -> dict:
    """Run the market experiment, the controls, and the cost scan.

    Args:
        output_dir: Directory for figures and the summary JSON.

    Returns:
        A dictionary with the market results, exact example, theory, and
        cost scan.
    """
    config = MarketConfig(
        n_steps=2_520, dt=1.0 / 252.0, volatilities=(0.4, 0.4), seed=0
    )
    market, arithmetic_market, round_trip = _market_pair(config)
    correlation_curve, asset_count_curve = _premium_curves(config)
    intervals = (1, 5, 21, 63, 252)
    cost_rates = (0.0, 0.0005, 0.001, 0.0025, 0.005)
    cost_grid = _cost_grid(config, intervals, cost_rates, n_seeds=50)
    summary = _portfolio_summary(
        market,
        arithmetic_market,
        round_trip,
        config,
        intervals,
        cost_rates,
        cost_grid,
    )
    figures_portfolio.plot_portfolio(market, arithmetic_market, round_trip, output_dir)
    figures_growth.plot_growth(
        market,
        correlation_curve,
        asset_count_curve,
        cost_grid,
        intervals,
        cost_rates,
        output_dir,
    )
    return summary


def run_all(output_dir: Path) -> dict:
    """Run every experiment and write ``summary.json``.

    Args:
        output_dir: Directory for figures and the summary JSON.

    Returns:
        The combined summary dictionary.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "szilard": run_szilard(output_dir),
        "ratchet": run_ratchet(output_dir),
        "portfolio": run_portfolio(output_dir),
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary
