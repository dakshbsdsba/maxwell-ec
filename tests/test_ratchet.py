"""Specification tests for the flashing ratchet."""

import pytest

from maxwell_ec.ratchet import (
    RatchetConfig,
    asymmetric_force,
    record_trajectory,
    simulate_ratchet,
    symmetric_force,
)


def test_forces_are_periodic():
    x = 0.37
    assert asymmetric_force(x, 2.0, 0.25) == pytest.approx(
        asymmetric_force(x + 1.0, 2.0, 0.25)
    )
    assert symmetric_force(x, 2.0) == pytest.approx(symmetric_force(x + 1.0, 2.0))


def test_static_potential_has_no_current():
    config = RatchetConfig(mode="on", n_particles=1_000, n_cycles=100, seed=0)
    result = simulate_ratchet(config)
    assert result.current == pytest.approx(0.0, abs=0.03)


def test_free_diffusion_has_no_current():
    config = RatchetConfig(mode="off", n_particles=1_000, n_cycles=100, seed=0)
    result = simulate_ratchet(config)
    assert result.current == pytest.approx(0.0, abs=0.03)


def test_symmetric_flashing_has_no_current():
    config = RatchetConfig(
        potential="symmetric", n_particles=1_000, n_cycles=100, seed=0
    )
    result = simulate_ratchet(config)
    assert result.current == pytest.approx(0.0, abs=0.03)


def test_asymmetric_flashing_has_positive_current():
    config = RatchetConfig(n_particles=1_000, n_cycles=100, seed=0)
    result = simulate_ratchet(config)
    assert result.current > 0.05


def test_configuration_rejects_bad_values():
    with pytest.raises(ValueError):
        RatchetConfig(duty=0.0)
    with pytest.raises(ValueError):
        RatchetConfig(potential="unknown")
    with pytest.raises(ValueError):
        RatchetConfig(mode="unknown")
    with pytest.raises(ValueError):
        RatchetConfig(period=1e-6, dt=1e-3)


def test_trajectory_has_expected_shape():
    config = RatchetConfig(period=0.02, n_cycles=2, seed=0)
    trajectory = record_trajectory(config, n_particles=3)
    assert trajectory.position.shape[1] == 3
    assert trajectory.position.shape[0] == trajectory.time.size
    assert trajectory.potential_on.size == trajectory.time.size
