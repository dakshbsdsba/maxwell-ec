"""Flashing Brownian ratchet simulations.

The ratchet is an overdamped particle in a periodic asymmetric potential
``V(x) = B [sin(2 pi x) + a sin(4 pi x)]``. The potential is switched on for
a fraction of every cycle and off for the rest. A symmetric potential is
included as a control. With a static potential the equilibrium current is
zero. With a flashed asymmetric potential the particle rectifies its own
thermal fluctuations into a net current.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from .constants import DEFAULT_KT, DEFAULT_SEED


@dataclass(frozen=True)
class RatchetConfig:
    """Parameters for a flashing ratchet.

    Attributes:
        n_particles: Number of independent particles in the ensemble.
        period: Duration of one on-off cycle.
        duty: Fraction of the cycle for which the potential is on.
        n_cycles: Number of on-off cycles.
        dt: Time step.
        kT: Thermal energy.
        gamma: Friction coefficient.
        barrier: Overall height scale of the potential.
        asymmetry: Strength of the second harmonic.
        seed: Seed for the random number generator.
        potential: Either ``"asymmetric"`` or ``"symmetric"``.
        mode: ``"flashing"``, ``"on"``, or ``"off"``.
    """

    n_particles: int = 2_000
    period: float = 0.1
    duty: float = 0.5
    n_cycles: int = 200
    dt: float = 1e-3
    kT: float = DEFAULT_KT
    gamma: float = 1.0
    barrier: float = 2.0
    asymmetry: float = 0.25
    seed: int = DEFAULT_SEED
    potential: str = "asymmetric"
    mode: str = "flashing"

    def __post_init__(self) -> None:
        """Validate the configuration."""
        if self.n_particles <= 0:
            raise ValueError("n_particles must be positive")
        if self.period <= 0.0:
            raise ValueError("period must be positive")
        if self.period < 2.0 * self.dt:
            raise ValueError("period must contain at least two time steps")
        if not 0.0 < self.duty < 1.0:
            raise ValueError("duty must lie strictly between 0 and 1")
        if self.n_cycles <= 0:
            raise ValueError("n_cycles must be positive")
        if self.dt <= 0.0:
            raise ValueError("dt must be positive")
        if self.kT < 0.0:
            raise ValueError("kT must be non-negative")
        if self.gamma <= 0.0:
            raise ValueError("gamma must be positive")
        if self.barrier <= 0.0:
            raise ValueError("barrier must be positive")
        if self.potential not in {"asymmetric", "symmetric"}:
            raise ValueError("potential must be 'asymmetric' or 'symmetric'")
        if self.mode not in {"flashing", "on", "off"}:
            raise ValueError("mode must be 'flashing', 'on', or 'off'")


def asymmetric_force(x: np.ndarray, barrier: float, asymmetry: float) -> np.ndarray:
    """Return the force from the asymmetric ratchet potential."""
    angle = 2.0 * np.pi * x
    return -barrier * (
        2.0 * np.pi * np.cos(angle) + 4.0 * np.pi * asymmetry * np.cos(2.0 * angle)
    )


def symmetric_force(x: np.ndarray, barrier: float) -> np.ndarray:
    """Return the force from the symmetric control potential."""
    return -barrier * 2.0 * np.pi * np.sin(2.0 * np.pi * x)


def _force(x: np.ndarray, config: RatchetConfig, on: bool) -> np.ndarray:
    """Return the force for the current potential state."""
    if not on:
        return np.zeros_like(x)
    if config.potential == "symmetric":
        return symmetric_force(x, config.barrier)
    return asymmetric_force(x, config.barrier, config.asymmetry)


def _is_on(config: RatchetConfig, step: int, on_steps: int) -> bool:
    """Return whether the potential is on at a given step."""
    if config.mode == "on":
        return True
    if config.mode == "off":
        return False
    return step < on_steps


@dataclass(frozen=True)
class RatchetResult:
    """Displacement of every particle after a ratchet run."""

    displacement: np.ndarray
    config: RatchetConfig

    @property
    def duration(self) -> float:
        """Return the total simulated time."""
        return self.config.n_cycles * self.config.period

    @property
    def current(self) -> float:
        """Return the mean displacement per unit time."""
        return float(self.displacement.mean() / self.duration)

    @property
    def current_stderr(self) -> float:
        """Return the standard error of the current."""
        count = self.displacement.size
        if count < 2:
            return 0.0
        return float(self.displacement.std(ddof=1) / np.sqrt(count) / self.duration)


def simulate_ratchet(config: RatchetConfig) -> RatchetResult:
    """Simulate an ensemble of overdamped particles in a flashing potential.

    Args:
        config: Simulation parameters.

    Returns:
        A :class:`RatchetResult` with the unwrapped displacement of every
        particle.
    """
    rng = np.random.default_rng(config.seed)
    x = rng.uniform(0.0, 1.0, config.n_particles)
    displacement = np.zeros(config.n_particles)
    steps_per_cycle = int(round(config.period / config.dt))
    on_steps = int(round(config.duty * steps_per_cycle))
    noise_scale = np.sqrt(2.0 * config.kT * config.dt / config.gamma)
    for _ in range(config.n_cycles):
        for step in range(steps_per_cycle):
            on = _is_on(config, step, on_steps)
            force = _force(x % 1.0, config, on)
            step_displacement = (
                force / config.gamma * config.dt
                + noise_scale * rng.normal(size=config.n_particles)
            )
            x = x + step_displacement
            displacement += step_displacement
    return RatchetResult(displacement=displacement, config=config)


def scan_periods(
    periods: tuple[float, ...], base_config: RatchetConfig
) -> list[RatchetResult]:
    """Run the ratchet at several flashing periods.

    Args:
        periods: Flashing periods to test.
        base_config: Template configuration.

    Returns:
        One result per period, in the same order.
    """
    results = []
    for index, period in enumerate(periods):
        config = replace(base_config, period=period, seed=base_config.seed + index)
        results.append(simulate_ratchet(config))
    return results


@dataclass(frozen=True)
class Trajectory:
    """A short recorded trajectory for plotting."""

    time: np.ndarray
    position: np.ndarray
    potential_on: np.ndarray


def record_trajectory(config: RatchetConfig, n_particles: int = 5) -> Trajectory:
    """Record a few particle trajectories over one or more cycles.

    Args:
        config: Simulation parameters. ``n_particles`` in the config is
            ignored in favor of the explicit argument.
        n_particles: Number of trajectories to record.

    Returns:
        A :class:`Trajectory` with positions on the unwrapped line.
    """
    rng = np.random.default_rng(config.seed)
    x = rng.uniform(0.0, 1.0, n_particles)
    steps_per_cycle = int(round(config.period / config.dt))
    on_steps = int(round(config.duty * steps_per_cycle))
    total_steps = config.n_cycles * steps_per_cycle
    times = np.arange(total_steps + 1) * config.dt
    positions = np.empty((total_steps + 1, n_particles))
    states = np.empty(total_steps + 1, dtype=bool)
    positions[0] = x
    states[0] = _is_on(config, 0, on_steps)
    noise_scale = np.sqrt(2.0 * config.kT * config.dt / config.gamma)
    index = 1
    for _ in range(config.n_cycles):
        for step in range(steps_per_cycle):
            on = _is_on(config, step, on_steps)
            force = _force(x % 1.0, config, on)
            x = x + force / config.gamma * config.dt
            x = x + noise_scale * rng.normal(size=n_particles)
            positions[index] = x
            states[index] = on
            index += 1
    return Trajectory(time=times, position=positions, potential_on=states)
