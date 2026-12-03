"""Entropy accounting for the ideal Szilard cycle.

The audit separates the cycle into three reversible stages. Entropies are
in units of ``k_B`` and energies are in units of ``kT``. Every stage has
zero total entropy change, the expansion extracts ``kT ln 2``, and the
erasure costs the same amount.
"""

from __future__ import annotations

from dataclasses import dataclass

from .constants import LN2
from .szilard import work_per_cycle


@dataclass(frozen=True)
class StageAudit:
    """Entropy and work changes for one stage of the ideal cycle.

    A positive ``work`` means the stage does work on the outside world. A
    positive ``heat`` means the stage absorbs heat from the environment.
    """

    name: str
    delta_s_gas: float
    delta_s_memory: float
    delta_s_environment: float
    work: float
    heat: float

    @property
    def total_entropy_change(self) -> float:
        """Return the total entropy change of gas, memory, and environment."""
        return self.delta_s_gas + self.delta_s_memory + self.delta_s_environment


def _stage(
    name: str,
    delta_s_gas: float,
    delta_s_memory: float,
    delta_s_environment: float,
    work: float,
    heat: float,
) -> StageAudit:
    """Return one stage record."""
    return StageAudit(
        name=name,
        delta_s_gas=delta_s_gas,
        delta_s_memory=delta_s_memory,
        delta_s_environment=delta_s_environment,
        work=work,
        heat=heat,
    )


def ideal_cycle_audit(kT: float) -> tuple[StageAudit, StageAudit, StageAudit]:
    """Return the three reversible stages of an ideal Szilard cycle.

    Args:
        kT: Thermal energy.

    Returns:
        A tuple of three :class:`StageAudit` records.
    """
    work = work_per_cycle(kT)
    return (
        _stage("confine and measure", -LN2, LN2, 0.0, 0.0, 0.0),
        _stage("isothermal expansion", LN2, 0.0, -LN2, work, work),
        _stage("erase memory", 0.0, -LN2, LN2, -work, -work),
    )
