"""Tests for the explicit binomial market."""

import math

import numpy as np

from maxwell_ec.binomial import (
    BinomialConfig,
    rebalanced_from_prices,
    simulate_paths,
)
from maxwell_ec.lab import portfolio_payload


def _config(**overrides):
    base = {
        "n_assets": 2,
        "n_steps": 1,
        "up": (1.0, 0.0),
        "down": (0.5, 0.0),
        "probability": 0.5,
        "correlation": 0.0,
        "weights": (0.5, 0.5),
        "seed": 1,
    }
    base.update(overrides)
    return BinomialConfig(**base)


def test_all_up_path_doubles_each_step():
    prices = simulate_paths(
        _config(
            probability=1.0,
            n_steps=3,
            n_assets=1,
            up=(1.0,),
            down=(0.5,),
            weights=(1.0,),
        )
    )
    assert np.allclose(prices[:, 0], [1.0, 2.0, 4.0, 8.0])


def test_all_down_path_halves_each_step():
    prices = simulate_paths(
        _config(
            probability=0.0,
            n_steps=2,
            n_assets=1,
            up=(1.0,),
            down=(0.5,),
            weights=(1.0,),
        )
    )
    assert np.allclose(prices[:, 0], [1.0, 0.5, 0.25])


def test_half_weight_portfolio_matches_the_closed_form():
    up = rebalanced_from_prices(np.array([[1.0, 1.0], [2.0, 1.0]]), (0.5, 0.5), 0.0, 1)
    down = rebalanced_from_prices(
        np.array([[1.0, 1.0], [0.5, 1.0]]), (0.5, 0.5), 0.0, 1
    )
    assert math.isclose(up.values[-1], 1.5)
    assert math.isclose(down.values[-1], 0.75)
    expected = 0.5 * math.log(1.5) + 0.5 * math.log(0.75)
    assert math.isclose(expected, math.log(math.sqrt(1.125)), rel_tol=1e-12)


def test_costs_reduce_the_value():
    prices = np.array([[1.0, 1.0], [2.0, 1.0], [1.0, 1.0]])
    free = rebalanced_from_prices(prices, (0.5, 0.5), 0.0, 1)
    paid = rebalanced_from_prices(prices, (0.5, 0.5), 0.01, 1)
    assert paid.values[-1] < free.values[-1]
    assert paid.total_cost > 0.0


def test_correlation_leaves_marginals_unchanged():
    config = _config(n_steps=200, probability=0.5, correlation=0.8)
    prices = simulate_paths(config)
    returns = prices[1:, 0] / prices[:-1, 0] - 1.0
    assert set(np.round(returns, 10)) == {1.0, -0.5}


def test_payload_labels_the_binomial_model():
    payload = portfolio_payload(
        0.4,
        20,
        1,
        0.0,
        0.5,
        1,
        0.0,
        "zero_log",
        10000.0,
        model="binomial",
        up=1.0,
        down=0.5,
        probability=0.5,
    )
    assert payload["market"]["model"] == "binomial"
    assert len(payload["series"]["rebalanced"]) == 21
    assert payload["series"]["rebalanced"][0] == 10000.0
    assert payload["theory"]["excess_growth"] > 0.0
