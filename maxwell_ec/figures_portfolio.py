"""Figures for the synthetic market paths and drift comparison."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .figure_style import BLUE, GREEN, GREY, ORANGE, RED, prepare, save
from .portfolio import (
    MarketResult,
    RoundTrip,
    buy_and_hold_portfolio,
    rebalanced_portfolio,
    simulate_paths,
)


def _median_paths(
    config, n_paths: int = 200
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return median paths for the assets and both portfolio strategies."""
    prices = np.empty((n_paths, config.n_steps + 1, config.n_assets))
    rebalanced = np.empty((n_paths, config.n_steps + 1))
    buy_hold = np.empty((n_paths, config.n_steps + 1))
    for index in range(n_paths):
        path_config = replace(config, seed=config.seed + index)
        path = simulate_paths(path_config)
        prices[index] = path
        rebalanced[index] = rebalanced_portfolio(path, config.weights)
        buy_hold[index] = buy_and_hold_portfolio(path, config.weights)
    return (
        np.median(prices, axis=0),
        np.median(rebalanced, axis=0),
        np.median(buy_hold, axis=0),
    )


def _plot_median_paths(market: MarketResult, output_dir: Path) -> None:
    """Plot median paths of assets and both portfolio strategies."""
    config = market.config
    median_prices, median_rebalanced, median_buy_hold = _median_paths(config)
    years = np.arange(median_prices.shape[0]) * config.dt
    fig, ax = plt.subplots(figsize=(9.4, 4.6))
    ax.plot(
        years,
        median_prices[:, 0],
        color=GREY,
        linewidth=1.2,
        label="asset A, median",
    )
    ax.plot(
        years,
        median_prices[:, 1],
        color=ORANGE,
        linewidth=1.2,
        label="asset B, median",
    )
    ax.plot(
        years,
        median_rebalanced,
        color=BLUE,
        linewidth=2.2,
        label="rebalanced 50/50, median",
    )
    ax.plot(
        years,
        median_buy_hold,
        color=GREEN,
        linewidth=1.4,
        linestyle="--",
        label="buy and hold 50/50, median",
    )
    ax.set_xlabel("years")
    ax.set_ylabel("value, starting at one")
    ax.set_title("Median paths: rebalancing lifts the middle of the distribution")
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), fontsize=9)
    save(fig, output_dir / "fig_volatility_paths.png")


def _plot_round_trip(round_trip: RoundTrip, output_dir: Path) -> None:
    """Plot the exact two-period example where both assets end flat."""
    periods = np.arange(round_trip.prices.shape[0])
    initial_value = float(round_trip.prices[0] @ np.asarray(round_trip.weights))
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    ax.plot(
        periods,
        round_trip.prices[:, 0],
        marker="o",
        color=ORANGE,
        linewidth=1.8,
        label="asset A: 100, 200, 100",
    )
    ax.plot(
        periods,
        round_trip.prices[:, 1],
        marker="s",
        color=GREY,
        linewidth=1.8,
        label="asset B: 100, 50, 100",
    )
    ax.plot(
        periods,
        round_trip.rebalanced_values * initial_value,
        marker="D",
        color=BLUE,
        linewidth=2.4,
        label="rebalanced 50/50",
    )
    ax.set_xticks(periods)
    ax.set_xlabel("period")
    ax.set_ylabel("value")
    ax.set_title("Exact round trip: flat assets, growing portfolio")
    ax.legend(loc="upper left", fontsize=9)
    save(fig, output_dir / "fig_round_trip.png")


def _drift_values(
    market: MarketResult, arithmetic_market: MarketResult
) -> tuple[list[str], list[float], list[float]]:
    """Return labels and mean growth for both drift assumptions."""
    labels = ["assets", "buy and hold", "rebalanced"]
    zero_log = [
        market.asset_log_growth.mean(),
        market.buy_hold_log_growth.mean(),
        market.rebalanced_log_growth.mean(),
    ]
    zero_arithmetic = [
        arithmetic_market.asset_log_growth.mean(),
        arithmetic_market.buy_hold_log_growth.mean(),
        arithmetic_market.rebalanced_log_growth.mean(),
    ]
    return labels, zero_log, zero_arithmetic


def _plot_drift_bars(
    market: MarketResult,
    arithmetic_market: MarketResult,
    output_dir: Path,
) -> None:
    """Compare zero log drift with zero arithmetic drift."""
    labels, zero_log, zero_arithmetic = _drift_values(market, arithmetic_market)
    positions = np.arange(len(labels))
    width = 0.36
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    ax.bar(
        positions - width / 2,
        zero_log,
        width,
        color=BLUE,
        label="zero log drift",
    )
    ax.bar(
        positions + width / 2,
        zero_arithmetic,
        width,
        color=RED,
        label="zero arithmetic drift",
    )
    ax.axhline(0.0, color="#222222", linewidth=1.0)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    ax.set_ylabel("mean terminal log growth")
    ax.set_title("The definition of zero average return matters")
    ax.legend(loc="upper left")
    save(fig, output_dir / "fig_drift_comparison.png")


def _plot_growth_histograms(market: MarketResult, output_dir: Path) -> None:
    """Plot terminal log growth for assets and portfolios."""
    horizon = market.config.n_steps * market.config.dt
    series = [
        (
            market.asset_log_growth.ravel(),
            GREY,
            "individual assets",
            1.8,
        ),
        (market.buy_hold_log_growth, GREEN, "buy and hold", 1.8),
        (market.rebalanced_log_growth, BLUE, "rebalanced", 2.2),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for values, color, label, width in series:
        ax.hist(
            values,
            bins=50,
            density=True,
            histtype="step",
            color=color,
            linewidth=width,
            label=label,
        )
    ax.axvline(0.0, color="#222222", linewidth=1.2)
    ax.axvline(
        market.rebalanced_log_growth.mean(),
        color=BLUE,
        linewidth=1.6,
        linestyle="--",
        label=f"rebalanced mean {market.rebalanced_log_growth.mean():.2f}",
    )
    ax.set_xlabel(f"terminal log growth over {horizon:.0f} years")
    ax.set_ylabel("probability density")
    ax.set_title("Zero log drift: rebalancing shifts the distribution right")
    ax.legend(loc="upper right", fontsize=9)
    save(fig, output_dir / "fig_volatility_growth.png")


def plot_portfolio(
    market: MarketResult,
    arithmetic_market: MarketResult,
    round_trip: RoundTrip,
    output_dir: Path,
) -> None:
    """Write the path, round-trip, drift, and histogram figures."""
    prepare()
    _plot_median_paths(market, output_dir)
    _plot_round_trip(round_trip, output_dir)
    _plot_drift_bars(market, arithmetic_market, output_dir)
    _plot_growth_histograms(market, output_dir)
