"""Maxwell's demon: a two-chamber gas with a velocity-selective door.

Particles move in a square box split by a wall. The wall has a door. The
demon opens the door for fast particles moving right and for slow particles
moving left, and closes it otherwise. The result is a temperature difference
between the two chambers that grows from nothing but the measurement.

The simulation is elastic and has no particle-particle collisions. That is
the standard ideal-gas version of the thought experiment, and it keeps the
claim clean: the demon sorts, it does not add energy.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .constants import LN2


@dataclass(frozen=True)
class DemonConfig:
    """Parameters for the velocity-sorting demon.

    Attributes:
        n_particles: Number of particles in the box.
        n_steps: Number of integration steps.
        dt: Time step.
        door: Door height as a fraction of the box height.
        threshold: Speed threshold as a multiple of the median speed.
        demon: Whether the demon is sorting.
        seed: Seed for the initial state.
        frame_every: Steps between recorded frames.
    """

    n_particles: int = 140
    n_steps: int = 8000
    dt: float = 0.002
    door: float = 0.30
    threshold: float = 1.0
    demon: bool = True
    seed: int = 1
    frame_every: int = 40

    def __post_init__(self) -> None:
        """Validate the configuration."""
        if self.n_particles <= 0 or self.n_steps <= 0:
            raise ValueError("n_particles and n_steps must be positive")
        if self.dt <= 0.0:
            raise ValueError("dt must be positive")
        if not 0.0 < self.door < 1.0:
            raise ValueError("door must lie in (0, 1)")
        if self.threshold <= 0.0:
            raise ValueError("threshold must be positive")
        if self.frame_every <= 0:
            raise ValueError("frame_every must be positive")


@dataclass(frozen=True)
class DemonResult:
    """Recorded trajectory and thermal summary of one demon run."""

    positions: np.ndarray
    fast: np.ndarray
    left_temperature: np.ndarray
    right_temperature: np.ndarray
    actions: int
    config: DemonConfig

    @property
    def gap(self) -> float:
        """Return the final temperature difference."""
        return float(self.right_temperature[-1] - self.left_temperature[-1])

    @property
    def fast_fraction_right(self) -> float:
        """Return the fraction of fast particles on the right at the end."""
        right = self.positions[-1, :, 0] >= 0.5
        return float(self.fast[right].mean()) if right.any() else 0.0

    @property
    def erasure_cost(self) -> float:
        """Return the Landauer cost of the recorded decisions, in kT."""
        return float(self.actions * LN2)


def _temperature(energy: np.ndarray, side: np.ndarray) -> float:
    """Return the mean kinetic energy on one side."""
    values = energy[side]
    if values.size == 0:
        return 0.0
    return float(values.mean())


def simulate_demon(config: DemonConfig) -> DemonResult:
    """Run the gas and record the sorting.

    Args:
        config: Simulation parameters.

    Returns:
        A :class:`DemonResult` with positions, speed classes, temperatures,
        and the number of door decisions.
    """
    rng = np.random.default_rng(config.seed)
    x = rng.uniform(0.02, 0.98, config.n_particles)
    y = rng.uniform(0.02, 0.98, config.n_particles)
    vx = rng.normal(0.0, 0.7, config.n_particles)
    vy = rng.normal(0.0, 0.7, config.n_particles)
    speed = np.hypot(vx, vy)
    fast = speed >= np.median(speed) * config.threshold
    positions = []
    left_t = []
    right_t = []
    actions = 0
    for step in range(config.n_steps):
        previous = x.copy()
        x = x + vx * config.dt
        y = y + vy * config.dt
        left_wall = x < 0.0
        x[left_wall] = -x[left_wall]
        vx[left_wall] = -vx[left_wall]
        right_wall = x > 1.0
        x[right_wall] = 2.0 - x[right_wall]
        vx[right_wall] = -vx[right_wall]
        bottom = y < 0.0
        y[bottom] = -y[bottom]
        vy[bottom] = -vy[bottom]
        top = y > 1.0
        y[top] = 2.0 - y[top]
        vy[top] = -vy[top]
        crossed = ((previous < 0.5) & (x >= 0.5)) | ((previous > 0.5) & (x <= 0.5))
        in_door = np.abs(y - 0.5) <= config.door / 2.0
        wanted = ((vx > 0.0) & fast) | ((vx < 0.0) & ~fast)
        if config.demon:
            allowed = in_door & wanted
            actions += int(np.count_nonzero(crossed & in_door))
        else:
            allowed = np.ones(config.n_particles, dtype=bool)
        reflect = crossed & ~allowed
        side = np.where(previous < 0.5, -1.0, 1.0)
        x = np.where(reflect, 0.5 + side * 0.001, x)
        vx = np.where(reflect, -vx, vx)
        if step % config.frame_every == 0:
            positions.append(np.column_stack([x, y]))
            energy = vx**2 + vy**2
            left_t.append(_temperature(energy, x < 0.5))
            right_t.append(_temperature(energy, x >= 0.5))
    return DemonResult(
        positions=np.asarray(positions),
        fast=fast,
        left_temperature=np.asarray(left_t),
        right_temperature=np.asarray(right_t),
        actions=actions,
        config=config,
    )
