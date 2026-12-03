"""Portfolio and round-trip simulations for the local web UI."""

from __future__ import annotations

import math

import numpy as np

from .analytics import excess_growth, simulate_with_costs
from .portfolio import MarketConfig, rebalanced_portfolio, simulate_market
from .ui_validation import integer, number


def _portfolio_config(params: dict):
    """Validate the portfolio sliders and build the market config."""
    volatility = number(params, "volatility", 0.4, 0.01, 1.0)
    correlation = number(params, "correlation", 0.0, -0.9, 0.9)
    cost_bps = number(params, "cost_bps", 5.0, 0.0, 200.0)
    rebalance_days = integer(params, "rebalance_days", 21, 1, 252)
    years = number(params, "years", 5.0, 1.0, 10.0)
    paths = integer(params, "paths", 600, 50, 2_000)
    config = MarketConfig(
        n_steps=int(round(years * 252)),
        dt=1.0 / 252.0,
        volatilities=(volatility, volatility),
        correlation=correlation,
        weights=(0.5, 0.5),
        drift="zero_log",
        seed=0,
    )
    return config, paths, cost_bps, rebalance_days


def _portfolio_metrics(asset, buy, rebalanced, cost, theory, stderr):
    """Return the portfolio metric cards."""
    return [
        {"label": "Assets", "value": asset, "unit": "per year"},
        {"label": "Buy and hold", "value": buy, "unit": "per year"},
        {
            "label": "Rebalanced (daily)",
            "value": rebalanced,
            "unit": "per year",
        },
        {
            "label": "After costs (chosen interval)",
            "value": cost,
            "unit": "per year",
        },
        {"label": "Theory", "value": theory, "unit": "per year"},
        {"label": "Std. error", "value": stderr, "unit": "per year"},
    ]


def _portfolio_chart(asset, buy, rebalanced, cost):
    """Return the portfolio bar chart."""
    return {
        "kind": "bars",
        "labels": [
            "assets",
            "buy & hold",
            "rebalanced (daily)",
            "after costs",
        ],
        "values": [asset, buy, rebalanced, cost],
    }


def run_portfolio(params: dict) -> dict:
    """Run a two-asset zero-log-drift market with a cost estimate."""
    config, paths, cost_bps, rebalance_days = _portfolio_config(params)
    market = simulate_market(config, n_paths=paths)
    horizon = config.n_steps * config.dt
    cost_growths = [
        simulate_with_costs(
            config, cost_bps / 10_000.0, rebalance_days, seed=seed
        ).annualized_growth
        for seed in range(100)
    ]
    asset = float(market.asset_log_growth.mean() / horizon)
    buy = float(market.buy_hold_log_growth.mean() / horizon)
    rebalanced = float(market.rebalanced_log_growth.mean() / horizon)
    cost = float(np.mean(cost_growths))
    theory = excess_growth(config.weights, config.volatilities, config.correlation)
    stderr = float(
        market.rebalanced_log_growth.std(ddof=1) / math.sqrt(paths) / horizon
    )
    return {
        "experiment": "portfolio",
        "title": "Zero log drift, rebalanced 50/50",
        "metrics": _portfolio_metrics(asset, buy, rebalanced, cost, theory, stderr),
        "chart": _portfolio_chart(asset, buy, rebalanced, cost),
        "notes": (
            "Each asset has zero expected log return. The rebalanced "
            "line rebalances daily. The cost line uses the chosen "
            "rebalance interval and cost per unit of turnover."
        ),
    }


def _round_trip_data(params: dict):
    """Build the two-period prices, the rebalanced path, and the cost."""
    gain = number(params, "gain_pct", 100.0, 5.0, 300.0) / 100.0
    loss = number(params, "loss_pct", 50.0, 5.0, 95.0) / 100.0
    cost_bps = number(params, "cost_bps", 10.0, 0.0, 200.0)
    weight = number(params, "weight", 0.5, 0.05, 0.95)
    start = 100.0
    prices = np.array(
        [
            [start, start],
            [start * (1.0 + gain), start * (1.0 - loss)],
            [
                start * (1.0 + gain) * (1.0 - loss),
                start * (1.0 - loss) * (1.0 + gain),
            ],
        ]
    )
    target = np.array([weight, 1.0 - weight])
    values = rebalanced_portfolio(prices, (weight, 1.0 - weight))
    first_returns = prices[1] / prices[0] - 1.0
    gross = 1.0 + float(target @ first_returns)
    drifted = target * (1.0 + first_returns) / gross
    trade = 0.5 * float(np.abs(target - drifted).sum())
    cost = cost_bps / 10_000.0 * trade
    values = values.copy()
    values[1:] *= 1.0 - cost
    chart_values = values * float(target @ prices[0])
    return prices, chart_values, values, cost


def _round_trip_metrics(asset_a, asset_b, rebalanced, log_per_period, cost):
    """Return the round-trip metric cards."""
    return [
        {"label": "Asset A", "value": asset_a, "unit": "total return"},
        {"label": "Asset B", "value": asset_b, "unit": "total return"},
        {
            "label": "Rebalanced",
            "value": rebalanced,
            "unit": "total return",
        },
        {
            "label": "Log per period",
            "value": log_per_period,
            "unit": "log",
        },
        {
            "label": "Rebalance cost",
            "value": cost,
            "unit": "of value",
        },
    ]


def run_round_trip(params: dict) -> dict:
    """Run the exact two-period gain/loss example with a rebalance cost."""
    prices, chart_values, values, cost = _round_trip_data(params)
    asset_a = float(prices[-1, 0] / prices[0, 0] - 1.0)
    asset_b = float(prices[-1, 1] / prices[0, 1] - 1.0)
    rebalanced = float(values[-1] / values[0] - 1.0)
    log_per_period = float(math.log(values[-1] / values[0]) / 2.0)
    return {
        "experiment": "round_trip",
        "title": "Two periods, one gain and one loss",
        "metrics": _round_trip_metrics(
            asset_a, asset_b, rebalanced, log_per_period, cost
        ),
        "chart": {
            "kind": "lines",
            "x": [0, 1, 2],
            "series": [
                {"label": "Asset A", "values": prices[:, 0].tolist()},
                {"label": "Asset B", "values": prices[:, 1].tolist()},
                {"label": "Rebalanced", "values": chart_values.tolist()},
            ],
        },
        "notes": (
            "Both assets experience the same gain and loss in opposite "
            "order. The rebalanced portfolio captures the dispersion."
        ),
    }
