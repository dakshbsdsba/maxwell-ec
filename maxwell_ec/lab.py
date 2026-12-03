"""Payload builders for the local simulation UI.

Every number the browser draws is computed here by the model modules:
``portfolio``, ``analytics``, ``szilard``, ``information``, and ``ratchet``.
The browser is a renderer. It never re-implements a physical or financial
model of its own.

All payloads are plain dictionaries of Python scalars and lists, ready for
``json.dumps``. The functions clamp nothing. Range checking belongs to the
HTTP layer, so a bad request fails loudly instead of quietly changing the
experiment.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .analytics import (
    excess_growth,
    expected_log_growth,
    portfolio_variance,
    simulate_with_costs,
)
from .information import (
    expected_partial_work,
    mutual_information_bits,
    partial_expansion_fraction,
)
from .portfolio import MarketConfig, buy_and_hold_portfolio, simulate_paths
from .ratchet import RatchetConfig, record_trajectory, simulate_ratchet
from .szilard import landauer_cost, run_cycle

TRADING_DAYS = 252.0
"""Convention used to annualize every portfolio quantity."""


def market_config(
    sigma: float,
    steps: int,
    n_assets: int,
    correlation: float,
    weight: float,
    regime: str,
    seed: int,
) -> MarketConfig:
    """Build a market with ``n_assets`` risky assets and one cash account.

    The cash account is an asset with zero volatility and a constant price
    of one. That lets the existing portfolio code handle a partial risky
    allocation without a special case.

    Args:
        sigma: Annualized volatility of every risky asset.
        steps: Number of trading periods.
        n_assets: Number of risky assets, at least one.
        correlation: Common pairwise correlation of the risky assets. It is
            clamped to the feasible range for the number of assets.
        weight: Total allocation to the risky sleeve, between zero and one.
        regime: ``"zero_log"`` or ``"zero_arithmetic"``.
        seed: Seed for the price simulation.

    Returns:
        A validated :class:`MarketConfig`.
    """
    count = max(1, int(n_assets))
    lower = -1.0 / count
    correlation = min(1.0, max(lower, float(correlation)))
    risky = float(weight) / count
    volatilities = tuple([float(sigma)] * count + [0.0])
    weights = tuple([risky] * count + [1.0 - float(weight)])
    return MarketConfig(
        n_assets=count + 1,
        n_steps=int(steps),
        dt=1.0 / TRADING_DAYS,
        volatilities=volatilities,
        correlation=correlation,
        weights=weights,
        drift=regime,
        seed=int(seed),
    )


def path_metrics(values: np.ndarray, dt: float) -> dict[str, float]:
    """Summarize one portfolio value path.

    Args:
        values: Positive portfolio values, starting at the initial capital.
        dt: Time between points, in years.

    Returns:
        Final value, total return, annualized log growth, annualized
        volatility, and maximum drawdown.
    """
    total = float(values[-1] / values[0] - 1.0)
    years = dt * (values.size - 1)
    log_growth = math.log(float(values[-1] / values[0])) / years
    returns = values[1:] / values[:-1] - 1.0
    volatility = float(np.std(returns, ddof=1) / math.sqrt(dt))
    peak = np.maximum.accumulate(values)
    drawdown = float(np.max((peak - values) / peak))
    return {
        "final": float(values[-1]),
        "total_return": total,
        "log_growth": log_growth,
        "volatility": volatility,
        "max_drawdown": drawdown,
    }


def portfolio_payload(
    sigma: float,
    steps: int,
    n_assets: int,
    correlation: float,
    weight: float,
    every: int,
    fee: float,
    regime: str,
    capital: float,
    seed: int = 22,
) -> dict:
    """Run one rebalanced path and return everything the chart needs.

    The rebalanced path comes from :func:`analytics.simulate_with_costs`.
    The buy-and-hold path comes from :func:`portfolio.buy_and_hold_portfolio`
    on the same price array, so the two lines differ only by the trading rule.

    Args:
        sigma: Annualized volatility.
        steps: Number of trading periods.
        n_assets: Number of risky assets.
        correlation: Common pairwise correlation.
        weight: Total risky allocation.
        every: Rebalance interval in periods, or zero for never.
        fee: Cost per unit of one-way turnover.
        regime: Drift convention.
        capital: Initial portfolio value.
        seed: Seed for the price simulation.

    Returns:
        A JSON-ready dictionary with series, metrics, and theory values.
    """
    config = market_config(sigma, steps, n_assets, correlation, weight, regime, seed)
    prices = simulate_paths(config)
    interval = int(every) if int(every) > 0 else config.n_steps + 1
    result = simulate_with_costs(config, fee, interval)
    hold = buy_and_hold_portfolio(prices, config.weights)
    scale = float(capital)
    dt = config.dt
    risky_weights = config.weights[:-1]
    risky_vols = config.volatilities[:-1]
    up = math.exp(float(sigma) * math.sqrt(dt)) - 1.0
    down = 1.0 - math.exp(-float(sigma) * math.sqrt(dt))
    probability = 0.5 if regime == "zero_log" else down / (up + down)
    return {
        "series": {
            "rebalanced": [float(value * scale) for value in result.values],
            "hold": [float(value * scale) for value in hold],
            "cash": [scale] * (config.n_steps + 1),
        },
        "metrics": {
            "rebalanced": path_metrics(result.values * scale, dt),
            "hold": path_metrics(hold * scale, dt),
            "fees": float(result.total_cost * scale),
            "cost_drag": float(result.total_cost / (config.n_steps * dt)),
            "rebalances": int(result.rebalances),
        },
        "theory": {
            "portfolio_variance": portfolio_variance(
                risky_weights, risky_vols, correlation
            ),
            "excess_growth": excess_growth(risky_weights, risky_vols, correlation),
            "expected_log_growth": expected_log_growth(
                risky_weights, risky_vols, correlation, regime
            ),
        },
        "market": {
            "sigma": float(sigma),
            "steps": int(steps),
            "assets": int(n_assets),
            "correlation": float(correlation),
            "weight": float(weight),
            "every": int(every),
            "fee": float(fee),
            "regime": regime,
            "capital": scale,
            "up": up,
            "down": down,
            "probability": probability,
            "years": config.n_steps * dt,
        },
    }


def monte_carlo_paths(steps: int, requested: int) -> int:
    """Return the number of paths to run for a given horizon.

    Long horizons are expensive because every path walks the full period
    count in Python. The path count is reduced so a request stays near two
    seconds.

    Args:
        steps: Number of trading periods.
        requested: Path count asked for by the caller.

    Returns:
        The path count to use, never above ``requested``.
    """
    if steps >= 5000:
        return min(requested, 20)
    if steps >= 2000:
        return min(requested, 40)
    if steps >= 1000:
        return min(requested, 80)
    return requested


def portfolio_monte_carlo(
    sigma: float,
    steps: int,
    n_assets: int,
    correlation: float,
    weight: float,
    every: int,
    fee: float,
    regime: str,
    capital: float,
    paths: int = 200,
    seed: int = 22,
) -> dict:
    """Run many price paths and summarize the cross-section.

    Args:
        sigma: Annualized volatility.
        steps: Number of trading periods.
        n_assets: Number of risky assets.
        correlation: Common pairwise correlation.
        weight: Total risky allocation.
        every: Rebalance interval in periods, or zero for never.
        fee: Cost per unit of one-way turnover.
        regime: Drift convention.
        capital: Initial portfolio value.
        paths: Number of independent paths. The count is reduced on long
            horizons so a request stays responsive.
        seed: Base seed. Path ``i`` uses ``seed + i``.

    Returns:
        A JSON-ready dictionary with percentile bands and terminal values.
    """
    base = market_config(sigma, steps, n_assets, correlation, weight, regime, seed)
    interval = int(every) if int(every) > 0 else base.n_steps + 1
    count = monte_carlo_paths(base.n_steps, int(paths))
    rebalanced = np.empty((count, base.n_steps + 1))
    hold = np.empty((count, base.n_steps + 1))
    fees = 0.0
    for index in range(count):
        config = replace(base, seed=base.seed + index)
        prices = simulate_paths(config)
        result = simulate_with_costs(config, fee, interval)
        rebalanced[index] = result.values
        hold[index] = buy_and_hold_portfolio(prices, config.weights)
        fees += result.total_cost * float(capital)
    years = base.n_steps * base.dt
    up = math.exp(float(sigma) * math.sqrt(base.dt)) - 1.0
    down = 1.0 - math.exp(-float(sigma) * math.sqrt(base.dt))
    probability = 0.5 if regime == "zero_log" else down / (up + down)
    rebalanced *= float(capital)
    hold *= float(capital)
    p10, p50, p90 = np.percentile(rebalanced, [10, 50, 90], axis=0)
    return {
        "bands": {
            "p10": [float(value) for value in p10],
            "p50": [float(value) for value in p50],
            "p90": [float(value) for value in p90],
            "hold": [float(value) for value in np.percentile(hold, 50, axis=0)],
            "cash": [float(capital)] * (base.n_steps + 1),
        },
        "finals": {
            "rebalanced": sorted(float(value) for value in rebalanced[:, -1]),
            "hold": sorted(float(value) for value in hold[:, -1]),
        },
        "metrics": {
            "rebalanced": path_metrics(np.median(rebalanced, axis=0), base.dt),
            "hold": path_metrics(np.median(hold, axis=0), base.dt),
            "median_final": float(np.median(rebalanced[:, -1])),
            "loss_probability": float(np.mean(rebalanced[:, -1] < capital)),
            "fees": fees / count,
            "cost_drag": (fees / count) / float(capital) / years,
            "rebalances": int(base.n_steps // interval),
        },
        "paths": count,
        "market": {
            "sigma": float(sigma),
            "steps": int(steps),
            "assets": int(n_assets),
            "correlation": float(correlation),
            "weight": float(weight),
            "every": int(every),
            "fee": float(fee),
            "regime": regime,
            "capital": float(capital),
            "up": up,
            "down": down,
            "probability": probability,
            "years": years,
        },
    }


def szilard_payload(
    error_rate: float,
    kT: float,
    n_cycles: int = 60,
    seed: int = 11,
) -> dict:
    """Run a batch of Szilard cycles with the model's own protocol.

    Each cycle comes from :func:`szilard.run_cycle`, so the work values, the
    measured side, and the erasure cost are exactly what the analytic module
    produces. The browser only animates the geometry of those cycles.

    Args:
        error_rate: Probability that the demon's measurement is wrong.
        kT: Thermal energy.
        n_cycles: Number of cycles in the batch.
        seed: Seed for the cycle sequence.

    Returns:
        A JSON-ready dictionary with per-cycle records and expected values.
    """
    rng = np.random.default_rng(seed)
    cycles = []
    for _ in range(int(n_cycles)):
        result = run_cycle(rng, float(kT), float(error_rate))
        cycles.append(
            {
                "actual": int(result.actual_side),
                "measured": int(result.measured_side),
                "work": float(result.work_extracted),
                "erase": float(result.erasure_cost),
                "net": float(result.net_work),
            }
        )
    fraction = partial_expansion_fraction(float(error_rate))
    return {
        "cycles": cycles,
        "summary": {
            "cycles": len(cycles),
            "mean_gross": float(np.mean([item["work"] for item in cycles])),
            "mean_net": float(np.mean([item["net"] for item in cycles])),
            "error_rate": float(error_rate),
            "information_bits": mutual_information_bits(float(error_rate)),
            "fraction": fraction,
            "expected_gross": expected_partial_work(float(kT), float(error_rate)),
            "expected_net": expected_partial_work(float(kT), float(error_rate))
            - landauer_cost(float(kT)),
            "landauer": landauer_cost(float(kT)),
            "kT": float(kT),
        },
    }


def _wrap_positions(positions: np.ndarray) -> list[list[float]]:
    """Return wrapped positions rounded for compact JSON."""
    wrapped = np.mod(positions, 1.0)
    return [[round(float(value), 4) for value in row] for row in wrapped]


def ratchet_payload(
    asymmetry: float,
    barrier: float,
    period: float,
    duty: float,
    kT: float,
    n_particles: int = 90,
    n_cycles: int = 8,
    seed: int = 5,
) -> dict:
    """Record a flashing-ratchet trajectory with the model's own integrator.

    The browser plays back positions produced by
    :func:`ratchet.record_trajectory`. It does not integrate the Langevin
    equation itself. Both the asymmetric potential and the symmetric control
    run on the same parameters.

    Args:
        asymmetry: Strength of the second harmonic.
        barrier: Overall height scale of the potential.
        period: Duration of one on-off cycle.
        duty: Fraction of the cycle with the potential on.
        kT: Thermal energy.
        n_particles: Number of particles in the recorded ensemble.
        n_cycles: Number of on-off cycles to record.
        seed: Seed for the random number generator.

    Returns:
        A JSON-ready dictionary with frames, currents, and the potential.
    """
    base = RatchetConfig(
        n_particles=int(n_particles),
        period=float(period),
        duty=float(duty),
        n_cycles=int(n_cycles),
        dt=1e-3,
        kT=float(kT),
        barrier=float(barrier),
        asymmetry=float(asymmetry),
        seed=int(seed),
        potential="asymmetric",
        mode="flashing",
    )
    asymmetric = record_trajectory(base, int(n_particles))
    symmetric = record_trajectory(
        replace(base, potential="symmetric"), int(n_particles)
    )
    duration = base.n_cycles * base.period
    every = max(1, asymmetric.position.shape[0] // 220)
    frames = np.arange(0, asymmetric.position.shape[0], every)
    summary_config = replace(base, n_particles=300, n_cycles=20)
    asymmetric_current = simulate_ratchet(summary_config).current
    symmetric_current = simulate_ratchet(
        replace(summary_config, potential="symmetric")
    ).current
    grid = np.linspace(0.0, 3.0, 181)
    potential = base.barrier * (
        np.sin(2.0 * np.pi * grid) + base.asymmetry * np.sin(4.0 * np.pi * grid)
    )
    control = -base.barrier * np.cos(2.0 * np.pi * grid)
    return {
        "frames": {
            "asymmetric": _wrap_positions(asymmetric.position[frames]),
            "symmetric": _wrap_positions(symmetric.position[frames]),
            "on": [bool(value) for value in asymmetric.potential_on[frames]],
        },
        "current": {
            "asymmetric": float(asymmetric_current),
            "symmetric": float(symmetric_current),
        },
        "potential": {
            "grid": [float(value) for value in grid],
            "asymmetric": [float(value) for value in potential],
            "symmetric": [float(value) for value in control],
        },
        "config": {
            "asymmetry": float(asymmetry),
            "barrier": float(barrier),
            "period": float(period),
            "duty": float(duty),
            "kT": float(kT),
            "particles": int(n_particles),
            "cycles": int(n_cycles),
            "duration": float(duration),
            "frames": int(frames.size),
        },
    }
