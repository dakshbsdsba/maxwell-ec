"""Information engines and volatility harvesting.

The package has five layers:

* ``information``, ``entropy_audit``, ``szilard``, and ``szilard_sim``
  model the Szilard engine, its entropy accounting, and its piston.
* ``ratchet`` models a flashing Brownian ratchet. ``demon`` models the
  many-particle sorting gas, and ``binomial`` models explicit up and down
  moves.
* ``portfolio`` and ``analytics`` model constant-weight rebalancing and
  its excess growth.
* ``experiments``, the ``figures_*`` modules, and ``cli`` turn the models
  into reproducible results and plots.
* ``progress`` adds terminal progress bars and ETAs. ``lab`` turns the
  model outputs into JSON payloads. ``webapp`` serves the browser
  laboratory and its read-only API.
"""

__version__ = "0.1.0"
