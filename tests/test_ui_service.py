"""Tests for the web UI simulation service."""

import pytest

from maxwell_ec.ui_service import defaults, run_experiment


def test_defaults_cover_every_experiment():
    data = defaults()
    assert set(data) == {"portfolio", "round_trip", "szilard", "ratchet"}


def test_round_trip_returns_metrics_and_line_chart():
    result = run_experiment(
        {
            "experiment": "round_trip",
            "params": {
                "gain_pct": 100,
                "loss_pct": 50,
                "cost_bps": 10,
                "weight": 0.5,
            },
        }
    )
    assert result["experiment"] == "round_trip"
    assert len(result["metrics"]) == 5
    assert result["chart"]["kind"] == "lines"
    assert len(result["chart"]["series"]) == 3


def test_portfolio_returns_bar_chart():
    result = run_experiment(
        {
            "experiment": "portfolio",
            "params": {
                "volatility": 0.2,
                "correlation": 0.0,
                "cost_bps": 0,
                "rebalance_days": 21,
                "years": 1,
                "paths": 50,
            },
        }
    )
    assert result["chart"]["kind"] == "bars"
    assert len(result["chart"]["values"]) == 4
    assert len(result["metrics"]) == 6


def test_szilard_returns_histogram():
    result = run_experiment(
        {
            "experiment": "szilard",
            "params": {
                "cycles": 50,
                "stiffness": 100,
                "kT": 1.0,
                "steps": 5000,
            },
        }
    )
    assert result["chart"]["kind"] == "histogram"
    assert len(result["chart"]["bins"]) == len(result["chart"]["counts"]) + 1


def test_ratchet_returns_bar_chart():
    result = run_experiment(
        {
            "experiment": "ratchet",
            "params": {
                "period": 0.1,
                "barrier": 2.0,
                "asymmetry": 0.25,
                "particles": 100,
                "cycles": 20,
                "kT": 1.0,
            },
        }
    )
    assert result["chart"]["kind"] == "bars"
    assert result["chart"]["labels"] == ["asymmetric", "symmetric"]


def test_out_of_range_parameter_is_rejected():
    with pytest.raises(ValueError):
        run_experiment(
            {
                "experiment": "portfolio",
                "params": {"volatility": 5.0},
            }
        )


def test_unknown_experiment_is_rejected():
    with pytest.raises(ValueError):
        run_experiment({"experiment": "nope", "params": {}})
