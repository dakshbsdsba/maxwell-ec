"""Synthetic asset paths and constant-weight rebalancing.

Prices are geometric Brownian motions. The ``drift`` field selects what is
held at zero:

``"zero_log"``
    The expected log return of every asset is zero. Each asset is a
    martingale in log price. Its arithmetic expected return is positive
    because of the Ito correction.

``"zero_arithmetic"``
    The expected simple return of every asset is zero. Each asset is a
    martingale in price. Its expected log return is negative because of the
    same Ito correction.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace

import numpy as np

from .constants import DEFAULT_SEED


@dataclass(frozen=True)
class MarketConfig:
    """Parameters for a synthetic multi-asset market.

    Attributes:
        n_assets: Number of assets.
        n_steps: Number of return periods.
        dt: Length of one period in years.
        volatilities: Annualized volatility of each asset.
        correlation: Common pairwise correlation.
        weights: Target portfolio weights.
        drift: ``"zero_log"`` or ``"zero_arithmetic"``.
        seed: Seed for the random number generator.
    """

    n_assets: int = 2
    n_steps: int = 2_520
    dt: float = 1.0 / 252.0
    volatilities: tuple[float, ...] = (0.4, 0.4)
    correlation: float = 0.0
    weights: tuple[float, ...] = (0.5, 0.5)
    drift: str = "zero_log"
    seed: int = DEFAULT_SEED

    def __post_init__(self) -> None:
        """Validate the configuration."""
        if self.n_assets <= 0:
            raise ValueError("n_assets must be positive")
        if self.n_steps <= 0:
            raise ValueError("n_steps must be positive")
        if self.dt <= 0.0:
            raise ValueError("dt must be positive")
        if len(self.volatilities) != self.n_assets:
            raise ValueError("volatilities must have n_assets entries")
        if len(self.weights) != self.n_assets:
            raise ValueError("weights must have n_assets entries")
        if any(value < 0.0 for value in self.volatilities):
            raise ValueError("volatilities must be non-negative")
        if any(value < 0.0 for value in self.weights):
            raise ValueError("weights must be non-negative")
        if not math.isclose(sum(self.weights), 1.0, abs_tol=1e-9):
            raise ValueError("weights must sum to one")
        if self.n_assets > 1:
            lower = -1.0 / (self.n_assets - 1)
            if not lower <= self.correlation <= 1.0:
                raise ValueError("correlation is outside the feasible range")
        if self.drift not in {"zero_log", "zero_arithmetic"}:
            raise ValueError("drift must be 'zero_log' or 'zero_arithmetic'")


def correlation_matrix(n_assets: int, correlation: float) -> np.ndarray:
    """Return an equicorrelation matrix.

    Args:
        n_assets: Number of assets.
        correlation: Common off-diagonal correlation.

    Returns:
        A positive semidefinite matrix with ones on the diagonal.
    """
    matrix = np.full((n_assets, n_assets), correlation)
    np.fill_diagonal(matrix, 1.0)
    return matrix


def simulate_paths(config: MarketConfig) -> np.ndarray:
    """Simulate asset prices with correlated geometric Brownian motions.

    Args:
        config: Market parameters.

    Returns:
        An array of shape ``(n_steps + 1, n_assets)``. Every path starts
        at one.
    """
    rng = np.random.default_rng(config.seed)
    matrix = correlation_matrix(config.n_assets, config.correlation)
    cholesky = np.linalg.cholesky(matrix)
    shocks = rng.standard_normal((config.n_steps, config.n_assets))
    shocks = shocks @ cholesky.T
    volatility = np.asarray(config.volatilities)
    scale = volatility * math.sqrt(config.dt)
    if config.drift == "zero_log":
        log_increments = scale * shocks
    else:
        log_increments = -0.5 * volatility**2 * config.dt + scale * shocks
    log_prices = np.vstack(
        [np.zeros((1, config.n_assets)), np.cumsum(log_increments, axis=0)]
    )
    return np.exp(log_prices)


def rebalanced_portfolio(prices: np.ndarray, weights: tuple[float, ...]) -> np.ndarray:
    """Return the value path of a portfolio rebalanced every period.

    Args:
        prices: Price array of shape ``(periods + 1, assets)``.
        weights: Target weights, re-applied at the start of every period.

    Returns:
        The portfolio value at every time, starting at one.
    """
    target = np.asarray(weights, dtype=float)
    values = np.empty(prices.shape[0])
    values[0] = 1.0
    for index in range(1, prices.shape[0]):
        simple_returns = prices[index] / prices[index - 1] - 1.0
        values[index] = values[index - 1] * (1.0 + float(target @ simple_returns))
    return values


def buy_and_hold_portfolio(
    prices: np.ndarray, weights: tuple[float, ...]
) -> np.ndarray:
    """Return the value path of a portfolio that never rebalances.

    Args:
        prices: Price array of shape ``(periods + 1, assets)``.
        weights: Initial weights.

    Returns:
        The portfolio value at every time, starting at one.
    """
    shares = np.asarray(weights, dtype=float) / prices[0]
    return prices @ shares


def terminal_log_growth(path: np.ndarray) -> float:
    """Return ``ln(path[-1] / path[0])``.

    Args:
        path: A positive value path with at least two points.

    Returns:
        The total log growth over the path.
    """
    if path.size < 2:
        raise ValueError("path must contain at least two points")
    if np.any(path <= 0.0):
        raise ValueError("path values must be positive")
    return float(math.log(path[-1] / path[0]))


def annualized_log_growth(path: np.ndarray, dt: float) -> float:
    """Return the log growth per unit time.

    Args:
        path: A positive value path with at least two points.
        dt: Time between points.

    Returns:
        ``terminal_log_growth(path) / (dt * (len(path) - 1))``.
    """
    if dt <= 0.0:
        raise ValueError("dt must be positive")
    return terminal_log_growth(path) / (dt * (path.size - 1))


@dataclass(frozen=True)
class RoundTrip:
    """The two-asset round trip that each asset ends flat."""

    prices: np.ndarray
    rebalanced_values: np.ndarray
    weights: tuple[float, float]

    @property
    def asset_total_returns(self) -> np.ndarray:
        """Return the total simple return of every asset."""
        return self.prices[-1] / self.prices[0] - 1.0

    @property
    def rebalanced_total_return(self) -> float:
        """Return the total simple return of the rebalanced portfolio."""
        return float(self.rebalanced_values[-1] / self.rebalanced_values[0] - 1.0)

    @property
    def rebalanced_log_growth_per_period(self) -> float:
        """Return the log growth of the portfolio per period."""
        periods = self.rebalanced_values.size - 1
        return terminal_log_growth(self.rebalanced_values) / periods


def two_asset_round_trip() -> RoundTrip:
    """Return the exact two-period, two-asset volatility-harvesting example.

    Asset A goes from 100 to 200 to 100. Asset B goes from 100 to 50 to 100.
    Both assets end flat. A 50/50 portfolio rebalanced after the first period
    goes from 100 to 125 to 156.25.

    Returns:
        A :class:`RoundTrip` with the price and value paths.
    """
    prices = np.array([[100.0, 100.0], [200.0, 50.0], [100.0, 100.0]])
    weights = (0.5, 0.5)
    values = rebalanced_portfolio(prices, weights)
    return RoundTrip(prices=prices, rebalanced_values=values, weights=weights)


@dataclass(frozen=True)
class MarketResult:
    """Terminal log growth from a Monte Carlo market experiment."""

    asset_log_growth: np.ndarray
    rebalanced_log_growth: np.ndarray
    buy_hold_log_growth: np.ndarray
    config: MarketConfig

    def summary(self) -> dict[str, float]:
        """Return means, standard errors, and the horizon in years."""
        horizon = self.config.n_steps * self.config.dt
        assets = self.asset_log_growth
        return {
            "paths": float(assets.shape[0]),
            "horizon_years": float(horizon),
            "mean_asset_log_growth": float(assets.mean()),
            "mean_rebalanced_log_growth": float(self.rebalanced_log_growth.mean()),
            "mean_buy_hold_log_growth": float(self.buy_hold_log_growth.mean()),
            "stderr_rebalanced_log_growth": float(
                self.rebalanced_log_growth.std(ddof=1)
                / math.sqrt(self.rebalanced_log_growth.size)
            ),
        }


def _path_growth(config: MarketConfig, seed: int) -> tuple[np.ndarray, float, float]:
    """Return asset log growth and both portfolio growths for one path."""
    prices = simulate_paths(replace(config, seed=seed))
    assets = np.log(prices[-1] / prices[0])
    rebalanced = terminal_log_growth(rebalanced_portfolio(prices, config.weights))
    buy_hold = terminal_log_growth(buy_and_hold_portfolio(prices, config.weights))
    return assets, rebalanced, buy_hold


def simulate_market(
    config: MarketConfig,
    n_paths: int,
    on_path: Callable[[int, int], None] | None = None,
) -> MarketResult:
    """Run many independent market paths and compare three strategies.

    Args:
        config: Market parameters.
        n_paths: Number of independent paths.
        on_path: Optional callback receiving ``(completed_paths, n_paths)``
            roughly every five percent of the run.

    Returns:
        A :class:`MarketResult` with terminal log growth for every asset,
        the rebalanced portfolio, and the buy-and-hold portfolio.

    Raises:
        ValueError: If ``n_paths`` is not positive.
    """
    if n_paths <= 0:
        raise ValueError("n_paths must be positive")
    assets = np.empty((n_paths, config.n_assets))
    rebalanced = np.empty(n_paths)
    buy_hold = np.empty(n_paths)
    report_every = max(1, n_paths // 20)
    for index in range(n_paths):
        assets[index], rebalanced[index], buy_hold[index] = _path_growth(
            config, config.seed + index
        )
        if on_path is not None and (index + 1) % report_every == 0:
            on_path(index + 1, n_paths)
    if on_path is not None and n_paths % report_every != 0:
        on_path(n_paths, n_paths)
    return MarketResult(
        asset_log_growth=assets,
        rebalanced_log_growth=rebalanced,
        buy_hold_log_growth=buy_hold,
        config=config,
    )
