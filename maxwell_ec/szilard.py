"""Analytic bookkeeping for the Szilard engine and Landauer erasure.

The module separates three things that are easy to conflate:

1. The isothermal work extracted by one ideal Szilard cycle.
2. The work needed to erase the one bit the demon measured.
3. The entropy changes of the gas, the memory, and the environment.

All energies are in units of ``kT`` and all entropies are in units of
``k_B``. A caller that wants SI units multiplies by ``k_B`` and by the
actual temperature.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .constants import LN2
from .information import correct_branch_work, wrong_branch_work


def work_per_cycle(kT: float) -> float:
    """Return the isothermal work extracted by one ideal Szilard cycle.

    Args:
        kT: Thermal energy. Must be non-negative.

    Returns:
        The reversible work ``kT * ln(2)``.

    Raises:
        ValueError: If ``kT`` is negative.
    """
    if kT < 0.0:
        raise ValueError("kT must be non-negative")
    return kT * LN2


def landauer_cost(kT: float) -> float:
    """Return the minimum work needed to erase one bit at temperature ``T``.

    Args:
        kT: Thermal energy. Must be non-negative.

    Returns:
        The Landauer cost ``kT * ln(2)``.

    Raises:
        ValueError: If ``kT`` is negative.
    """
    if kT < 0.0:
        raise ValueError("kT must be non-negative")
    return kT * LN2


@dataclass(frozen=True)
class CycleResult:
    """One simulated Szilard cycle."""

    actual_side: int
    measured_side: int
    work_extracted: float
    erasure_cost: float

    @property
    def net_work(self) -> float:
        """Return the work left after the memory is erased."""
        return self.work_extracted - self.erasure_cost


@dataclass(frozen=True)
class CycleBatch:
    """A batch of independent Szilard cycles."""

    work_extracted: np.ndarray
    erasure_cost: np.ndarray
    measurement_errors: np.ndarray

    @property
    def net_work(self) -> np.ndarray:
        """Return the net work of every cycle."""
        return self.work_extracted - self.erasure_cost

    def summary(self) -> dict[str, float]:
        """Return the mean, standard error, and error rate of the batch."""
        count = self.work_extracted.size
        if count == 0:
            raise ValueError("cannot summarize an empty batch")
        return {
            "cycles": float(count),
            "mean_gross_work": float(self.work_extracted.mean()),
            "mean_net_work": float(self.net_work.mean()),
            "stderr_gross_work": float(
                self.work_extracted.std(ddof=1) / math.sqrt(count)
            ),
            "measurement_error_rate": float(self.measurement_errors.mean()),
        }


def measure(rng: np.random.Generator, error_rate: float) -> tuple[int, int]:
    """Draw the particle side and the demon's noisy measurement.

    Args:
        rng: Random number generator.
        error_rate: Probability that the measurement is wrong.

    Returns:
        A pair ``(actual_side, measured_side)``, each 0 or 1.
    """
    actual = int(rng.integers(0, 2))
    if rng.random() < error_rate:
        measured = 1 - actual
    else:
        measured = actual
    return actual, measured


def run_cycle(
    rng: np.random.Generator, kT: float, error_rate: float = 0.0
) -> CycleResult:
    """Run one cycle with a possibly noisy measurement.

    The demon uses the optimal partial expansion. When the measurement is
    correct, the partition moves by a fraction ``x = 1 - 2 e`` and extracts
    ``kT ln(1 + x)``. When the measurement is wrong, the partition moves in
    the wrong direction and the work is ``kT ln(1 - x)``, which is negative.
    The memory is erased at the end of every cycle.

    Args:
        rng: Random number generator.
        kT: Thermal energy.
        error_rate: Probability that the measurement is wrong.

    Returns:
        The cycle result.
    """
    actual, measured = measure(rng, error_rate)
    if measured == actual:
        extracted = correct_branch_work(kT, error_rate)
    else:
        extracted = wrong_branch_work(kT, error_rate)
    return CycleResult(
        actual_side=actual,
        measured_side=measured,
        work_extracted=extracted,
        erasure_cost=landauer_cost(kT),
    )


def simulate_cycles(
    n_cycles: int, kT: float, error_rate: float = 0.0, seed: int = 0
) -> CycleBatch:
    """Run a batch of independent Szilard cycles.

    Args:
        n_cycles: Number of cycles. Must be positive.
        kT: Thermal energy.
        error_rate: Probability that each measurement is wrong.
        seed: Seed for the random number generator.

    Returns:
        A :class:`CycleBatch` with one entry per cycle.

    Raises:
        ValueError: If ``n_cycles`` is not positive.
    """
    if n_cycles <= 0:
        raise ValueError("n_cycles must be positive")
    rng = np.random.default_rng(seed)
    results = [run_cycle(rng, kT, error_rate) for _ in range(n_cycles)]
    return CycleBatch(
        work_extracted=np.array([item.work_extracted for item in results]),
        erasure_cost=np.array([item.erasure_cost for item in results]),
        measurement_errors=np.array(
            [item.measured_side != item.actual_side for item in results]
        ),
    )
