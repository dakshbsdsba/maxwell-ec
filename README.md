# maxwell-ec

Maxwell's demon, the Szilard engine, and volatility harvesting, with the full derivations and a reproducible simulation.

The project has three parts:

1. **Maxwell's demon.** A complete explanation of the thought experiment, the entropy accounting, Landauer's principle, Bennett's resolution, the Sagawa-Ueda information bound, and the experimental status.
2. **The Szilard engine.** An analytic treatment of the one-particle engine and a Langevin simulation of the piston. The simulation reproduces the exact soft-wall free energy and recovers $kT\ln 2$ in the hard-wall limit.
3. **Volatility harvesting.** An exact discrete-time inequality, a continuous-time Ito decomposition, a two-asset round trip, a Monte Carlo market with zero log drift, a zero-arithmetic-drift control, and a transaction-cost scan.

The full write-up is in [REPORT.md](REPORT.md). The mechanical explanation of the code is in [DESIGN.md](DESIGN.md).

## Headline results

| Result | Value |
|---|---:|
| Ideal Szilard work per cycle | $kT\ln 2 = 0.69315\,kT$ |
| Measured soft-wall work, 600 cycles | $0.63724 \pm 0.00227\,kT$ |
| Exact soft-wall work for $\kappa=100$ | $0.63585\,kT$ |
| Corrected hard-wall estimate | $0.69454 \pm 0.00227\,kT$ |
| Flashing ratchet peak current | $0.2857 \pm 0.0090$ periods per unit time |
| Symmetric flashing control | $0.01284 \pm 0.00926$ |
| Static on control | $0.00254 \pm 0.00417$ |
| Exact two-asset round trip | assets end flat, portfolio $+56.25\%$ |
| Rebalanced portfolio, zero log drift, 10 years | $0.3781 \pm 0.0200$ log growth |
| Same market with zero arithmetic drift | $-0.4219 \pm 0.0200$ log growth |

The last two rows are the point. The rebalanced portfolio grows when the assets have zero **log** drift. It loses when the assets have zero **arithmetic** drift. The difference is the difference between volatility harvesting and a free lunch.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m maxwell_ec all --output results
```

The full run takes about two minutes. It writes the figures and `results/summary.json`.

Run one experiment at a time:

```bash
.venv/bin/python -m maxwell_ec szilard --output results
.venv/bin/python -m maxwell_ec ratchet --output results
.venv/bin/python -m maxwell_ec portfolio --output results
```

## Tests and checks

```bash
.venv/bin/python -m pytest
.venv/bin/python -m black --check .
.venv/bin/python -m flake8 .
```

The test suite covers the analytic identities, the simulation convergence, the ratchet controls, the market invariants, and the cost model. The code is PEP8 clean under `black` and `flake8` with no per-file ignores.

## Repository layout

```
maxwell_ec/
  constants.py       physical constants and defaults
  information.py     information measures and the noisy protocol
  entropy_audit.py   ideal-cycle entropy accounting
  szilard.py         analytic Szilard and Landauer bookkeeping
  szilard_sim.py     Langevin piston simulation
  ratchet.py         flashing Brownian ratchet
  portfolio.py       synthetic markets and rebalancing
  analytics.py       variance, excess growth, and transaction costs
  experiments.py     experiment orchestration
  figure_style.py    shared Matplotlib style
  figures_szilard.py
  figures_ratchet.py
  figures_portfolio.py
  figures_growth.py
  cli.py             command line interface
tests/
  test_szilard.py
  test_szilard_sim.py
  test_ratchet.py
  test_portfolio.py
  test_analytics.py
results/
  fig_*.png          generated figures
  summary.json       generated numerical summary
REPORT.md            full write-up
DESIGN.md            mechanical explanation of the code
```

## The three parts in one paragraph each

**Maxwell's demon.** A being sorts fast and slow molecules through a door in a partition and appears to create a temperature difference from nothing. The resolution is that the demon must measure, store, and erase information. Measurement can be reversible, but erasure costs at least $kT\ln 2$ per bit. A cyclic demon extracts $kT\ln 2$ per cycle and pays $kT\ln 2$ to forget the bit. The net work is zero. The second law survives.

**The Szilard engine.** One particle in a box, a partition at the midpoint, a measurement of which side, and an isothermal expansion from half the volume to the full volume. The work is $\int_{V/2}^{V} (kT/V)\,dV = kT\ln 2$. The simulation uses a soft wall with an exact partition function and a Langevin particle. The measured work matches the exact soft-wall free energy, and the hard-wall correction recovers $kT\ln 2$.

**Volatility harvesting.** A rebalanced portfolio's log return is at least the weighted average of its assets' log returns, by Jensen's inequality. The gap is the rebalancing premium. In continuous time it is the excess growth rate $\gamma_p = \frac{1}{2}(\sum_i w_i\sigma_i^2 - \sigma_p^2)$, which is nonnegative and depends on the dispersion of volatilities and the imperfection of correlations. The premium is relative, not absolute. With zero arithmetic mean assets, the portfolio still loses money. The simulation shows both sides.

## Reproducing the headline number

The rebalanced portfolio's mean terminal log growth is 0.3781 with a standard error of 0.0200. The theoretical value is $0.04 \times 10 = 0.40$. The command is:

```bash
.venv/bin/python -m maxwell_ec portfolio --output results
```

The result is in `results/summary.json` under `portfolio.market.mean_rebalanced_log_growth`.

The Szilard headline is:

```bash
.venv/bin/python -m maxwell_ec szilard --output results
```

The result is in `results/summary.json` under `szilard.main`.

## References

The main references are listed in [REPORT.md](REPORT.md). The assigned readings used for context were Volker Ziemann's *Physics and Finance* and Jan W. Dash's *Quantitative Finance and Risk Management*.

## License and use

This is coursework for Daksh Yadav. The code is released for reading and reproduction. The report is the primary deliverable.
