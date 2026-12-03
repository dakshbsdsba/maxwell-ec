"""Portfolio experiment orchestration with progress bars."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np

from . import figures_growth, figures_portfolio
from .analytics import excess_growth, expected_log_growth, simulate_with_costs
from .portfolio import (
    MarketConfig,
    MarketResult,
    RoundTrip,
    simulate_market,
    two_asset_round_trip,
)
from .progress import ProgressBar, progress_callback


def _cost_grid(
    config: MarketConfig,
    intervals: tuple[int, ...],
    cost_rates: tuple[float, ...],
    n_seeds: int,
    on_cell=None,
) -> list[list[float]]:
    """Return mean annualized growth for every cost and interval pair."""
    grid = []
    total = len(intervals) * len(cost_rates)
    done = 0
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
            done += 1
            if on_cell is not None:
                on_cell(done, total)
        grid.append(row)
    return grid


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


def _market_pair_with_bars(config: MarketConfig, show_progress: bool):
    """Run both markets with one progress bar each."""
    market_bar = ProgressBar(2_000, "Market zero log") if show_progress else None
    market = simulate_market(
        config, n_paths=2_000, on_path=progress_callback(market_bar)
    )
    if market_bar is not None:
        market_bar.close()
    arithmetic_bar = ProgressBar(2_000, "Market zero arith") if show_progress else None
    arithmetic = replace(config, drift="zero_arithmetic")
    arithmetic_market = simulate_market(
        arithmetic, n_paths=2_000, on_path=progress_callback(arithmetic_bar)
    )
    if arithmetic_bar is not None:
        arithmetic_bar.close()
    return market, arithmetic_market, two_asset_round_trip()


def _cost_grid_with_bar(
    config: MarketConfig,
    intervals: tuple[int, ...],
    cost_rates: tuple[float, ...],
    n_seeds: int,
    show_progress: bool,
) -> list[list[float]]:
    """Run the cost grid with a progress bar."""
    bar = (
        ProgressBar(len(intervals) * len(cost_rates), "Cost scan")
        if show_progress
        else None
    )
    grid = _cost_grid(
        config,
        intervals,
        cost_rates,
        n_seeds,
        on_cell=progress_callback(bar),
    )
    if bar is not None:
        bar.close()
    return grid


def _plot_portfolio_figures(
    market,
    arithmetic_market,
    round_trip,
    correlation_curve,
    asset_count_curve,
    cost_grid,
    intervals,
    cost_rates,
    output_dir: Path,
    show_progress: bool,
) -> None:
    """Write both portfolio figure groups with a progress bar."""
    bar = ProgressBar(2, "Figures") if show_progress else None
    figures_portfolio.plot_portfolio(market, arithmetic_market, round_trip, output_dir)
    if bar is not None:
        bar.update(1)
    figures_growth.plot_growth(
        market,
        correlation_curve,
        asset_count_curve,
        cost_grid,
        intervals,
        cost_rates,
        output_dir,
    )
    if bar is not None:
        bar.update(2)
        bar.close()


def run_portfolio(output_dir: Path, show_progress: bool = True) -> dict:
    """Run the market, controls, and cost scan.

    Args:
        output_dir: Directory for figures and the summary JSON.
        show_progress: Draw terminal progress bars with ETAs.
    """
    config = MarketConfig(
        n_steps=2_520, dt=1.0 / 252.0, volatilities=(0.4, 0.4), seed=0
    )
    market, arithmetic_market, round_trip = _market_pair_with_bars(
        config, show_progress
    )
    correlation_curve, asset_count_curve = _premium_curves(config)
    intervals = (1, 5, 21, 63, 252)
    cost_rates = (0.0, 0.0005, 0.001, 0.0025, 0.005)
    cost_grid = _cost_grid_with_bar(config, intervals, cost_rates, 50, show_progress)
    summary = _portfolio_summary(
        market,
        arithmetic_market,
        round_trip,
        config,
        intervals,
        cost_rates,
        cost_grid,
    )
    _plot_portfolio_figures(
        market,
        arithmetic_market,
        round_trip,
        correlation_curve,
        asset_count_curve,
        cost_grid,
        intervals,
        cost_rates,
        output_dir,
        show_progress,
    )
    return summary
