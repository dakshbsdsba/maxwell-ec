"""Physical constants and shared numerical defaults.

The simulations use dimensionless units. Setting ``k_B = 1`` and measuring
temperature in energy units makes ``kT`` the only thermal scale that appears
in the equations. A real experiment can restore SI units by multiplying every
energy by ``k_B`` and every entropy by ``k_B``.
"""

import math

BOLTZMANN_SI = 1.380649e-23
"""Boltzmann constant in joules per kelvin."""

LN2 = math.log(2.0)
"""Natural logarithm of two, the information in one fair bit."""

DEFAULT_KT = 1.0
"""Default thermal energy in simulation units."""

DEFAULT_SEED = 0
"""Default seed for reproducible Monte Carlo runs."""
