"""Information engines and volatility harvesting.

The package has four layers:

* ``information``, ``entropy_audit``, ``szilard``, and ``szilard_sim``
  model the Szilard engine, its entropy accounting, and its piston.
* ``ratchet`` models a flashing Brownian ratchet.
* ``portfolio`` and ``analytics`` model constant-weight rebalancing and
  its excess growth.
* ``experiments``, the ``figures_*`` modules, and ``cli`` turn the models
  into reproducible results and plots.
* ``progress`` adds terminal progress bars and ETAs. ``ui_service`` and
  ``webapp`` serve the local slider interface.
"""

__version__ = "0.1.0"
