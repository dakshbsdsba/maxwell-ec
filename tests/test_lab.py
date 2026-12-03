"""Tests for the payload builders that feed the local UI."""

import json
import math

import pytest

from maxwell_ec.constants import LN2
from maxwell_ec.information import mutual_information_bits
from maxwell_ec.lab import (
    market_config,
    monte_carlo_paths,
    path_metrics,
    portfolio_monte_carlo,
    portfolio_payload,
    ratchet_payload,
    szilard_payload,
)


def test_market_weights_sum_to_one_with_cash():
    config = market_config(0.4, 252, 3, 0.2, 0.6, "zero_log", 1)
    assert config.n_assets == 4
    assert math.isclose(sum(config.weights), 1.0)
    assert config.volatilities[-1] == 0.0


def test_correlation_is_clamped_to_the_feasible_range():
    config = market_config(0.4, 21, 8, -0.5, 0.5, "zero_log", 1)
    assert math.isclose(config.correlation, -0.125, abs_tol=1e-3)


def test_payload_echoes_the_clamped_correlation():
    payload = portfolio_payload(0.4, 21, 8, -0.5, 0.5, 5, 0.0, "zero_log", 1000.0)
    assert math.isclose(payload["market"]["correlation"], -0.125, abs_tol=1e-3)
    payload = portfolio_payload(
        0.4,
        21,
        8,
        -0.5,
        0.5,
        5,
        0.0,
        "zero_log",
        1000.0,
        model="binomial",
        up=1.0,
        down=0.5,
        probability=0.5,
    )
    assert math.isclose(payload["market"]["correlation"], -0.125, abs_tol=1e-3)


def test_all_cash_portfolio_is_flat():
    payload = portfolio_payload(0.4, 21, 2, 0.0, 0.0, 5, 0.001, "zero_log", 1000.0)
    series = payload["series"]["rebalanced"]
    assert max(series) == min(series) == 1000.0
    assert payload["metrics"]["fees"] == 0.0


def test_monte_carlo_path_count_shrinks_with_horizon():
    assert monte_carlo_paths(504, 200) == 200
    assert monte_carlo_paths(1000, 200) == 80
    assert monte_carlo_paths(2000, 200) == 40
    assert monte_carlo_paths(10000, 500) == 20


def test_path_metrics_match_a_doubling():
    import numpy as np

    metrics = path_metrics(np.array([1.0, 1.0, 2.0]), 1.0)
    assert math.isclose(metrics["total_return"], 1.0)
    assert math.isclose(metrics["log_growth"], math.log(2.0) / 2.0)
    assert metrics["max_drawdown"] == 0.0


def test_portfolio_series_have_one_point_per_period():
    payload = portfolio_payload(0.4, 21, 2, 0.0, 0.5, 5, 0.0, "zero_log", 1000.0)
    assert len(payload["series"]["rebalanced"]) == 22
    assert payload["series"]["rebalanced"][0] == 1000.0
    assert payload["series"]["cash"] == [1000.0] * 22


def test_zero_arithmetic_theory_is_negative():
    payload = portfolio_payload(0.4, 21, 2, 0.0, 0.5, 5, 0.0, "zero_arithmetic", 1000.0)
    assert payload["theory"]["expected_log_growth"] < 0.0
    assert payload["theory"]["excess_growth"] > 0.0


def test_monte_carlo_band_is_ordered():
    payload = portfolio_monte_carlo(
        0.4, 21, 2, 0.0, 0.5, 5, 0.0, "zero_log", 1000.0, paths=20
    )
    for low, mid, high in zip(
        payload["bands"]["p10"], payload["bands"]["p50"], payload["bands"]["p90"]
    ):
        assert low <= mid <= high
    assert len(payload["finals"]["rebalanced"]) == 20


def test_szilard_summary_matches_the_information_bound():
    payload = szilard_payload(0.1, 1.0, 20)
    summary = payload["summary"]
    expected = LN2 * mutual_information_bits(0.1)
    assert math.isclose(summary["expected_gross"], expected, rel_tol=1e-9)
    assert math.isclose(summary["fraction"], 0.8)
    assert len(payload["cycles"]) == 20


def test_ratchet_frames_are_wrapped_and_finite():
    payload = ratchet_payload(0.25, 2.0, 0.1, 0.5, 1.0, 20, 1)
    frames = payload["frames"]["asymmetric"]
    assert len(frames) == len(payload["frames"]["symmetric"])
    assert all(0.0 <= value < 1.0 for row in frames for value in row)
    assert math.isfinite(payload["current"]["asymmetric"])


@pytest.mark.parametrize(
    "payload",
    [
        portfolio_payload(0.4, 21, 2, 0.0, 0.5, 5, 0.001, "zero_log", 1000.0),
        szilard_payload(0.1, 1.0, 5),
    ],
)
def test_payloads_are_strict_json(payload):
    json.dumps(payload, allow_nan=False)
