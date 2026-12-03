# maxwell-ec

Maxwell's demon, the Szilard engine, and volatility harvesting, with the full derivations and a reproducible simulation.

The project has three parts:

1. **Maxwell's demon.** A complete explanation of the thought experiment, the entropy accounting, Landauer's principle, Bennett's resolution, the Sagawa-Ueda information bound, and the experimental status.
2. **The Szilard engine.** An analytic treatment of the one-particle engine and a Langevin simulation of the piston. The simulation reproduces the exact soft-wall free energy and recovers $kT\ln 2$ in the hard-wall limit.
3. **Volatility harvesting.** An exact discrete-time inequality, a continuous-time Ito decomposition, a two-asset round trip, a Monte Carlo market with zero log drift, a zero-arithmetic-drift control, and a transaction-cost scan.

The blog-style write-up is in [REPORT.md](REPORT.md). The full technical version, with the stage-by-stage entropy tables and the detailed derivations, is in [docs/REPORT_TECHNICAL.md](docs/REPORT_TECHNICAL.md). The mechanical explanation of the code is in [DESIGN.md](DESIGN.md).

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

## Progress and ETA

Each CLI run draws a progress bar on `stderr` with the percentage, the completed and total units, and an estimated time to completion. The JSON summary still goes to `stdout`, so piping the output into a file or another program is safe.

```text
Szilard piston     [##########################] 100%  100000/100000  ETA 00:00
Convergence        [##########################] 100%  3/3  ETA 00:00
```

The bar redraws in place on a terminal and prints quarterly lines when the output is piped. Disable it with `--no-progress`:

```bash
.venv/bin/python -m maxwell_ec all --output results --no-progress
```

## Local UI

The repo ships a browser laboratory for all three experiments. The page is one scrolling screen with six sections, and every number on it is computed in Python by the same modules the command line uses. There is no build step, no framework, and no CDN.

```bash
.venv/bin/python -m maxwell_ec ui
```

Open <http://127.0.0.1:8765>. The server binds to loopback only by default. Use `--host` and `--port` to change that.

The six sections:

- **Portfolio lab.** A volatility slider from 5% to 150% annualized, a horizon slider from 21 to 10000 trading days, one to eight assets, a correlation slider, the risky allocation, the rebalancing frequency, and a fee. A move-model toggle switches between the volatility-driven lognormal step and explicit up and down moves, with sliders for both. The Classic +100 / −50 preset loads the textbook case in one click. The drift toggle chooses zero log drift or zero arithmetic drift. The chart compares the rebalanced basket, the same basket left alone, and cash, with a hover inspector. Monte Carlo draws up to 200 paths and a 10th to 90th percentile band, with fewer paths on long horizons so the request stays responsive.
- **Maxwell's demon.** A two-chamber gas with a velocity-selective door. The demon opens for fast particles moving right and slow particles moving left, and closes otherwise. The panel shows both temperatures, the gap, the fraction of fast particles on the right, the door decisions, and the Landauer cost of the memory. Turn the demon off and the gas returns to equilibrium.
- **Szilard engine.** A live cycle animation. The measurement error slider changes how often the demon is wrong, the temperature slider rescales every energy, and the speed slider changes the pace. The ledger accumulates gross work and erasure cost, and the expected values show the mutual information, the optimal expansion fraction, and the net work per cycle.
- **Flashing ratchet.** Recorded trajectories for the asymmetric potential and the symmetric control, played back side by side. Sliders for asymmetry, barrier, period, duty cycle, temperature, and speed. The readout shows both currents and their ratio.
- **The mathematics.** The six results the project rests on, with live values from the current sliders: the ideal cycle, the noisy demon, Jarzynski's equality, the rebalancing premium, the zero-arithmetic caveat, and the cost model.
- **Experiment results.** The recorded numbers from `results/summary.json`, the ten figures from the report, and the commands that reproduce them, each with a copy button.

The API is small and read only:

| Endpoint | What it runs |
|---|---|
| `/api/portfolio` | `lab.portfolio_payload` |
| `/api/portfolio/mc` | `lab.portfolio_monte_carlo` |
| `/api/szilard` | `lab.szilard_payload` |
| `/api/ratchet` | `lab.ratchet_payload` |
| `/api/summary` | `results/summary.json` |

`lab.py` is the only bridge. It calls `portfolio`, `analytics`, `szilard`, `information`, and `ratchet` directly. The JavaScript never integrates a Langevin equation and never prices a portfolio. It draws the payload.

## Tests and checks

```bash
.venv/bin/python -m pytest
.venv/bin/python -m black --check .
.venv/bin/python -m flake8 .
```

The suite has 87 tests and covers the analytic identities, the simulation convergence, the ratchet controls, the market invariants, the cost model, the progress bar, the demon gas, the binomial market, the payload builders, and the HTTP API. The code is PEP8 clean under `black` and `flake8` with no per-file ignores.

## Repository layout

```
maxwell_ec/
  constants.py       physical constants and defaults
  information.py     information measures and the noisy protocol
  entropy_audit.py   ideal-cycle entropy accounting
  szilard.py         analytic Szilard and Landauer bookkeeping
  szilard_sim.py     Langevin piston simulation
  ratchet.py         flashing Brownian ratchet
  demon.py           many-particle Maxwell demon gas
  portfolio.py       synthetic markets and rebalancing
  binomial.py        explicit up and down moves
  analytics.py       variance, excess growth, and transaction costs
  experiments.py     experiment orchestration
  progress.py        terminal progress bars and ETAs
  lab.py             JSON payloads for the local UI
  webapp.py          local server and read-only API
  web/               page shell, styles, and one script per section
    js/util.js
    js/portfolio.js
    js/demon.js
    js/szilard.js
    js/ratchet.js
    js/math.js
    js/results.js
    js/app.js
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
  test_demon.py
  test_binomial.py
  test_portfolio.py
  test_analytics.py
  test_progress.py
  test_lab.py
  test_webapp.py
results/
  fig_*.png          generated figures
  summary.json       generated numerical summary
REPORT.md            blog-style write-up
docs/REPORT_TECHNICAL.md  full technical version
DESIGN.md            mechanical explanation of the code
```

## Division of labor

The work was divided into three roughly equal packages. Each member led one package and reviewed the other two. The split follows the natural boundary between the finance, the physics, and the computational work. Shares are approximate and describe effort, not line count.

| Member | Primary responsibility | Main artifacts | Share |
|---|---|---|---:|
| Daksh Yadav | Finance and portfolio side | Volatility harvesting theory in Sections 4.1 to 4.7, the portfolio and cost experiments, the zero-log versus zero-arithmetic argument, final integration and submission | 33% |
| Kevin | Theoretical and physical interpretation | Maxwell's demon in Section 1, Szilard engine theory in Sections 2.1 to 2.4, thermal ratcheting in Section 3, the demon-ratchet-portfolio analogy in Section 4.8 | 34% |
| Craig | Simulation, tests, and reproducibility | The `maxwell_ec` package, the test suite, the figure pipeline, `DESIGN.md`, the reproducibility checks, and validation of `results/summary.json` | 33% |

Shared work: all three read the full report and checked the headline numbers against `results/summary.json`. Daksh checked the finance claims, Kevin checked the physics, and Craig checked that every number in the report can be regenerated by the commands in this README.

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

The main references are listed in [docs/REPORT_TECHNICAL.md](docs/REPORT_TECHNICAL.md). The assigned readings used for context were Volker Ziemann's *Physics and Finance* and Jan W. Dash's *Quantitative Finance and Risk Management*.

## License and use

This is coursework for Daksh Yadav. The code is released for reading and reproduction. The report is the primary deliverable.
