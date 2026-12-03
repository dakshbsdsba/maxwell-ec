"""Szilard and ratchet simulations for the local web UI."""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from .ratchet import RatchetConfig, simulate_ratchet
from .szilard_sim import PistonConfig, simulate_piston
from .ui_validation import integer, number


def _szilard_metrics(result) -> list[dict]:
    """Return the Szilard metric cards."""
    return [
        {"label": "Measured", "value": result.mean_work, "unit": "kT"},
        {
            "label": "Std. error",
            "value": result.standard_error,
            "unit": "kT",
        },
        {
            "label": "Soft-wall exact",
            "value": result.exact_soft_wall,
            "unit": "kT",
        },
        {
            "label": "Hard-wall estimate",
            "value": result.hard_wall_estimate,
            "unit": "kT",
        },
        {
            "label": "kT ln 2",
            "value": result.hard_wall_exact,
            "unit": "kT",
        },
    ]


def _szilard_chart(result) -> dict:
    """Return the work histogram and its markers."""
    counts, edges = np.histogram(result.work, bins=24)
    return {
        "kind": "histogram",
        "bins": edges.tolist(),
        "counts": counts.tolist(),
        "markers": [
            {"label": "mean", "value": result.mean_work},
            {"label": "kT ln 2", "value": result.hard_wall_exact},
        ],
    }


def run_szilard(params: dict) -> dict:
    """Run the Langevin piston with the UI's smaller defaults."""
    cycles = integer(params, "cycles", 200, 50, 500)
    stiffness = number(params, "stiffness", 100.0, 20.0, 1_000.0)
    kT = number(params, "kT", 1.0, 0.2, 3.0)
    steps = integer(params, "steps", 20_000, 5_000, 30_000)
    config = PistonConfig(
        n_cycles=cycles,
        n_steps=steps,
        stiffness=stiffness,
        kT=kT,
        seed=0,
    )
    result = simulate_piston(config)
    return {
        "experiment": "szilard",
        "title": "Soft-wall piston, finite-time protocol",
        "metrics": _szilard_metrics(result),
        "chart": _szilard_chart(result),
        "notes": (
            "The raw work depends on the wall stiffness. The hard-wall "
            "estimate adds the exact soft-wall correction."
        ),
    }


def _ratchet_metrics(asymmetric, symmetric, period) -> list[dict]:
    """Return the ratchet metric cards."""
    return [
        {
            "label": "Asymmetric",
            "value": asymmetric.current,
            "unit": "current",
        },
        {
            "label": "Std. error",
            "value": asymmetric.current_stderr,
            "unit": "current",
        },
        {
            "label": "Symmetric",
            "value": symmetric.current,
            "unit": "current",
        },
        {"label": "Period", "value": period, "unit": "time"},
    ]


def _ratchet_chart(asymmetric, symmetric) -> dict:
    """Return the asymmetric/symmetric bar chart."""
    return {
        "kind": "bars",
        "labels": ["asymmetric", "symmetric"],
        "values": [asymmetric.current, symmetric.current],
    }


def run_ratchet(params: dict) -> dict:
    """Run the flashing ratchet against its symmetric control."""
    period = number(params, "period", 0.1, 0.02, 0.5)
    barrier = number(params, "barrier", 2.0, 0.5, 4.0)
    asymmetry = number(params, "asymmetry", 0.25, 0.0, 0.6)
    particles = integer(params, "particles", 500, 100, 1_000)
    cycles = integer(params, "cycles", 50, 20, 100)
    kT = number(params, "kT", 1.0, 0.2, 3.0)
    base = RatchetConfig(
        n_particles=particles,
        period=period,
        n_cycles=cycles,
        barrier=barrier,
        asymmetry=asymmetry,
        kT=kT,
        seed=0,
    )
    asymmetric = simulate_ratchet(base)
    symmetric = simulate_ratchet(replace(base, potential="symmetric"))
    return {
        "experiment": "ratchet",
        "title": "Flashing asymmetric potential",
        "metrics": _ratchet_metrics(asymmetric, symmetric, period),
        "chart": _ratchet_chart(asymmetric, symmetric),
        "notes": (
            "The symmetric control shows that the current comes from the "
            "asymmetry, not from the flashing alone."
        ),
    }
