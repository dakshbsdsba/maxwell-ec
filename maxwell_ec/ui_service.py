"""Dispatch and defaults for the local web UI.

The concrete simulations live in ``ui_portfolio`` and ``ui_physics``. This
module only validates the envelope and routes the request, so the web
layer has one small, stable entry point.
"""

from __future__ import annotations

from .ui_physics import run_ratchet, run_szilard
from .ui_portfolio import run_portfolio, run_round_trip


def defaults() -> dict:
    """Return the default slider values for every experiment."""
    return {
        "portfolio": {
            "volatility": 0.4,
            "correlation": 0.0,
            "cost_bps": 5,
            "rebalance_days": 21,
            "years": 5,
            "paths": 600,
        },
        "round_trip": {
            "gain_pct": 100,
            "loss_pct": 50,
            "cost_bps": 10,
            "weight": 0.5,
        },
        "szilard": {
            "cycles": 200,
            "stiffness": 100,
            "kT": 1.0,
            "steps": 20_000,
        },
        "ratchet": {
            "period": 0.1,
            "barrier": 2.0,
            "asymmetry": 0.25,
            "particles": 500,
            "cycles": 50,
            "kT": 1.0,
        },
    }


def run_experiment(payload: dict) -> dict:
    """Dispatch one experiment request.

    Args:
        payload: ``{"experiment": "...", "params": {...}}``.

    Returns:
        A JSON-serializable result with metrics, a chart, and notes.

    Raises:
        ValueError: If the experiment or a parameter is invalid.
    """
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    experiment = payload.get("experiment")
    params = payload.get("params") or {}
    if not isinstance(params, dict):
        raise ValueError("params must be an object")
    if experiment == "portfolio":
        return run_portfolio(params)
    if experiment == "round_trip":
        return run_round_trip(params)
    if experiment == "szilard":
        return run_szilard(params)
    if experiment == "ratchet":
        return run_ratchet(params)
    raise ValueError("unknown experiment")
