"""Information measures and the noisy-measurement Szilard protocol.

The module answers three questions:

1. How much information does a noisy binary measurement carry?
2. What is the maximum work that information can extract?
3. What partial expansion saturates that bound?

All entropies are in nats unless the function name says ``bits``. All
energies are in units of ``kT``.
"""

from __future__ import annotations

import math

from .constants import LN2


def binary_entropy(probability: float) -> float:
    """Return the Shannon entropy of a Bernoulli variable, in nats.

    Args:
        probability: Probability of one outcome. Must lie in ``[0, 1]``.

    Returns:
        ``-p ln p - (1-p) ln(1-p)``, with the convention ``0 ln 0 = 0``.

    Raises:
        ValueError: If ``probability`` is outside ``[0, 1]``.
    """
    if not 0.0 <= probability <= 1.0:
        raise ValueError("probability must lie in [0, 1]")
    if probability in (0.0, 1.0):
        return 0.0
    return -probability * math.log(probability) - (1.0 - probability) * math.log(
        1.0 - probability
    )


def mutual_information_bits(error_rate: float) -> float:
    """Return the information from a binary symmetric measurement, in bits.

    A fair bit is measured through a channel that flips the answer with
    probability ``error_rate``. The mutual information between the true side
    and the measured side is ``1 - H(error_rate)`` bits.

    Args:
        error_rate: Probability that the measurement is wrong.

    Returns:
        The mutual information in bits, between 0 and 1.

    Raises:
        ValueError: If ``error_rate`` is outside ``[0, 1]``.
    """
    if not 0.0 <= error_rate <= 1.0:
        raise ValueError("error_rate must lie in [0, 1]")
    return 1.0 - binary_entropy(error_rate) / LN2


def optimal_work_from_measurement(kT: float, error_rate: float) -> float:
    """Return the Sagawa-Ueda work bound for a noisy binary measurement.

    Args:
        kT: Thermal energy.
        error_rate: Probability that the measurement is wrong.

    Returns:
        The maximum extractable work ``kT * I``, where ``I`` is the mutual
        information in nats.
    """
    return kT * LN2 * mutual_information_bits(error_rate)


def partial_expansion_fraction(error_rate: float) -> float:
    """Return the optimal expansion fraction for a noisy measurement.

    The demon moves the partition by a fraction ``x`` of the full
    expansion. The optimal fraction is ``1 - 2 e`` for an error rate
    ``e`` in ``[0, 0.5]``. At ``e=0`` the demon uses the full expansion,
    and at ``e=0.5`` it does not move the partition at all.

    Args:
        error_rate: Probability that the measurement is wrong.

    Returns:
        The fraction of the full expansion.

    Raises:
        ValueError: If ``error_rate`` is outside ``[0, 0.5]``.
    """
    if not 0.0 <= error_rate <= 0.5:
        raise ValueError("error_rate must lie in [0, 0.5]")
    return 1.0 - 2.0 * error_rate


def correct_branch_work(kT: float, error_rate: float) -> float:
    """Return the work when the measurement is correct.

    Args:
        kT: Thermal energy.
        error_rate: Probability that the measurement is wrong.

    Returns:
        ``kT ln(1 + x)`` with ``x = 1 - 2 e``.
    """
    fraction = partial_expansion_fraction(error_rate)
    return kT * math.log(1.0 + fraction)


def wrong_branch_work(kT: float, error_rate: float) -> float:
    """Return the work when the measurement is wrong.

    The partition moves in the wrong direction and compresses the
    particle. The work is negative. At ``error_rate=0`` the branch has
    probability zero, so the function returns negative infinity.

    Args:
        kT: Thermal energy.
        error_rate: Probability that the measurement is wrong.

    Returns:
        ``kT ln(1 - x)`` with ``x = 1 - 2 e``.
    """
    if error_rate == 0.0:
        return -math.inf
    fraction = partial_expansion_fraction(error_rate)
    return kT * math.log(1.0 - fraction)


def expected_partial_work(kT: float, error_rate: float) -> float:
    """Return the expected gross work of the optimal partial expansion.

    Args:
        kT: Thermal energy.
        error_rate: Probability that the measurement is wrong.

    Returns:
        The expected work, which equals ``kT ln 2 [1 - h(e)]``.
    """
    if error_rate == 0.0:
        return kT * LN2
    return (1.0 - error_rate) * correct_branch_work(
        kT, error_rate
    ) + error_rate * wrong_branch_work(kT, error_rate)
