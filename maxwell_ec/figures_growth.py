"""Figures for the excess-growth curves and the transaction-cost scan."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .figure_style import BLUE, GREEN, ORANGE, prepare, save
from .portfolio import MarketResult


def _correlation_panel(
    ax: plt.Axes,
    market: MarketResult,
    correlation_curve: list[tuple[float, float]],
) -> None:
    """Plot excess growth against the common correlation."""
    horizon = market.config.n_steps * market.config.dt
    correlations = [item[0] for item in correlation_curve]
    premiums = [item[1] for item in correlation_curve]
    ax.plot(correlations, premiums, color=BLUE, linewidth=2.0)
    mean = market.rebalanced_log_growth.mean() / horizon
    error = (
        market.rebalanced_log_growth.std(ddof=1)
        / np.sqrt(market.rebalanced_log_growth.size)
        / horizon
    )
    ax.errorbar(
        [0.0],
        [mean],
        yerr=[error],
        marker="o",
        color=ORANGE,
        capsize=4,
        label="simulation",
    )
    ax.set_xlabel("asset correlation")
    ax.set_ylabel("excess growth per year")
    ax.set_title("Correlation reduces the harvest")
    ax.legend(loc="upper right")


def _asset_count_panel(
    ax: plt.Axes, asset_count_curve: list[tuple[int, float]]
) -> None:
    """Plot excess growth against the number of equal-weight assets."""
    counts = [item[0] for item in asset_count_curve]
    values = [item[1] for item in asset_count_curve]
    ax.plot(counts, values, marker="o", color=GREEN, linewidth=2.0)
    ax.set_xlabel("number of equal-weight assets")
    ax.set_ylabel("excess growth per year")
    ax.set_title("Diversification raises the harvest")


def _premium_curves(
    market: MarketResult,
    correlation_curve: list[tuple[float, float]],
    asset_count_curve: list[tuple[int, float]],
    output_dir: Path,
) -> None:
    """Plot excess growth against correlation and asset count."""
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.2))
    _correlation_panel(axes[0], market, correlation_curve)
    _asset_count_panel(axes[1], asset_count_curve)
    save(fig, output_dir / "fig_rebalancing_premium.png")


def _cost_curves(
    cost_grid: list[list[float]],
    intervals: tuple[int, ...],
    cost_rates: tuple[float, ...],
    output_dir: Path,
) -> None:
    """Plot annualized growth against rebalancing frequency and cost."""
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for column, cost_rate in enumerate(cost_rates):
        values = [row[column] for row in cost_grid]
        ax.plot(
            intervals,
            values,
            marker="o",
            linewidth=1.8,
            label=f"{cost_rate * 1e4:.0f} bp",
        )
    ax.set_xscale("log")
    ax.set_xlabel("rebalancing interval (trading days)")
    ax.set_ylabel("annualized log growth")
    ax.set_title("Transaction costs set a rebalancing speed limit")
    ax.legend(
        title="cost per turnover",
        loc="upper left",
        bbox_to_anchor=(1.02, 1.0),
        fontsize=9,
    )
    save(fig, output_dir / "fig_transaction_costs.png")


def plot_growth(
    market: MarketResult,
    correlation_curve: list[tuple[float, float]],
    asset_count_curve: list[tuple[int, float]],
    cost_grid: list[list[float]],
    intervals: tuple[int, ...],
    cost_rates: tuple[float, ...],
    output_dir: Path,
) -> None:
    """Write the premium and cost figures."""
    prepare()
    _premium_curves(market, correlation_curve, asset_count_curve, output_dir)
    _cost_curves(cost_grid, intervals, cost_rates, output_dir)
