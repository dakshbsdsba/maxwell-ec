"""Specification tests for the Szilard engine bookkeeping."""

import math

import pytest

from maxwell_ec.entropy_audit import ideal_cycle_audit
from maxwell_ec.information import (
    binary_entropy,
    correct_branch_work,
    expected_partial_work,
    mutual_information_bits,
    optimal_work_from_measurement,
    partial_expansion_fraction,
    wrong_branch_work,
)
from maxwell_ec.szilard import (
    landauer_cost,
    simulate_cycles,
    work_per_cycle,
)


def test_ideal_work_is_kT_ln_2():
    assert work_per_cycle(1.0) == pytest.approx(math.log(2.0))
    assert work_per_cycle(2.5) == pytest.approx(2.5 * math.log(2.0))


def test_landauer_cost_matches_ideal_work():
    assert landauer_cost(1.0) == pytest.approx(work_per_cycle(1.0))


def test_negative_thermal_energy_is_rejected():
    with pytest.raises(ValueError):
        work_per_cycle(-1.0)
    with pytest.raises(ValueError):
        landauer_cost(-1.0)


def test_binary_entropy_is_zero_at_certainty():
    assert binary_entropy(0.0) == 0.0
    assert binary_entropy(1.0) == 0.0
    assert binary_entropy(0.5) == pytest.approx(math.log(2.0))


def test_binary_entropy_rejects_invalid_probability():
    with pytest.raises(ValueError):
        binary_entropy(-0.1)
    with pytest.raises(ValueError):
        binary_entropy(1.1)


def test_mutual_information_is_one_bit_without_error():
    assert mutual_information_bits(0.0) == pytest.approx(1.0)


def test_mutual_information_is_zero_at_random_measurement():
    assert mutual_information_bits(0.5) == pytest.approx(0.0)


def test_partial_expansion_fraction_matches_error_rate():
    assert partial_expansion_fraction(0.0) == 1.0
    assert partial_expansion_fraction(0.1) == pytest.approx(0.8)
    assert partial_expansion_fraction(0.5) == 0.0


def test_partial_expansion_saturates_information_bound():
    for error_rate in (0.01, 0.05, 0.1, 0.2, 0.5):
        bound = optimal_work_from_measurement(1.0, error_rate)
        expected = expected_partial_work(1.0, error_rate)
        assert expected == pytest.approx(bound)


def test_wrong_branch_work_is_negative():
    assert wrong_branch_work(1.0, 0.1) < 0.0
    assert correct_branch_work(1.0, 0.1) > 0.0


def test_ideal_cycle_entropy_sums_to_zero():
    audit = ideal_cycle_audit(1.0)
    total = sum(stage.total_entropy_change for stage in audit)
    assert total == pytest.approx(0.0)


def test_ideal_cycle_work_sums_to_zero():
    audit = ideal_cycle_audit(1.0)
    assert sum(stage.work for stage in audit) == pytest.approx(0.0)


def test_simulated_cycles_net_to_zero():
    batch = simulate_cycles(500, kT=1.0, seed=0)
    assert batch.net_work.mean() == pytest.approx(0.0)
    assert batch.work_extracted.mean() == pytest.approx(math.log(2.0))


def test_noisy_cycles_extract_less():
    clean = simulate_cycles(2_000, kT=1.0, error_rate=0.0, seed=0)
    noisy = simulate_cycles(2_000, kT=1.0, error_rate=0.2, seed=0)
    assert noisy.work_extracted.mean() < clean.work_extracted.mean()


def test_empty_batch_cannot_be_summarized():
    batch = simulate_cycles(1, kT=1.0, seed=0)
    empty = type(batch)(
        work_extracted=batch.work_extracted[:0],
        erasure_cost=batch.erasure_cost[:0],
        measurement_errors=batch.measurement_errors[:0],
    )
    with pytest.raises(ValueError):
        empty.summary()
