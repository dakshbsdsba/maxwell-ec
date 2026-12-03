# The Demon in the Portfolio

## A thought experiment that refuses to die

In 1867, James Clerk Maxwell wrote a letter to his friend Peter Guthrie Tait about a small being with a very unusual job. The being sits next to a tiny door in a partition between two chambers of gas. When a fast molecule comes from the left, the being opens the door and lets it through to the right. When a slow molecule comes from the right, the being lets it through to the left.

After a while, the right chamber is hotter than the left. The being has created a temperature difference out of a uniform gas. That temperature difference can run a heat engine. The engine produces work, and the being appears to have paid nothing for it.

This is Maxwell's demon. It is one of the most productive bad ideas in physics. It looks like a loophole in the second law of thermodynamics, and the attempt to close the loophole gave us a big part of modern information theory.

The resolution is not that the second law is wrong. The resolution is that the demon is doing something the original setup did not account for. It is measuring, remembering, and eventually forgetting. Those are physical operations, and they have a thermodynamic price.

## What the demon is actually doing

Start with one particle in a box. The particle is equally likely to be in the left half or the right half, so the answer to "which side?" is one bit of information.

The demon measures the side and writes the answer into a one-bit memory. Before the measurement, the memory is in a known state. After the measurement, it holds a random bit. The memory's entropy has gone up by one bit.

That sounds like a free increase in entropy, which would be bad news for the second law. It is not, because the memory is now correlated with the particle. The joint entropy of the particle and the memory has not changed. The entropy moved into the correlation.

Now the demon inserts a partition and lets the particle push a piston through the empty half. The particle expands isothermally from half the volume to the full volume. The work is

$$
W = \int_{V/2}^{V} \frac{kT}{V}\,dV = kT\ln 2.
$$

That is the famous result. One bit, $kT\ln 2$ of work.

The gas has returned to its original volume, but the memory still holds the bit. To run another cycle, the demon has to erase the memory. Erasing a bit means mapping two possible states onto one. The memory's entropy falls by one bit, and the second law says the environment's entropy must rise by at least the same amount. The minimum cost is $kT\ln 2$ of dissipated heat.

The work extracted and the work spent on erasure are the same. The net work of a full cycle is zero. The demon is not a perpetual motion machine. It is a machine that converts information into work and pays the same amount to forget the information.

This is Landauer's principle. Forgetting is not free. It costs at least $kT\ln 2$ per bit. The demon can run for a while on a full memory, but a finite memory eventually fills up, and the bill comes due.

## The smallest engine in the world

Leo Szilard turned the thought experiment into a model in 1929. His engine has one particle, one partition, one measurement, and one piston. The work is $kT\ln 2$. The information is one bit. The engine saturates the modern bound for a feedback-controlled system, which says that the extractable work cannot exceed $kT$ times the mutual information between the measurement and the system.

The ideal engine is easy to write down. The interesting part is building one that actually runs.

The simulation in this project uses a particle in a one-dimensional box. The particle is overdamped, so its motion is a balance between a force and random kicks from a thermal bath. The piston is a soft wall, not a hard surface. The wall is a spring with stiffness $\kappa$, and the particle can push into it a little.

The soft wall is a deliberate choice. A hard wall gives the clean answer $kT\ln 2$, but it makes the Langevin equation non-smooth and the bookkeeping awkward. A spring wall has an exact partition function,

$$
Z(L) = L + \sqrt{\frac{\pi kT}{2\kappa}} = L + c,
$$

so the exact reversible work is

$$
W_{\text{soft}} = kT\ln\frac{L_f+c}{L_i+c}.
$$

As the spring gets stiffer, $c$ goes to zero and the answer becomes $kT\ln 2$. The simulation can therefore check itself against a closed-form value, and the hard-wall limit is a known correction rather than a hopeful extrapolation.

The measured mean over 600 cycles is $0.63724 \pm 0.00227\,kT$. The exact soft-wall value is $0.63585\,kT$. The two agree to about half a standard error. The hard-wall correction is $0.0573\,kT$, and the corrected estimate is $0.69454 \pm 0.00227\,kT$ against the exact $0.69315\,kT$. The small excess is finite-time dissipation and statistical noise.

![Work distribution of the simulated Szilard engine](results/fig_szilard_work_hist.png)

The finite-time behavior is a nice check. A reversible protocol takes infinite time, so a faster piston should extract less work. The simulations at protocol times of 50, 100, and 200 give corrected estimates of 0.6769, 0.6872, and 0.6913. The trend approaches $kT\ln 2$ from below, which is what a dissipative finite-time process should do.

The full cycle includes the erasure. With 20,000 perfect cycles the gross work is $0.69315\,kT$ and the net work is exactly zero. With a 10 percent measurement error, the optimal protocol uses a partial expansion of $x=1-2e$ rather than trusting the measurement completely. At $e=0.1$ the expansion is 0.8 of the full stroke, the correct branch extracts $0.5878\,kT$, and the wrong branch costs $-1.6094\,kT$. The expected gross work is $0.3681\,kT$, which is exactly the information bound. The net after erasure is $-0.3251\,kT$. The demon loses money when its information is noisy, and the size of the loss is set by the mutual information.

That is the whole Szilard story. One bit in, $kT\ln 2$ out, $kT\ln 2$ to forget. The engine is real, but it is not free.

## A ratchet for fluctuations

The second half of the project is about rectification. A ratchet is a device that turns a wiggle into a direction. Feynman's ratchet and pawl is the classic example. A paddle wheel in a gas is connected to a ratchet. The pawl allows the axle to turn one way and blocks it the other way. At equilibrium the ratchet does not turn, because the pawl's own thermal jitter lets it slip backward as often as the wheel pushes forward. If the paddle wheel is hotter than the ratchet, the wheel can lift the pawl and turn. The temperature difference is the fuel.

The simulation uses a simpler version, the flashing ratchet. A particle moves in a periodic asymmetric potential. The potential is switched on for half of every cycle and off for the other half. When it is on, the particle settles into a well. When it is off, the particle diffuses. When it comes back on, the particle is captured by the nearest well. The asymmetry makes the capture regions unequal, so the particle drifts.

The controls are the point. A static potential has zero current because of detailed balance. A symmetric potential has zero current even when it is flashed, because there is no preferred direction. The asymmetric flashing potential has a current of $0.2857 \pm 0.0090$ periods per unit time at the best period. The symmetric control is $0.0128$, the static-on control is $0.0025$, and the static-off control is $0.0021$. The controls are consistent with zero.

![Current of the flashing ratchet](results/fig_ratchet_current.png)

The ratchet is a diode for noise. It does not create energy. It rectifies a non-equilibrium drive. The flashing protocol does work on the particle, and the directed motion is the return on that work.

## Shannon's demon

Now change the vocabulary. Replace the particle with a pair of asset prices. Replace the potential with a target portfolio weight. Replace the flashing with a rebalancing trade. The result is a portfolio that harvests volatility.

The cleanest example has two assets and two periods.

Asset A goes from 100 to 200 to 100. Asset B goes from 100 to 50 to 100. Both assets end exactly where they started, so each has a total return of zero and an average log return of zero.

A 50/50 portfolio is rebalanced after the first period. In the first period it holds 50 in A and 50 in B. A rises to 200, so the A holding is worth 100. B falls to 50, so the B holding is worth 25. The portfolio is worth 125, a return of 25 percent. The portfolio is rebalanced back to 50/50, so it holds 62.50 in each asset. In the second period A falls back to 100 and B rises back to 100. The A holding is worth 31.25 and the B holding is worth 125. The portfolio is worth 156.25, another 25 percent.

The assets are flat. The portfolio is up 56.25 percent.

![The exact two-period round trip](results/fig_round_trip.png)

The arithmetic is almost too simple. The reason it works is that the portfolio is a weighted average of the two assets, and the logarithm is concave. For any two positive gross returns $A$ and $B$ and any weight $w$,

$$
\log\left[wA + (1-w)B\right] \ge w\log A + (1-w)\log B.
$$

The log of the average is at least the average of the logs. The gap is the rebalancing premium. It is zero only when the two assets have identical returns. It is positive whenever they disagree.

The portfolio is a ratchet for relative prices. It sells the asset that has risen and buys the asset that has fallen. The trade is the flashing. The target weight is the well. The premium is the current.

## The continuous version

The same idea survives in continuous time. Let each asset follow a geometric Brownian motion,

$$
\frac{dS_i}{S_i} = \mu_i\,dt + \sigma_i\,dW_i.
$$

A constant-weight portfolio with weights $w_i$ has log growth

$$
g_p = \sum_i w_i g_i + \frac{1}{2}\left(\sum_i w_i\sigma_i^2 - \sigma_p^2\right),
$$

where $g_i = \mu_i - \frac{1}{2}\sigma_i^2$ is the asset's log growth and $\sigma_p^2$ is the portfolio variance. The first term is what the assets do. The second term is what the rebalancing does.

The second term is the excess growth rate. It is non-negative. For two assets with equal volatility $\sigma$ and correlation $\rho$,

$$
\gamma_p = w(1-w)(1-\rho)\sigma^2.
$$

With $\sigma=0.4$, $\rho=0$, and equal weights, the excess growth is 0.04 per year. The portfolio earns 4 percent a year in log terms even though each asset has zero expected log return.

That is the whole point, and it is also where the trouble starts.

## The simulation

The Monte Carlo uses two assets with zero log drift, 40 percent volatility, zero correlation, and a ten-year horizon. Each asset's log price is a martingale, so its expected terminal log growth is zero. The simulation runs 2000 paths.

The individual assets average $-0.0219$ in terminal log growth, which is statistically zero. The buy-and-hold 50/50 portfolio averages $0.2983$. The rebalanced portfolio averages $0.3781 \pm 0.0200$. The theoretical excess growth is 0.40 over ten years, so the simulation is about one standard error below the formula.

The buy-and-hold portfolio is positive because the portfolio value is a sum of lognormal prices, and the sum has a positive log expectation. Some of the harvest is just convexity. The rebalancing adds another 0.0798 of log growth on top of that. The exact two-asset example isolates the rebalancing effect more cleanly because both assets end flat and the buy-and-hold portfolio ends flat too.

![Median paths of the assets and both portfolios](results/fig_volatility_paths.png)

## The paragraph that keeps the claim honest

The phrase "average return is zero" has two meanings, and they give opposite answers.

If the average log return is zero, each asset's log price is a martingale, and the rebalanced portfolio has positive expected log growth. That is the simulation above. The assets end flat on average, and the portfolio grows.

If the average arithmetic return is zero, each asset's price is a martingale, and the portfolio has zero expected simple return. Jensen's inequality then gives a negative expected log return. The portfolio loses money, just less than a single asset.

The second case is the control. The simulation with zero arithmetic drift gives $-0.8219$ for the individual assets, $-0.5017$ for buy-and-hold, and $-0.4219$ for the rebalanced portfolio. The rebalanced portfolio loses less, but it still loses. The premium is relative, not absolute.

This is the financial version of the second law. A demon cannot extract work from a single equilibrium bath without information. A portfolio cannot extract positive growth from zero arithmetic mean assets without a source of return. Volatility is a source of dispersion, not a source of arithmetic return.

## The cost of forgetting

The demon's memory erasure costs $kT\ln 2$. The investor's rebalancing costs the spread, the commission, or the market impact. The analogy is not perfect, but the structure is the same. The gross premium has to pay for the trades that capture it.

The simulation models a proportional cost per unit of one-way turnover. At 50 basis points, daily rebalancing earns 0.0361 per year against 0.0450 with no cost, a drag of 0.0090. Monthly rebalancing earns 0.0435 against 0.0454, a drag of 0.0019. Annual rebalancing earns 0.0408 against 0.0412, a drag of 0.0005.

![Transaction costs and rebalancing frequency](results/fig_transaction_costs.png)

The gross premium is set by the volatility and the correlation. The net premium is the gross premium minus the cost. There is an optimal rebalancing frequency for each cost level, and it moves toward slower rebalancing as costs rise.

The model ignores taxes, market impact, borrowing costs, and the fact that real returns are not geometric Brownian motions. It is a demonstration, not an investment strategy. The point is that the harvesting premium is real but finite, and it comes with a bill.

## What it all adds up to

Maxwell's demon, the flashing ratchet, and the rebalanced portfolio are three versions of one idea. A system measures a fluctuating state, uses the measurement to make a decision, and converts the fluctuation into a directed output. The measurement, the memory, and the feedback all have a cost. The second law, or its financial cousin, sends the bill.

The demon extracts $kT\ln 2$ per bit and pays $kT\ln 2$ to forget the bit. The ratchet turns a flashing potential into a current and pays for the flashing. The portfolio turns dispersion into log growth and pays the spread. None of them is a perpetual motion machine. All of them are bookkeeping devices that show where the entropy or the return comes from.

The honest version of volatility harvesting is not "free money from diversification." It is "a relative premium from dispersion, bounded by the variance, reduced by costs, and dependent on what you mean by average return." That is a less exciting sentence. It is also the one that survives contact with the math.

## Reproducing it

The code is in the repository. The short version:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m maxwell_ec all --output results
.venv/bin/python -m maxwell_ec ui
```

The `all` command runs the three experiments, writes the figures, and stores the numbers in `results/summary.json`. The `ui` command starts a local browser lab with five sections. The portfolio lab has sliders for volatility, correlation, costs, horizon, and allocation. The demon, Szilard, and ratchet sections run recorded or live cycles from the same Python modules. The results section reads `results/summary.json` and shows the ten figures. The full technical write-up, with the stage-by-stage entropy tables and the noisy-measurement derivations, is in `docs/REPORT_TECHNICAL.md`.

The repository is at <https://github.com/dakshbsdsba/maxwell-ec>. The test suite has 87 tests. Black and flake8 are clean. The code is modular, the interfaces are documented, and `DESIGN.md` explains the inputs, outputs, state transitions, invariants, edge cases, and design choices for every module.

The demon is not a loophole. The ratchet is not a perpetual motion machine. The portfolio is not a money pump. They are all ways of turning fluctuations into something useful, and they all send you a bill.
