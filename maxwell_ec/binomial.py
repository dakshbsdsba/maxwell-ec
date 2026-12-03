"""Explicit binomial markets with correlated up and down moves.

The volatility model in :mod:`maxwell_ec.portfolio` uses a lognormal step,
so a 40 percent annual volatility produces moves of about 2.5 percent per
day. The classic Szilard-style example uses +100 percent and -50 percent in
one period, which a lognormal step cannot express exactly.

This module is the explicit alternative. Each asset moves by ``up`` or
``down`` with probability ``probability``. Correlation is imposed with a
Gaussian copula, so the marginal moves stay exactly binomial and only the
dependence changes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

from .portfolio import correlation_matrix


@dataclass(frozen=True)
class BinomialConfig:
    """Parameters for an explicit binomial market.

    Attributes:
        n_assets: Number of assets, including any cash asset.
        n_steps: Number of periods.
        up: Up move of every asset, as a simple return.
        down: Down move of every asset, as a positive fraction.
        probability: Probability of an up move.
        correlation: Common pairwise correlation.
        weights: Target portfolio weights, summing to one.
        seed: Seed for the random number generator.
    """

    n_assets: int
    n_steps: int
    up: tuple[float, ...]
    down: tuple[float, ...]
    probability: float
    correlation: float
    weights: tuple[float, ...]
    seed: int = 0

    def __post_init__(self) -> None:
        """Validate the configuration."""
        if self.n_assets <= 0 or self.n_steps <= 0:
            raise ValueError("n_assets and n_steps must be positive")
        if len(self.up) != self.n_assets:
            raise ValueError("up must have n_assets entries")
        if len(self.down) != self.n_assets:
            raise ValueError("down must have n_assets entries")
        if len(self.weights) != self.n_assets:
            raise ValueError("weights must have n_assets entries")
        if any(value < 0.0 for value in self.up):
            raise ValueError("up must be non-negative")
        if any(not 0.0 <= value < 1.0 for value in self.down):
            raise ValueError("down must lie in [0, 1)")
        if not 0.0 <= self.probability <= 1.0:
            raise ValueError("probability must lie in [0, 1]")
        if not math.isclose(sum(self.weights), 1.0, abs_tol=1e-9):
            raise ValueError("weights must sum to one")
        if self.n_assets > 1:
            lower = -1.0 / (self.n_assets - 1)
            if not lower <= self.correlation <= 1.0:
                raise ValueError("correlation is outside the feasible range")


def simulate_paths(config: BinomialConfig) -> np.ndarray:
    """Simulate correlated binomial prices.

    Args:
        config: Market parameters.

    Returns:
        An array of shape ``(n_steps + 1, n_assets)``. Every asset starts
        at one.
    """
    up = np.asarray(config.up, dtype=float)
    down = np.asarray(config.down, dtype=float)
    if config.probability >= 1.0:
        returns = np.tile(up, (config.n_steps, 1))
    elif config.probability <= 0.0:
        returns = np.tile(-down, (config.n_steps, 1))
    else:
        rng = np.random.default_rng(config.seed)
        matrix = correlation_matrix(config.n_assets, config.correlation)
        cholesky = np.linalg.cholesky(matrix)
        shocks = rng.standard_normal((config.n_steps, config.n_assets))
        shocks = shocks @ cholesky.T
        threshold = NormalDist().inv_cdf(1.0 - config.probability)
        returns = np.where(shocks > threshold, up, -down)
    log_prices = np.vstack(
        [np.zeros((1, config.n_assets)), np.cumsum(np.log1p(returns), axis=0)]
    )
    return np.exp(log_prices)


@dataclass(frozen=True)
class BinomialResult:
    """Value path of a binomial portfolio with proportional costs."""

    values: np.ndarray
    total_cost: float
    rebalances: int


def rebalanced_from_prices(
    prices: np.ndarray,
    weights: tuple[float, ...],
    cost_rate: float,
    rebalance_every: int,
) -> BinomialResult:
    """Run a constant-weight portfolio with proportional costs.

    Args:
        prices: Price array of shape ``(periods + 1, assets)``.
        weights: Target weights.
        cost_rate: Cost per unit of one-way turnover.
        rebalance_every: Periods between rebalances.

    Returns:
        The value path, total cost, and number of rebalances.
    """
    if cost_rate < 0.0:
        raise ValueError("cost_rate must be non-negative")
    if rebalance_every <= 0:
        raise ValueError("rebalance_every must be positive")
    target = np.asarray(weights, dtype=float)
    current = target.copy()
    periods = prices.shape[0] - 1
    values = np.empty(periods + 1)
    values[0] = 1.0
    value = 1.0
    total_cost = 0.0
    rebalances = 0
    for index in range(periods):
        if index > 0 and index % rebalance_every == 0:
            trade = 0.5 * float(np.abs(current - target).sum())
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
    return BinomialResult(
        values=values,
        total_cost=total_cost,
        rebalances=rebalances,
    )
