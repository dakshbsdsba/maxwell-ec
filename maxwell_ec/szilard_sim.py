"""Langevin simulation of a one-particle piston with a soft wall.

The engine is a single overdamped particle in a one-dimensional box. A
partition at ``L/2`` is inserted after the particle's side is measured. The
piston then moves from ``L/2`` to ``L`` and the particle pushes it outward.

The wall is modeled as a quadratic spring rather than a hard wall so the
Langevin equation stays smooth. A hard wall changes the partition function
from ``L`` to ``L + c`` with ``c = sqrt(pi kT / (2 kappa))``. The exact
reversible work for the soft wall is therefore ``kT ln((L_f + c)/(L_i + c))``.
The module reports that exact value, the measured value, and the correction
that recovers the hard-wall result ``kT ln 2``.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .constants import DEFAULT_KT, DEFAULT_SEED, LN2


@dataclass(frozen=True)
class PistonConfig:
    """Parameters for the moving-wall simulation.

    Attributes:
        n_cycles: Number of independent engine cycles.
        n_steps: Number of Langevin steps per cycle.
        dt: Time step.
        kT: Thermal energy.
        gamma: Friction coefficient.
        stiffness: Spring constant of the soft wall.
        length_initial: Box length when the expansion starts.
        length_final: Box length when the expansion ends.
        equilibration_steps: Steps used to equilibrate at the initial length.
        seed: Seed for the random number generator.
    """

    n_cycles: int = 600
    n_steps: int = 100_000
    dt: float = 2e-3
    kT: float = DEFAULT_KT
    gamma: float = 1.0
    stiffness: float = 100.0
    length_initial: float = 1.0
    length_final: float = 2.0
    equilibration_steps: int = 3_000
    seed: int = DEFAULT_SEED

    def __post_init__(self) -> None:
        """Validate the configuration."""
        if self.n_cycles <= 0:
            raise ValueError("n_cycles must be positive")
        if self.n_steps <= 0:
            raise ValueError("n_steps must be positive")
        if self.dt <= 0.0:
            raise ValueError("dt must be positive")
        if self.kT < 0.0:
            raise ValueError("kT must be non-negative")
        if self.gamma <= 0.0:
            raise ValueError("gamma must be positive")
        if self.stiffness <= 0.0:
            raise ValueError("stiffness must be positive")
        if self.length_initial <= 0.0:
            raise ValueError("length_initial must be positive")
        if self.length_final <= self.length_initial:
            raise ValueError("length_final must exceed length_initial")
        if self.equilibration_steps < 0:
            raise ValueError("equilibration_steps must be non-negative")


def soft_wall_offset(kT: float, stiffness: float) -> float:
    """Return the length added by the soft wall to the partition function.

    Args:
        kT: Thermal energy.
        stiffness: Spring constant of the wall.

    Returns:
        ``sqrt(pi kT / (2 stiffness))``.

    Raises:
        ValueError: If ``kT`` is negative or ``stiffness`` is not positive.
    """
    if kT < 0.0:
        raise ValueError("kT must be non-negative")
    if stiffness <= 0.0:
        raise ValueError("stiffness must be positive")
    return math.sqrt(math.pi * kT / (2.0 * stiffness))


def soft_wall_free_energy(length: float, kT: float, stiffness: float) -> float:
    """Return the soft-wall free energy up to an additive constant.

    Args:
        length: Box length.
        kT: Thermal energy.
        stiffness: Spring constant of the wall.

    Returns:
        ``-kT ln(length + c)`` with ``c`` from :func:`soft_wall_offset`.
    """
    if length <= 0.0:
        raise ValueError("length must be positive")
    return -kT * math.log(length + soft_wall_offset(kT, stiffness))


def exact_soft_wall_work(config: PistonConfig) -> float:
    """Return the reversible work done by the particle on the soft wall."""
    initial = soft_wall_free_energy(config.length_initial, config.kT, config.stiffness)
    final = soft_wall_free_energy(config.length_final, config.kT, config.stiffness)
    return initial - final


def hard_wall_work(config: PistonConfig) -> float:
    """Return the ideal hard-wall work ``kT ln(L_f / L_i)``."""
    return config.kT * math.log(config.length_final / config.length_initial)


def hard_wall_correction(config: PistonConfig) -> float:
    """Return the correction that turns soft-wall work into hard-wall work."""
    return hard_wall_work(config) - exact_soft_wall_work(config)


@dataclass(frozen=True)
class PistonResult:
    """Measured work from a batch of moving-wall cycles."""

    work: np.ndarray
    config: PistonConfig

    @property
    def mean_work(self) -> float:
        """Return the mean work per cycle."""
        return float(self.work.mean())

    @property
    def standard_error(self) -> float:
        """Return the standard error of the mean work."""
        return float(self.work.std(ddof=1) / math.sqrt(self.work.size))

    @property
    def exact_soft_wall(self) -> float:
        """Return the exact reversible work for the soft wall."""
        return exact_soft_wall_work(self.config)

    @property
    def hard_wall_estimate(self) -> float:
        """Return the measured work corrected to the hard-wall limit."""
        return self.mean_work + hard_wall_correction(self.config)

    @property
    def hard_wall_exact(self) -> float:
        """Return the ideal hard-wall work, which is ``kT ln 2``."""
        return hard_wall_work(self.config)

    def summary(self) -> dict[str, float]:
        """Return the measured and exact work values."""
        return {
            "cycles": float(self.work.size),
            "mean_work": self.mean_work,
            "stderr_work": self.standard_error,
            "exact_soft_wall_work": self.exact_soft_wall,
            "hard_wall_estimate": self.hard_wall_estimate,
            "hard_wall_exact": self.hard_wall_exact,
            "ideal_kt_ln2": self.config.kT * LN2,
        }


def _wall_force(x: np.ndarray, length: np.ndarray, stiffness: float) -> np.ndarray:
    """Return the force from the quadratic wall."""
    return np.where(x > length, -stiffness * (x - length), 0.0)


def _langevin_step(
    x: np.ndarray,
    length: np.ndarray,
    config: PistonConfig,
    rng: np.random.Generator,
) -> np.ndarray:
    """Advance the particle one overdamped Langevin step."""
    force = _wall_force(x, length, config.stiffness)
    noise = rng.normal(size=x.size)
    x = x + (force / config.gamma) * config.dt
    x = x + math.sqrt(2.0 * config.kT * config.dt / config.gamma) * noise
    return np.abs(x)


def _equilibrate(
    x: np.ndarray, config: PistonConfig, rng: np.random.Generator
) -> np.ndarray:
    """Relax the particle at the initial box length."""
    length = np.full(x.size, config.length_initial)
    for _ in range(config.equilibration_steps):
        x = _langevin_step(x, length, config, rng)
    return x


def simulate_piston(
    config: PistonConfig,
    on_step: Callable[[int, int], None] | None = None,
) -> PistonResult:
    """Simulate many independent Szilard cycles with a moving soft wall.

    Args:
        config: Simulation parameters.
        on_step: Optional callback receiving ``(completed_steps, total_steps)``
            roughly every one percent of the protocol.

    Returns:
        A :class:`PistonResult` with one work value per cycle.
    """
    rng = np.random.default_rng(config.seed)
    x = rng.uniform(0.0, config.length_initial, config.n_cycles)
    x = _equilibrate(x, config, rng)
    length = np.full(config.n_cycles, config.length_initial)
    work = np.zeros(config.n_cycles)
    report_every = max(1, config.n_steps // 100)
    for step in range(config.n_steps):
        fraction = (step + 1) / config.n_steps
        new_length = (
            config.length_initial
            + (config.length_final - config.length_initial) * fraction
        )
        delta_length = new_length - length
        work += np.where(
            x > length,
            config.stiffness * (x - length) * delta_length,
            0.0,
        )
        length = new_length
        x = _langevin_step(x, length, config, rng)
        if on_step is not None and (step + 1) % report_every == 0:
            on_step(step + 1, config.n_steps)
    if on_step is not None and config.n_steps % report_every != 0:
        on_step(config.n_steps, config.n_steps)
    return PistonResult(work=work, config=config)
