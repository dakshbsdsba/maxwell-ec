"""Specification tests for synthetic markets and rebalancing."""

import math

import numpy as np
import pytest

from maxwell_ec.portfolio import (
    MarketConfig,
    buy_and_hold_portfolio,
    correlation_matrix,
    rebalanced_portfolio,
    simulate_market,
    simulate_paths,
    terminal_log_growth,
    two_asset_round_trip,
)


def test_round_trip_assets_end_flat():
    trip = two_asset_round_trip()
    assert trip.asset_total_returns == pytest.approx([0.0, 0.0])


def test_round_trip_rebalanced_portfolio_grows():
    trip = two_asset_round_trip()
    assert trip.rebalanced_total_return == pytest.approx(0.5625)


def test_round_trip_log_growth_per_period():
    trip = two_asset_round_trip()
    assert trip.rebalanced_log_growth_per_period == pytest.approx(math.log(1.25))


def test_rebalanced_portfolio_matches_manual_calculation():
    prices = np.array([[1.0, 1.0], [1.2, 0.9], [1.1, 1.1]])
    values = rebalanced_portfolio(prices, (0.5, 0.5))
    assert values[1] == pytest.approx(1.05)
    second_return = 0.5 * (1.1 / 1.2 - 1.0) + 0.5 * (1.1 / 0.9 - 1.0)
    assert values[2] == pytest.approx(1.05 * (1.0 + second_return))


def test_buy_and_hold_equals_weighted_asset_values():
    prices = np.array([[1.0, 2.0], [1.1, 1.8], [0.9, 2.2]])
    weights = (0.4, 0.6)
    values = buy_and_hold_portfolio(prices, weights)
    expected = prices @ (np.asarray(weights) / prices[0])
    assert values == pytest.approx(expected)


def test_terminal_log_growth_rejects_short_paths():
    with pytest.raises(ValueError):
        terminal_log_growth(np.array([1.0]))


def test_correlation_matrix_is_symmetric_with_unit_diagonal():
    matrix = correlation_matrix(3, 0.25)
    assert np.allclose(matrix, matrix.T)
    assert np.allclose(np.diag(matrix), 1.0)


def test_market_configuration_rejects_bad_weights():
    with pytest.raises(ValueError):
        MarketConfig(weights=(0.4, 0.4))
    with pytest.raises(ValueError):
        MarketConfig(weights=(0.5, -0.5, 1.0), n_assets=3)


def test_zero_log_drift_market_has_positive_rebalanced_growth():
    config = MarketConfig(
        n_steps=2_520,
        dt=1.0 / 252.0,
        volatilities=(0.4, 0.4),
        drift="zero_log",
        seed=0,
    )
    result = simulate_market(config, n_paths=500)
    expected = 0.04 * 10.0
    assert result.rebalanced_log_growth.mean() == pytest.approx(expected, abs=0.08)


def test_zero_arithmetic_drift_market_loses_money():
    config = MarketConfig(
        n_steps=2_520,
        dt=1.0 / 252.0,
        volatilities=(0.4, 0.4),
        drift="zero_arithmetic",
        seed=0,
    )
    result = simulate_market(config, n_paths=500)
    assert result.rebalanced_log_growth.mean() < 0.0


def test_simulate_paths_has_expected_shape():
    config = MarketConfig(n_steps=10, dt=1.0 / 252.0, seed=0)
    prices = simulate_paths(config)
    assert prices.shape == (11, 2)
    assert np.allclose(prices[0], 1.0)
