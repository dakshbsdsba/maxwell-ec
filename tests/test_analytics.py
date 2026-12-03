"""Specification tests for the closed-form portfolio analytics."""

import math

import numpy as np
import pytest

from maxwell_ec.analytics import (
    excess_growth,
    expected_log_growth,
    portfolio_variance,
    simulate_with_costs,
    turnover,
    weighted_average_variance,
)
from maxwell_ec.portfolio import MarketConfig


def test_portfolio_variance_of_one_asset():
    variance = portfolio_variance((1.0,), (0.2,), 0.0)
    assert variance == pytest.approx(0.04)


def test_weighted_average_variance_of_equal_weights():
    average = weighted_average_variance((0.5, 0.5), (0.2, 0.4))
    assert average == pytest.approx(0.5 * 0.04 + 0.5 * 0.16)


def test_excess_growth_is_nonnegative():
    for correlation in (-0.5, -0.2, 0.0, 0.3, 0.8):
        value = excess_growth((0.5, 0.5), (0.2, 0.4), correlation)
        assert value >= 0.0


def test_excess_growth_is_zero_for_perfect_correlation():
    value = excess_growth((0.5, 0.5), (0.2, 0.2), 1.0)
    assert value == pytest.approx(0.0, abs=1e-12)


def test_excess_growth_is_zero_for_one_asset():
    value = excess_growth((1.0,), (0.3,), 0.0)
    assert value == pytest.approx(0.0)


def test_expected_growth_for_zero_arithmetic_drift_is_negative():
    value = expected_log_growth((0.5, 0.5), (0.2, 0.2), 0.0, drift="zero_arithmetic")
    assert value == pytest.approx(-0.5 * 0.02)
    assert value < 0.0


def test_unknown_drift_is_rejected():
    with pytest.raises(ValueError):
        expected_log_growth((0.5, 0.5), (0.2, 0.2), 0.0, drift="other")


def test_turnover_of_a_half_rebalance():
    before = np.array([0.5, 0.5])
    after = np.array([0.6, 0.4])
    assert turnover(before, after) == pytest.approx(0.1)


def test_costs_reduce_final_value():
    config = MarketConfig(
        n_steps=252,
        dt=1.0 / 252.0,
        volatilities=(0.3, 0.3),
        seed=0,
    )
    free = simulate_with_costs(config, 0.0, 21, seed=0)
    costly = simulate_with_costs(config, 0.002, 21, seed=0)
    assert costly.final_value < free.final_value
    assert costly.total_cost > 0.0


def test_cost_result_growth_is_finite():
    config = MarketConfig(n_steps=252, dt=1.0 / 252.0, seed=0)
    result = simulate_with_costs(config, 0.001, 21, seed=0)
    assert math.isfinite(result.annualized_growth)
    assert result.values.size == config.n_steps + 1
