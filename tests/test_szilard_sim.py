"""Specification tests for the moving-wall Szilard simulation."""

import math

import pytest

from maxwell_ec.szilard_sim import (
    PistonConfig,
    exact_soft_wall_work,
    hard_wall_correction,
    hard_wall_work,
    simulate_piston,
    soft_wall_free_energy,
    soft_wall_offset,
)


def test_soft_wall_offset_is_positive():
    assert soft_wall_offset(1.0, 100.0) > 0.0


def test_soft_wall_free_energy_decreases_with_length():
    short = soft_wall_free_energy(1.0, 1.0, 100.0)
    long = soft_wall_free_energy(2.0, 1.0, 100.0)
    assert long < short


def test_hard_wall_work_is_kT_ln_2():
    config = PistonConfig()
    assert hard_wall_work(config) == pytest.approx(math.log(2.0))


def test_soft_wall_work_is_below_hard_wall_work():
    config = PistonConfig()
    assert exact_soft_wall_work(config) < hard_wall_work(config)


def test_hard_wall_correction_is_positive():
    config = PistonConfig()
    assert hard_wall_correction(config) > 0.0


def test_configuration_rejects_bad_geometry():
    with pytest.raises(ValueError):
        PistonConfig(length_final=1.0)
    with pytest.raises(ValueError):
        PistonConfig(n_cycles=0)
    with pytest.raises(ValueError):
        PistonConfig(dt=0.0)


def test_simulation_produces_positive_work():
    config = PistonConfig(n_cycles=200, n_steps=20_000, dt=2e-3, seed=3)
    result = simulate_piston(config)
    assert result.work.size == config.n_cycles
    assert result.mean_work > 0.0
    assert result.mean_work < result.hard_wall_exact


def test_simulation_is_close_to_soft_wall_free_energy():
    config = PistonConfig(n_cycles=300, n_steps=50_000, dt=2e-3, seed=7)
    result = simulate_piston(config)
    assert result.mean_work == pytest.approx(result.exact_soft_wall, abs=0.05)
    assert result.hard_wall_estimate == pytest.approx(result.hard_wall_exact, abs=0.03)
