"""Closed-form growth, variance, and transaction-cost calculations.

The central identity is

``g_p = sum_i w_i g_i + 0.5 * (sum_i w_i sigma_i^2 - sigma_p^2)``

for continuously rebalanced constant weights. The second term is the excess
growth rate. It is non-negative by the Cauchy-Schwarz inequality and is the
mathematical content of volatility harvesting.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from .portfolio import MarketConfig, correlation_matrix, simulate_paths


def portfolio_variance(
    weights: tuple[float, ...],
    volatilities: tuple[float, ...],
    correlation: float,
) -> float:
    """Return the variance of a constant-weight portfolio.

    Args:
        weights: Portfolio weights.
        volatilities: Asset volatilities.
        correlation: Common pairwise correlation.

    Returns:
        ``w^T Sigma w``.
    """
    vector = np.asarray(weights, dtype=float)
    volatility = np.asarray(volatilities, dtype=float)
    matrix = correlation_matrix(vector.size, correlation)
    covariance = np.outer(volatility, volatility) * matrix
    return float(vector @ covariance @ vector)


def weighted_average_variance(
    weights: tuple[float, ...], volatilities: tuple[float, ...]
) -> float:
    """Return ``sum_i w_i sigma_i^2``.

    Args:
        weights: Portfolio weights.
        volatilities: Asset volatilities.

    Returns:
        The weighted average of the individual variances.
    """
    vector = np.asarray(weights, dtype=float)
    variance = np.asarray(volatilities, dtype=float) ** 2
    return float(vector @ variance)


def excess_growth(
    weights: tuple[float, ...],
    volatilities: tuple[float, ...],
    correlation: float,
) -> float:
    """Return the rebalancing premium of a constant-weight portfolio.

    Args:
        weights: Portfolio weights.
        volatilities: Asset volatilities.
        correlation: Common pairwise correlation.

    Returns:
        ``0.5 * (sum_i w_i sigma_i^2 - sigma_p^2)``, which is non-negative.
    """
    average = weighted_average_variance(weights, volatilities)
    portfolio = portfolio_variance(weights, volatilities, correlation)
    return 0.5 * (average - portfolio)


def expected_log_growth(
    weights: tuple[float, ...],
    volatilities: tuple[float, ...],
    correlation: float,
    drift: str = "zero_log",
) -> float:
    """Return the expected log growth of a rebalanced portfolio.

    Args:
        weights: Portfolio weights.
        volatilities: Asset volatilities.
        correlation: Common pairwise correlation.
        drift: ``"zero_log"`` or ``"zero_arithmetic"``.

    Returns:
        The excess growth for zero log drift, or minus half the portfolio
        variance for zero arithmetic drift.

    Raises:
        ValueError: If ``drift`` is unknown.
    """
    if drift == "zero_log":
        return excess_growth(weights, volatilities, correlation)
    if drift == "zero_arithmetic":
        return -0.5 * portfolio_variance(weights, volatilities, correlation)
    raise ValueError("drift must be 'zero_log' or 'zero_arithmetic'")


def turnover(weights_before: np.ndarray, weights_after: np.ndarray) -> float:
    """Return one-way turnover between two weight vectors.

    Args:
        weights_before: Weights before the trade.
        weights_after: Target weights.

    Returns:
        ``0.5 * sum_i |w_after_i - w_before_i|``.
    """
    before = np.asarray(weights_before, dtype=float)
    after = np.asarray(weights_after, dtype=float)
    return 0.5 * float(np.abs(after - before).sum())


@dataclass(frozen=True)
class CostResult:
    """Value path of a rebalancing strategy with proportional costs."""

    values: np.ndarray
    total_cost: float
    rebalances: int
    dt: float

    @property
    def final_value(self) -> float:
        """Return the final portfolio value."""
        return float(self.values[-1])

    @property
    def annualized_growth(self) -> float:
        """Return the annualized log growth after costs."""
        periods = self.values.size - 1
        return float(math.log(self.values[-1] / self.values[0]) / (self.dt * periods))


def _run_cost_loop(
    config: MarketConfig,
    prices: np.ndarray,
    cost_rate: float,
    rebalance_every: int,
) -> CostResult:
    """Run the rebalancing loop on a fixed price path."""
    target = np.asarray(config.weights, dtype=float)
    current = target.copy()
    values = np.empty(config.n_steps + 1)
    values[0] = 1.0
    value = 1.0
    total_cost = 0.0
    rebalances = 0
    for index in range(config.n_steps):
        if index > 0 and index % rebalance_every == 0:
            trade = turnover(current, target)
            cost = value * cost_rate * trade
            value -= cost
            total_cost += cost
            current = target.copy()
            rebalances += 1
        simple_returns = prices[index + 1] / prices[index] - 1.0
        gross = 1.0 + float(current @ simple_returns)
        value *= gross
        current = current * (1.0 + simple_returns) / gross
        values[index + 1] = value
    return CostResult(
        values=values,
        total_cost=total_cost,
        rebalances=rebalances,
        dt=config.dt,
    )


def simulate_with_costs(
    config: MarketConfig,
    cost_rate: float,
    rebalance_every: int,
    seed: int | None = None,
) -> CostResult:
    """Simulate constant-weight rebalancing with proportional transaction costs.

    The portfolio starts at the target weights. Every ``rebalance_every``
    periods it trades back to target and pays ``cost_rate`` times the
    one-way turnover. Between rebalances the weights drift with the assets.

    Args:
        config: Market parameters.
        cost_rate: Cost per unit of one-way turnover, for example 0.001.
        rebalance_every: Number of periods between rebalances.
        seed: Optional seed override.

    Returns:
        A :class:`CostResult` with the value path and total cost.

    Raises:
        ValueError: If ``cost_rate`` is negative or the interval is not
        positive.
    """
    if cost_rate < 0.0:
        raise ValueError("cost_rate must be non-negative")
    if rebalance_every <= 0:
        raise ValueError("rebalance_every must be positive")
    path_config = config if seed is None else replace(config, seed=seed)
    prices = simulate_paths(path_config)
    return _run_cost_loop(config, prices, cost_rate, rebalance_every)
