# The Demon in the Portfolio

*A thought experiment about information, noise, and why rebalancing works.*

## The demon

Maxwell's being sits at a door between two chambers of gas. It lets fast molecules move right and slow molecules move left. After a while the right chamber is hotter than the left, and the temperature difference can run an engine. The second law looks broken.

It is not. The demon measures, remembers, and eventually forgets. Measurement can be reversible, but erasure costs at least $kT\ln 2$ per bit. That is Landauer's principle. The bill cancels the work, and the second law survives.

## One particle, one bit

Szilard reduced the demon to one particle in a box. The demon measures which half holds it, inserts a partition, and lets the particle expand isothermally from $V/2$ to $V$. The work is $kT\ln 2$. Erasing the bit costs the same. Net zero.

The simulation runs 600 piston cycles. The mean work is $0.63724 \pm 0.00227\,kT$. The exact soft-wall value is $0.63585\,kT$. A hard-wall correction gives $0.69454\,kT$ against the exact $0.69315\,kT$. The small excess is finite-time dissipation.

![Work per Szilard cycle over 600 cycles](results/fig_szilard_work_hist.png)

## Noise is expensive

A demon that is wrong with probability $e$ carries $I = 1 - h(e)$ bits. The optimal stroke is $x = 1 - 2e$, because a wrong guess costs less if the piston stops early. At $e = 0.1$ the stroke is 0.8. The correct branch earns $0.5878\,kT$, the wrong branch costs $-1.6094\,kT$, and the expected gross is $0.3681\,kT$. After erasure the net is $-0.3251\,kT$. A noisy demon loses money, and the loss is set by the missing information.

## The ratchet

The flashing ratchet is the same idea in space. A particle sits in an asymmetric periodic potential that switches on and off. The asymmetry rectifies thermal kicks into a current. A static potential gives 0.0025 and 0.0021. A symmetric flashing potential gives 0.0128. The asymmetric ratchet at period 0.1 gives 0.2857, a ratio of 22.3. Remove the asymmetry or the flashing and the current disappears.

![Ratchet current against flashing period](results/fig_ratchet_current.png)

## Shannon's demon

Replace the particle with two assets, the partition with a target weight, and the measurement with a rebalance. The two-period round trip makes it concrete. Asset A goes 100 to 200 to 100. Asset B goes 100 to 50 to 100. Both end flat. A 50/50 portfolio rebalanced after the first period goes 100 to 125 to 156.25. The assets did nothing, and the portfolio earned 56 percent.

For constant weights, the log growth is

$$
g_p = \sum_i w_i g_i + \gamma, \qquad
\gamma = \frac{1}{2}\left(\sum_i w_i\sigma_i^2 - \sigma_p^2\right).
$$

The first term is what the assets do. The second is what rebalancing does. For two equal assets it is $w(1-w)(1-\rho)\sigma^2$.

Over ten years and 2,000 paths, the assets average $-0.0219$ in log growth. Buy and hold averages $0.2983$. The rebalanced portfolio averages $0.3781 \pm 0.0200$. Theory says 0.40 over ten years, so the simulation is about one standard error low. Some of the buy-and-hold gain is convexity. The exact round trip isolates the rebalancing effect more cleanly.

![Zero log drift: the assets stay near one, the rebalanced portfolio compounds](results/fig_volatility_paths.png)

![The exact two-period round trip](results/fig_round_trip.png)

## The honest caveat

The clean demonstration is zero log drift. Each asset is a martingale in log price, every asset ends flat on average, and the rebalanced portfolio still compounds. If the assets have zero arithmetic drift, each asset's expected log return is negative. The same simulation gives $-0.8219$ for the assets, $-0.5017$ for buy and hold, and $-0.4219$ for rebalanced. Rebalancing reduces the loss. It does not create a gain. Anyone who claims otherwise has chosen the wrong definition of average return.

![Zero log drift against zero arithmetic drift](results/fig_drift_comparison.png)

## Costs

The demon's erasure has a financial cousin: the trade. At 50 basis points, daily rebalancing earns 0.0361 against 0.0450 with no cost. Monthly earns 0.0435 against 0.0454. Annual earns 0.0408 against 0.0412. The gross premium is set by volatility and correlation. The net premium is what is left after the spread, and it has an interior optimum that moves slower as costs rise.

![Net growth against rebalancing frequency](results/fig_transaction_costs.png)

## One idea

The demon, the ratchet, and the portfolio all measure a fluctuation, act on it, and pay for the information. The demon extracts $kT\ln 2$ per bit and pays $kT\ln 2$ to forget. The ratchet turns a flashing potential into a current and pays for the flashing. The portfolio turns dispersion into log growth and pays the spread. None is a perpetual motion machine. All are bookkeeping devices.

The honest claim is not free money from diversification. It is a relative premium from dispersion, bounded by variance, reduced by costs, and dependent on what you mean by average return.

## Reproducing it

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m maxwell_ec all --output results
.venv/bin/python -m maxwell_ec ui
```

`all` runs the three experiments, writes the figures, and stores the numbers in `results/summary.json`. `ui` starts the browser lab with four sections. The portfolio lab has sliders for volatility, correlation, costs, horizon, and allocation. The demon, Szilard, and ratchet sections run recorded or live cycles from the same Python modules. The full derivations are in `docs/REPORT_TECHNICAL.md`.

Repository: <https://github.com/dakshbsdsba/maxwell-ec>. 86 tests. Black and flake8 clean. `DESIGN.md` covers inputs, outputs, invariants, edge cases, and design choices.

The demon is not a loophole. The ratchet is not a perpetual motion machine. The portfolio is not a money pump. They all convert fluctuations into something useful, and they all send a bill.
