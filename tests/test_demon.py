"""Tests for the Maxwell's demon gas."""

import math

from maxwell_ec.constants import LN2
from maxwell_ec.demon import DemonConfig, simulate_demon
from maxwell_ec.lab import demon_payload


def test_demon_creates_a_temperature_gap():
    result = simulate_demon(DemonConfig(n_particles=100, n_steps=5000, frame_every=500))
    assert result.gap > 0.4
    assert result.actions > 0
    assert math.isclose(result.erasure_cost, result.actions * LN2)


def test_demon_off_stays_near_equilibrium():
    result = simulate_demon(
        DemonConfig(n_particles=100, n_steps=5000, frame_every=500, demon=False)
    )
    assert abs(result.gap) < 0.5


def test_same_seed_reproduces_the_run():
    config = DemonConfig(n_particles=40, n_steps=500, frame_every=100)
    first = simulate_demon(config)
    second = simulate_demon(config)
    assert (first.positions == second.positions).all()


def test_payload_has_one_row_per_particle():
    payload = demon_payload(steps=1000, n_particles=40)
    assert len(payload["frames"]) == 25
    assert len(payload["frames"][0]) == 40
    assert len(payload["fast"]) == 40
    assert payload["metrics"]["duration"] == 2.0
