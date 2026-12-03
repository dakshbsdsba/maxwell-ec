# DESIGN.md

This document explains the code as a machine. It covers the inputs, outputs, state transitions, invariants, edge cases, and design choices for every module. The goal is that a reader can defend any line without hand-waving.

## 1. Layer map

The package has one-directional dependencies:

```
constants
   |
   +--> information      (entropy and noisy protocol)
   |
   +--> szilard          (work, erasure, cycle simulation)
            |
            +--> entropy_audit
   +--> szilard_sim      (Langevin piston)
   +--> ratchet          (flashing ratchet)
   +--> portfolio        (synthetic markets)
            |
            +--> analytics   (variance, excess growth, costs)

information, szilard, entropy_audit, szilard_sim, ratchet,
demon, portfolio, analytics, binomial
   |
   +--> progress      (terminal bars and ETAs)
   |
   +--> experiments --> figure_style
            |               |
            |               +--> figures_szilard
            |               +--> figures_ratchet
            |               +--> figures_portfolio
            |               +--> figures_growth
   |
   +--> webapp --> lab --> portfolio, analytics, szilard, ratchet
   |         |
   |         +--> web/
   |
   +--> cli --> experiments, webapp
```

No lower layer imports a higher layer. `information` has no local dependencies except `constants`. `szilard` imports `information`. `entropy_audit` imports `szilard`. `demon` models the sorting gas. `binomial` models explicit up and down moves and imports the correlation helper from `portfolio`. `progress` has no local dependencies. `experiments` is the only module that knows about all three experiments and it imports `progress`. The figure modules read result objects and write PNG files. `figure_style` holds the shared colors and the save helper. `lab` turns the model outputs into JSON-ready payloads. `webapp` serves those payloads and the static `web/` assets with a standard-library HTTP server. The browser draws the payloads and never runs a model of its own. `cli` parses arguments and calls `experiments` or `webapp`.

## 2. `constants.py`

Pure constants. No state, no functions.

| Name | Value | Meaning |
|---|---:|---|
| `BOLTZMANN_SI` | `1.380649e-23` | Boltzmann constant in J/K |
| `LN2` | `math.log(2.0)` | One fair bit in nats |
| `DEFAULT_KT` | `1.0` | Default thermal energy |
| `DEFAULT_SEED` | `0` | Default Monte Carlo seed |

The simulations use dimensionless units with $k_B=1$. A caller who wants SI units multiplies energies by `BOLTZMANN_SI` and the actual temperature.

## 3. `information.py`, `entropy_audit.py`, and `szilard.py`

### 3.1 Purpose

These three modules split the analytic side into three jobs. `information.py` holds the entropy and mutual-information formulas and the noisy partial-expansion protocol. `entropy_audit.py` holds the three-stage ideal-cycle audit. `szilard.py` holds the work and erasure formulas plus the cycle simulation. The split keeps each file under 300 lines and gives the tests a narrow target. The analytic functions have no simulation state. Every one is pure.

### 3.2 Inputs and outputs

| Function | Inputs | Valid range | Output |
|---|---|---|---|
| `szilard.work_per_cycle(kT)` | thermal energy | `kT >= 0` | `kT * ln 2` |
| `szilard.landauer_cost(kT)` | thermal energy | `kT >= 0` | `kT * ln 2` |
| `information.binary_entropy(p)` | probability | `0 <= p <= 1` | entropy in nats |
| `information.mutual_information_bits(e)` | error rate | `0 <= e <= 1` | bits |
| `information.optimal_work_from_measurement(kT, e)` | energy, error rate | `kT >= 0`, `0 <= e <= 1` | `kT ln 2 [1-h(e)]` |
| `information.partial_expansion_fraction(e)` | error rate | `0 <= e <= 0.5` | `1 - 2e` |
| `information.correct_branch_work(kT, e)` | energy, error rate | `0 <= e <= 0.5` | `kT ln(2-2e)` |
| `information.wrong_branch_work(kT, e)` | energy, error rate | `0 < e <= 0.5` | `kT ln(2e)` |
| `information.expected_partial_work(kT, e)` | energy, error rate | `0 <= e <= 0.5` | `kT ln 2 [1-h(e)]` |
| `entropy_audit.ideal_cycle_audit(kT)` | thermal energy | `kT >= 0` | three `StageAudit` records |
| `szilard.simulate_cycles(n, kT, e, seed)` | count, energy, error, seed | `n > 0` | `CycleBatch` |

Bad values raise `ValueError`. The functions do not clamp silently.

### 3.3 State

None. `simulate_cycles` creates a local `numpy.random.Generator` and returns arrays. No module-level mutable state.

### 3.4 Invariants

1. `work_per_cycle(kT) == landauer_cost(kT)` for every valid `kT`.
2. `ideal_cycle_audit(kT)` has three stages, and each stage has `total_entropy_change == 0`.
3. The sum of `work` over the three stages is zero.
4. `expected_partial_work(kT, e) == optimal_work_from_measurement(kT, e)` for every `e` in `[0, 0.5]`.
5. `simulate_cycles` with `error_rate=0` has `mean_net_work == 0` and `mean_gross_work == kT ln 2`.
6. `simulate_cycles` with `error_rate>0` has `mean_gross_work < kT ln 2` and `mean_net_work < 0`.

The tests in `tests/test_szilard.py` check invariants 1 through 6.

### 3.5 Edge cases

- `kT = 0`: work and erasure cost are zero. The functions return zero, not an error.
- `kT < 0`: rejected. Negative thermal energy is not physical in this model.
- `e = 0`: the wrong branch has probability zero. `wrong_branch_work` returns `-inf`, but `run_cycle` never calls it because the measurement is always correct.
- `e = 0.5`: the expansion fraction is zero. Both branches do zero work. The demon still pays the erasure cost, so the net is `-kT ln 2`.
- `e > 0.5`: rejected by `partial_expansion_fraction`. A binary symmetric channel with `e > 0.5` is equivalent to one with `1-e` after flipping the measurement, so the restriction loses no generality.
- `n_cycles <= 0`: rejected.
- An empty `CycleBatch` cannot be summarized. `summary()` raises `ValueError`.

### 3.6 Design choice and alternative

The analytic bookkeeping is a separate module from the Langevin simulation. The alternative is to compute the work and entropy inside the simulation. That would mix two jobs: the physics of the piston and the accounting of the cycle. The separation lets the tests check the exact identities without running a stochastic simulation, and it lets the simulation focus on the one stage it can actually model, the expansion.

The noisy-measurement model uses a partial expansion rather than a full expansion. The alternative, a full expansion in the measured direction, is not physically admissible when the measurement can be wrong because the wrong branch compresses the particle without bound. The partial expansion is the protocol that saturates the information bound, and it is simple to implement: one fraction, two branch formulas.

## 4. `szilard_sim.py`

### 4.1 Purpose

Simulate the expansion stage of a Szilard engine with a single overdamped particle and a moving soft wall. Measure the work done by the particle on the wall and compare it with the exact free energy difference.

### 4.2 Inputs

`PistonConfig` fields:

| Field | Default | Valid range | Meaning |
|---|---:|---|---|
| `n_cycles` | 600 | `> 0` | Independent cycles |
| `n_steps` | 100000 | `> 0` | Langevin steps per cycle |
| `dt` | 0.002 | `> 0` | Time step |
| `kT` | 1.0 | `>= 0` | Thermal energy |
| `gamma` | 1.0 | `> 0` | Friction coefficient |
| `stiffness` | 100.0 | `> 0` | Soft-wall spring constant |
| `length_initial` | 1.0 | `> 0` | Start length |
| `length_final` | 2.0 | `> length_initial` | End length |
| `equilibration_steps` | 3000 | `>= 0` | Steps before the protocol |
| `seed` | 0 | any integer | Random seed |

Invalid configurations raise `ValueError` in `__post_init__`.

### 4.3 Outputs

`PistonResult` holds the work array and the config. Its properties are:

| Property | Meaning |
|---|---|
| `mean_work` | Mean soft-wall work per cycle |
| `standard_error` | Standard error of the mean |
| `exact_soft_wall` | Exact reversible soft-wall work |
| `hard_wall_estimate` | Mean work plus the soft-wall correction |
| `hard_wall_exact` | `kT ln(L_f/L_i)` |

`summary()` returns the same values as a dictionary.

### 4.4 State transitions

The simulation state is three arrays of length `n_cycles`:

- `x`: particle position, always `>= 0` after the reflecting boundary at 0.
- `length`: wall position, monotonically increasing from `length_initial` to `length_final`.
- `work`: accumulated work, non-decreasing during the expansion.

The loop has four steps per iteration:

1. Compute the new wall position from the linear protocol.
2. Compute `delta_length`.
3. Add `kappa * (x - length) * delta_length` to `work` for particles with `x > length`.
4. Advance `x` with the overdamped Langevin step.

The Langevin step is:

```
force = -kappa * (x - length) for x > length, else 0
x = x + force / gamma * dt
x = x + sqrt(2 * kT * dt / gamma) * normal()
x = abs(x)
```

The `abs` is the reflecting boundary at 0. The soft wall at `length` is handled by the force.

### 4.5 Invariants

1. `x >= 0` after every step.
2. `length` is non-decreasing and ends at `length_final`.
3. `work >= 0` for every cycle. The work is only accumulated when `x > length` and `delta_length > 0`.
4. The mean work converges to `exact_soft_wall` as `n_cycles` grows.
5. `hard_wall_estimate` converges to `hard_wall_exact = kT ln 2` as the protocol slows and the wall stiffens.

### 4.6 Edge cases

- `kT = 0`: the noise is zero. The particle moves deterministically and may not sample the equilibrium distribution. The simulation is allowed but not physically meaningful. The exact formulas still work.
- `stiffness` very large: the offset `c` goes to zero and the soft-wall work approaches the hard-wall work. The time step must be small enough for stability. The default `dt=0.002` is safe for `stiffness=100` because `dt * stiffness / gamma = 0.2 < 1`.
- `n_cycles = 1`: the result has one work value. `standard_error` divides by `sqrt(1)`, which is fine, but `std(ddof=1)` on a single value produces `nan`. The summary would contain `nan`. The CLI uses 600 cycles, so this is only an edge case for direct callers. A stricter implementation would return zero standard error for `n=1`. The current code does not guard it.
- `dt` too large: the Langevin integrator becomes unstable and `x` can diverge. The config validation checks `dt > 0` but not the stability ratio. The default is chosen to be stable.
- `length_final <= length_initial`: rejected.

### 4.7 Design choice and alternative

The wall is a quadratic spring, not a hard wall. The alternative is an event-driven hard-wall simulation with elastic collisions and a thermostat. That model is more direct physically, but it requires collision detection, momentum bookkeeping, and a thermostat that does not bias the work. The soft wall keeps the Langevin equation smooth and gives an exact partition function, so the measured work can be compared with a closed-form value. The hard-wall limit is recovered by adding the exact correction, not by pretending the soft wall is hard.

The work is accumulated at every time step, not at collisions. The alternative is to accumulate only when the particle crosses the wall. The step-wise accumulation is simpler and converges to the same integral in the limit `dt -> 0`. The finite-`dt` bias is smaller than the statistical error at the default settings.

## 5. `ratchet.py`

### 5.1 Purpose

Simulate an ensemble of overdamped particles in a periodic asymmetric potential that is flashed on and off. Measure the net current and compare it with static and symmetric controls.

### 5.2 Inputs

`RatchetConfig` fields:

| Field | Default | Valid range | Meaning |
|---|---:|---|---|
| `n_particles` | 2000 | `> 0` | Ensemble size |
| `period` | 0.1 | `>= 2*dt` | Flashing period |
| `duty` | 0.5 | `0 < duty < 1` | On fraction |
| `n_cycles` | 200 | `> 0` | Number of cycles |
| `dt` | 0.001 | `> 0` | Time step |
| `kT` | 1.0 | `>= 0` | Thermal energy |
| `gamma` | 1.0 | `> 0` | Friction |
| `barrier` | 2.0 | `> 0` | Potential scale |
| `asymmetry` | 0.25 | any float | Second harmonic |
| `seed` | 0 | any integer | Random seed |
| `potential` | `"asymmetric"` | `"asymmetric"` or `"symmetric"` | Potential shape |
| `mode` | `"flashing"` | `"flashing"`, `"on"`, `"off"` | Driving mode |

### 5.3 Outputs

`RatchetResult` holds the unwrapped displacement of every particle and the config. The current is `mean(displacement) / duration`. The standard error is `std(displacement, ddof=1) / sqrt(n) / duration`.

`Trajectory` holds a time array, a position array of shape `(steps, particles)`, and a boolean array for the on phases.

### 5.4 State transitions

The state is:

- `x`: unwrapped position, can be any real number.
- `displacement`: accumulated displacement, same shape as `x`.
- `on`: boolean, determined by the mode and the step within the cycle.

The force is evaluated at `x % 1.0`, so the potential is periodic. The displacement is accumulated on the unwrapped coordinate, so crossing a period boundary does not lose the current.

### 5.5 Invariants

1. The force is periodic: `F(x) == F(x+1)` for both potentials.
2. `mode="on"` has zero current within statistical error.
3. `mode="off"` has zero current within statistical error.
4. `potential="symmetric"` with flashing has zero current within statistical error.
5. `potential="asymmetric"` with flashing has a positive current at the default parameters.
6. `duration = n_cycles * period`.

### 5.6 Edge cases

- `period < 2*dt`: rejected, because the cycle would have fewer than two steps and the on/off protocol would be degenerate.
- `duty = 0` or `duty = 1`: rejected. A zero or full duty cycle is a static potential, which is covered by `mode`.
- `n_particles = 1`: allowed. The standard error is zero by the `count < 2` guard.
- `kT = 0`: no noise. The particle moves deterministically in the potential. The current may be zero or nonzero depending on the initial condition. The default is `kT=1`.
- `asymmetry = 0`: the potential becomes `B sin(2πx)`, which is antisymmetric rather than symmetric. The symmetric control uses the separate `symmetric_force` function, so this is not a hidden control.

### 5.7 Design choice and alternative

The position is unwrapped, not kept in `[0,1)`. The alternative is to track the position modulo 1 and count boundary crossings. The unwrapped coordinate is simpler and avoids a separate counter. The force still uses the modulo, so the potential is periodic.

The ratchet is driven by flashing, not by a temperature gradient. The alternative is Feynman's two-temperature ratchet. The flashing model is easier to simulate because it has one temperature and a time-dependent potential. It shows the same qualitative point: rectification requires asymmetry and a non-equilibrium drive.

## 6. `portfolio.py`

### 6.1 Purpose

Simulate synthetic asset prices, rebalanced and buy-and-hold portfolios, and the exact two-asset round trip.

### 6.2 Inputs

`MarketConfig` fields:

| Field | Default | Valid range | Meaning |
|---|---:|---|---|
| `n_assets` | 2 | `> 0` | Number of assets |
| `n_steps` | 2520 | `> 0` | Return periods |
| `dt` | 1/252 | `> 0` | Period length in years |
| `volatilities` | `(0.4, 0.4)` | length `n_assets`, `>= 0` | Annualized vols |
| `correlation` | 0.0 | `[-1/(n-1), 1]` | Common pairwise correlation |
| `weights` | `(0.5, 0.5)` | length `n_assets`, `>= 0`, sum 1 | Target weights |
| `drift` | `"zero_log"` | `"zero_log"` or `"zero_arithmetic"` | What is zero |
| `seed` | 0 | any integer | Random seed |

### 6.3 Outputs

- `simulate_paths(config)`: array `(n_steps+1, n_assets)`, all prices start at 1.
- `rebalanced_portfolio(prices, weights)`: array `(n_steps+1,)`, value starts at 1.
- `buy_and_hold_portfolio(prices, weights)`: array `(n_steps+1,)`, value starts at 1.
- `terminal_log_growth(path)`: scalar.
- `annualized_log_growth(path, dt)`: scalar.
- `two_asset_round_trip()`: `RoundTrip` with prices, rebalanced values, and weights.
- `simulate_market(config, n_paths)`: `MarketResult` with terminal log growth arrays.

### 6.4 State transitions

`simulate_paths` has no loop over time. It draws all shocks at once, applies the Cholesky factor, cumulates the log increments, and exponentiates. The state is the log price array.

`rebalanced_portfolio` loops over periods. At the start of each period, the weights are the target. The period return is `target @ simple_returns`. The value is multiplied by `1 + return`. The weights are reset at the next period by construction.

`buy_and_hold_portfolio` computes shares once and holds them. The value is `prices @ shares`.

### 6.5 Invariants

1. All prices are positive.
2. All values start at 1.
3. `sum(weights) == 1` within `1e-9`.
4. The buy-and-hold value equals the weighted sum of the asset prices, `prices @ (weights / prices[0])`.
5. The rebalanced value equals the product of `1 + target @ simple_returns` over the path.
6. The two-asset round trip has `asset_total_returns == [0, 0]` and `rebalanced_total_return == 0.5625`.

### 6.6 Edge cases

- `n_assets = 1`: allowed. The correlation matrix is `[[1]]`, the excess growth is zero, and the rebalanced and buy-and-hold portfolios are identical.
- `n_assets > 1` and `correlation < -1/(n-1)`: rejected because the equicorrelation matrix is not positive semidefinite.
- `volatilities` with a zero: allowed. The asset is deterministic. The excess growth is still nonnegative.
- `weights` with a zero: allowed. The asset is not held.
- `weights` that do not sum to 1: rejected.
- `n_paths = 1`: allowed. The summary standard error divides by `sqrt(1)`, and `std(ddof=1)` on one path produces `nan`. The CLI uses 2000 paths.
- `drift="zero_arithmetic"`: the log increments include the `-0.5 * sigma**2 * dt` Ito correction. The expected simple return is zero, and the expected log return is negative.

### 6.7 Design choice and alternative

The market configuration uses a single common correlation rather than a full correlation matrix. The alternative is a full matrix. The common correlation is enough to demonstrate the premium's dependence on correlation, and it keeps the validation simple. A full matrix would need a positive-semidefinite check and a more complex input format.

The portfolio is rebalanced at the start of every period. The alternative is to rebalance on a schedule. The scheduled version lives in `analytics.simulate_with_costs`, which takes `rebalance_every`. The simple version is the base case, and the cost version is the realistic extension.

## 7. `analytics.py`

### 7.1 Purpose

Closed-form variance, excess growth, turnover, and a cost-aware rebalancing simulation.

### 7.2 Inputs and outputs

| Function | Inputs | Output |
|---|---|---|
| `portfolio_variance(w, sigma, rho)` | weights, vols, correlation | `w^T Sigma w` |
| `weighted_average_variance(w, sigma)` | weights, vols | `sum w_i sigma_i^2` |
| `excess_growth(w, sigma, rho)` | weights, vols, correlation | `0.5 (avg var - portfolio var)` |
| `expected_log_growth(w, sigma, rho, drift)` | weights, vols, correlation, drift | growth rate |
| `turnover(before, after)` | two weight vectors | one-way turnover |
| `simulate_with_costs(config, c_t, every, seed)` | market config, cost, interval, seed | `CostResult` |

### 7.3 Invariants

1. `excess_growth >= 0` for all valid inputs.
2. `excess_growth == 0` for one asset, or for equal vols and perfect correlation.
3. `portfolio_variance == weighted_average_variance` when the excess growth is zero.
4. `turnover` lies in `[0, 1]` for long-only weights that sum to 1.
5. `simulate_with_costs` with `cost_rate=0` matches the base rebalanced portfolio.
6. `simulate_with_costs` with `cost_rate>0` has a lower final value than the zero-cost version on the same path.

### 7.4 Edge cases

- `n_assets = 1`: excess growth is zero, turnover is zero, costs are zero.
- `cost_rate = 0`: allowed.
- `rebalance_every = 1`: rebalance every period.
- `rebalance_every >= n_steps`: rebalance at most once, at the first eligible period.
- `weights` with a zero: allowed.
- `dt <= 0`: rejected by `MarketConfig`.

### 7.5 Design choice and alternative

The variance and excess growth are closed-form functions, separate from the Monte Carlo. The alternative is to estimate them only from simulations. The closed forms are exact, fast, and testable, and they give the simulation a target to check against. The cost simulation is a separate function because it changes the state update: the weights drift between rebalances, and the value is reduced by the cost. Mixing it into `rebalanced_portfolio` would add a branch to the hot loop and make the base case harder to read.

## 8. `experiments.py`, `progress.py`, and the figure modules

`experiments.py` is the orchestration layer. Each `run_*` function:

1. Builds a configuration.
2. Calls the simulation modules.
3. Calls the figure functions.
4. Returns a dictionary of plain Python floats and lists.

`run_all` calls the three `run_*` functions and writes `results/summary.json`.

### 8.1 `progress.py`

A progress bar with an ETA, written to `stderr` so the JSON on `stdout` stays clean.

| Item | Meaning |
|---|---|
| `total` | Number of work units. Must be positive. |
| `label` | Left-hand label, padded to 18 characters. |
| `stream` | Output stream, default `sys.stderr`. |
| `width` | Bar width in characters, default 26. |
| `interactive` | Redraw with `\r` on a terminal, print quarterly lines otherwise. |

The ETA is `elapsed * (total - completed) / completed`. At zero completed units it is `--:--`. The bar is clamped to `[0, total]`, and `close()` is idempotent.

Invariants:

1. `render_bar` always returns exactly `width` characters.
2. `0 <= completed <= total` after every update.
3. The percentage is monotone non-decreasing.
4. No write happens after `close()`.
5. A non-terminal stream prints at most one line per quarter of the run.

Edge cases: `total <= 0` raises `ValueError` in the constructor. `completed > total` is clamped rather than rejected. `close()` at 100 percent does not print a duplicate line. A non-finite ETA prints `--:--`.

The alternative is `tqdm`, which is a dependency and whose ETA line is harder to keep consistent with the project's output. The module is about 100 lines and has no third-party imports.

### 8.2 The figure modules

The figure code is split by experiment. `figures_szilard.py` has the two Szilard figures. `figures_ratchet.py` has the current scan and the trajectory. `figures_portfolio.py` has the median paths, the round trip, the drift comparison, and the growth histograms. `figures_growth.py` has the premium curves and the cost scan. `figure_style.py` holds the shared colors, the `prepare` function, and the `save` helper. Every figure function takes result objects, draws with Matplotlib, and writes a PNG. `figure_style.py` sets the `Agg` backend at import time, so it works on a headless machine. No figure function returns a value. The only side effect is the PNG file.

The figures do not recompute the physics. They read the arrays and scalars from the result objects. The one exception is `figures_portfolio._plot_median_paths`, which simulates 200 median paths because the median path is a property of the ensemble, not of a single `MarketResult`. That simulation uses the same `MarketConfig` and the same `simulate_paths` function, so it is consistent with the main experiment.

## 9. `lab.py`, `webapp.py`, `cli.py`, and the web assets

### 9.1 `lab.py`

`lab.py` is the bridge between the browser and the models. It takes plain
scalars, calls the same modules the CLI uses, and returns JSON-ready
dictionaries. It contains no physics and no finance of its own.

| Function | Inputs | Output |
|---|---|---|
| `market_config` | sigma, steps, assets, correlation, weight, regime, seed | A `MarketConfig` with one cash asset |
| `path_metrics` | value path, `dt` | Final value, total return, log growth, volatility, drawdown |
| `portfolio_payload` | the portfolio controls | Series, metrics, theory values, market echo |
| `portfolio_monte_carlo` | the portfolio controls and a path count | Percentile bands, terminal values, median metrics |
| `szilard_payload` | error rate, `kT`, cycles, seed | Per-cycle records and analytic summary |
| `ratchet_payload` | asymmetry, barrier, period, duty, `kT`, particles, cycles, seed | Recorded frames, currents from a longer run, potential samples |
| `demon_payload` | door, threshold, demon, steps, particles, seed | Recorded positions, temperatures, decisions, erasure cost |

The cash asset is the important trick. A partial risky allocation is
represented as a market with `n + 1` assets, where the last asset has zero
volatility and a constant price of one. The existing portfolio code then
handles cash without a special case, and the weights still sum to one.

Invariants:

1. The rebalanced path comes from `analytics.simulate_with_costs`.
2. The buy-and-hold path comes from `portfolio.buy_and_hold_portfolio` on the
   same price array, so the two lines differ only by the trading rule.
3. Every Szilard cycle comes from `szilard.run_cycle`.
4. Every ratchet frame comes from `ratchet.record_trajectory`, and the two
   currents come from `ratchet.simulate_ratchet` over a longer ensemble.
5. Every payload is strict JSON. `allow_nan=False` is used at the HTTP layer,
   so an infinity would fail loudly instead of becoming `null`.
6. The functions do not clamp. Range checks belong to the HTTP layer, so a bad
   request fails with a 400 instead of quietly running a different experiment.

Edge cases: `every = 0` becomes `steps + 1`, which never triggers a rebalance.
`assets = 1` makes correlation irrelevant. `error = 0` means the wrong branch
has probability zero and never occurs. A period shorter than two time steps is
rejected by `RatchetConfig`. On horizons of 1000 days or more, the Monte Carlo
path count is reduced to 80, 40, or 20, because each path runs a Python loop
over the full horizon.

The alternative is to port the models to JavaScript. That would be faster per
slider move, but it would create a second source of truth and the browser
numbers could drift from the report. A local request costs 10 to 100
milliseconds and keeps one implementation.

### 9.2 `webapp.py`

A `ThreadingHTTPServer` with a read-only JSON API and static files.

| Route | Response |
|---|---|
| `/` | `web/index.html` |
| `/static/<path>` | A file under `web/` |
| `/results/<name>` | A PNG or JSON under `results/` |
| `/api/portfolio` | One path from `portfolio_payload` |
| `/api/portfolio/mc` | Percentile bands from `portfolio_monte_carlo` |
| `/api/szilard` | A cycle batch from `szilard_payload` |
| `/api/ratchet` | A recorded trajectory from `ratchet_payload` |
| `/api/demon` | A recorded gas run from `demon_payload` |
| `/api/summary` | `results/summary.json` |

Every query parameter has a default, a type, and an inclusive range. A
non-numeric or out-of-range value returns 400 with the parameter name. An
unknown endpoint returns 404. An unexpected exception prints a traceback and
returns 500.

Invariants:

1. No request writes to disk.
2. A file path must resolve inside `web/` or `results/`, otherwise 404.
3. Responses are JSON or a known static content type.
4. Two browser tabs do not share mutable server state.

Edge cases: `/static/../webapp.py` returns 404. A missing figure returns 404
and the page removes the empty figure. A missing `summary.json` produces a
404 that the results panel reports as a badge.

The alternative is Flask. The standard library server is enough for a
single-user local page and adds no dependency.

### 9.3 `cli.py`

Inputs:

- `command`: one of `szilard`, `ratchet`, `portfolio`, `all`, `ui`.
- `--output`: directory, default `results`.
- `--no-progress`: disable the terminal progress bars.
- `--host` and `--port`: web UI bind address.

Outputs:

- Creates the output directory for the experiment commands.
- Runs the requested experiment.
- Prints the summary as JSON to `stdout`.
- Writes figures and, for `all`, `summary.json`.
- For `ui`, starts the local server and blocks until interrupted.

The CLI does not catch experiment exceptions. A bad configuration or a missing
dependency surfaces as a traceback, which is the right behavior for a research
script.

### 9.4 Web assets

| File | Job |
|---|---|
| `web/index.html` | The five-section page shell |
| `web/style.css` | The visual system and responsive layout |
| `web/js/util.js` | Formatting, clamping, canvas setup, JSON fetch |
| `web/js/portfolio.js` | Portfolio controls, chart, metrics, edge panel |
| `web/js/szilard.js` | Cycle animation and ledger |
| `web/js/ratchet.js` | Trajectory playback and current readout |
| `web/js/demon.js` | Gas playback, temperature readout, door controls |
| `web/js/math.js` | Live values in the formula cards |
| `web/js/results.js` | Summary tables, figures, and commands |
| `web/js/app.js` | Section navigation and startup |

There is no build step, no framework, and no CDN. Each file is a plain
script with one responsibility. The browser is a renderer. The data flow is
one way: controls produce a query string, `lab.py` runs the model, the JSON
response is drawn. JavaScript never integrates a Langevin equation, never
prices a portfolio, and never computes a work bound.

The portfolio section turns the volatility slider into a binomial step with
`u = exp(sigma sqrt(dt)) - 1` and `d = 1 - exp(-sigma sqrt(dt))`. The regime
toggle sets the up probability to `0.5` for zero log drift or `d / (u + d)`
for zero arithmetic drift. Both choices are made in `lab.py`, not in the page.

The Szilard section animates the geometry of each cycle from the measured
side, the actual side, and the optimal expansion fraction. The work and
erasure values are the ones returned by `run_cycle`.

The ratchet section plays back recorded positions. The potential curve is
sampled in Python and sent with the frames.

Invariants:

1. Every displayed number comes from the payload. JavaScript only formats it
   or turns it into a bar width.
2. A chart series has one point per period.
3. `p10 <= p50 <= p90` at every step.
4. The canvases redraw on resize.
5. A failed request leaves the previous data on screen and reports the error
   in the status bar.

Edge cases: `weight = 0` is all cash. `weight = 1` is all risky. `every = 0`
is buy and hold. A missing figure is removed from the grid. A slow ratchet
request shows `computing` in the badge.

### 9.5 `binomial.py` and `demon.py`

`binomial.py` is the explicit alternative to the lognormal market. Each
asset moves by `up` or `down` with probability `probability`, and a
Gaussian copula imposes the common correlation. The marginal moves stay
exactly binomial.

Inputs: `n_assets`, `n_steps`, `up`, `down`, `probability`, `correlation`,
`weights`, `seed`. Output: prices of shape `(n_steps + 1, n_assets)` and,
from `rebalanced_from_prices`, a value path, total cost, and rebalance
count.

Invariants:

1. Every price starts at one.
2. A price is multiplied by `1 + up` or `1 - down`, never anything else.
3. Weights sum to one.
4. Costs are charged only on a positive trade notional.
5. The same seed reproduces the same prices.

Edge cases: `probability = 1` is all up, `probability = 0` is all down.
`down = 0` is allowed. A zero-weight asset never trades.

`demon.py` is the many-particle gas. Particles move elastically in a
square box. The wall has a door, and the demon opens it for fast particles
moving right and slow particles moving left. The simulation records
positions, speed classes, and the mean kinetic energy on each side.

Inputs: `n_particles`, `n_steps`, `dt`, `door`, `threshold`, `demon`,
`seed`, `frame_every`. Output: recorded positions, speed classes,
left and right temperatures, door decisions, and the Landauer cost.

Invariants:

1. Particles stay inside the box.
2. Reflection at the wall does not move a particle to the other side.
3. The total kinetic energy is unchanged. The demon sorts, it does not
   add energy.
4. Door decisions are counted only when the demon is on.
5. The erasure cost is `actions * kT ln 2`.

Edge cases: `demon = False` returns the gas to equilibrium. A door of
zero is not allowed. A threshold at the median splits the gas in half.

## 10. Tests as specification

| Test file | What it specifies |
|---|---|
| `tests/test_szilard.py` | Ideal work, Landauer cost, binary entropy, mutual information, partial expansion, entropy audit, net work |
| `tests/test_szilard_sim.py` | Soft-wall free energy, hard-wall limit, configuration validation, simulation convergence |
| `tests/test_ratchet.py` | Periodic forces, zero current for static and symmetric controls, positive current for asymmetric flashing, trajectory shape |
| `tests/test_portfolio.py` | Round-trip example, manual rebalancing, buy-and-hold identity, configuration validation, zero-log and zero-arithmetic behavior |
| `tests/test_analytics.py` | Variance identities, excess growth nonnegativity, zero-premium cases, turnover, cost drag |
| `tests/test_progress.py` | Duration formatting, bar length, clamping, progress updates, close behavior |
| `tests/test_lab.py` | Cash weights, correlation clamping, an all-cash path, path metrics, series length, zero-arithmetic sign, percentile order, Szilard information bound, ratchet wrapping, strict JSON |
| `tests/test_binomial.py` | Deterministic up and down paths, the closed-form half-weight portfolio, cost drag, marginal moves under correlation, payload labels |
| `tests/test_demon.py` | A positive temperature gap, equilibrium with the demon off, seed reproducibility, frame shape |
| `tests/test_webapp.py` | Every page section, static assets, the four API endpoints, the summary file, a 400 on a bad parameter, and a 404 |

Every test is named after the behavior it checks. A failure points to a broken invariant, not to an implementation detail.

## 11. Performance

The full experiment runs in about two minutes on the machine used for this report. The main costs are:

- The piston simulation: 600 cycles times 100,000 steps, vectorized over cycles.
- The ratchet scan: six periods times 100 cycles times up to 1,000 steps, vectorized over 2,000 particles.
- The portfolio cost scan: 25 cells times 50 seeds times 2,520 steps.

The tests run in about 35 seconds. The slowest test is the piston convergence check. A UI portfolio request takes about 20 milliseconds at the default horizon and 120 milliseconds at 10000 days. A Szilard batch takes about 12 milliseconds, a ratchet trajectory plus its current run about 230 milliseconds, and a demon run about 500 milliseconds. The Monte Carlo request takes about one second at 504 days and about two seconds at 10000 days with 20 paths.

## 12. Alternatives considered and rejected

1. **One monolithic script.** Rejected because the assignment has three distinct physics problems and the methodology requires one job per file. The layered package lets the tests target each model separately.

2. **A hard-wall event-driven piston.** Rejected because the collision and thermostat bookkeeping would dominate the code, and the soft-wall model has an exact free energy that makes the comparison rigorous.

3. **A full correlation matrix for the market.** Rejected because the common-correlation model is enough to show the premium's dependence on correlation, and it keeps the input validation simple.

4. **A single "volatility harvesting" simulation without the zero-arithmetic control.** Rejected because the control is the most important part of the argument. Without it, the report would overclaim. The zero-arithmetic case shows that the premium is relative, not absolute.

5. **Estimating the excess growth only from Monte Carlo.** Rejected because the closed-form formula is exact and gives the simulation a target. The Monte Carlo is the check, not the definition.

6. **Using the full expansion for the noisy Szilard engine.** Rejected because the wrong branch diverges. The partial expansion is the protocol that saturates the information bound and keeps the work finite.
