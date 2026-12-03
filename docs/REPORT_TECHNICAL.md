# Maxwell's Demon, the Szilard Engine, and Volatility Harvesting

## Abstract

Maxwell's demon is a thought experiment about a being who sorts fast molecules from slow ones and appears to defeat the second law of thermodynamics. The resolution is not that the second law is wrong. The demon has to measure, store, and eventually erase information, and the physics of those operations restores the entropy balance. This report does three things. It explains the demon and its resolution in full. It simulates a Szilard engine, the one-particle heat engine that turns one bit into $kT\ln 2$ of work, and shows that the measured work converges to that value once the finite stiffness of the piston wall is accounted for. It then uses the same logic to study volatility harvesting, the claim that a rebalanced portfolio can grow even when the individual assets have zero average return. The mathematics is exact in discrete time and reduces to the excess growth formula of stochastic portfolio theory in continuous time. The simulation shows a rebalanced two-asset portfolio earning 0.378 in log growth over ten years while the assets average -0.022, against a theoretical excess growth of 0.400. The same simulation with zero arithmetic drift, rather than zero log drift, loses money. That contrast is the financial version of the second law, and it is the most important result in the report.

## Contents

1. Maxwell's demon
2. Simulating the Szilard engine
3. Thermal ratcheting
4. Volatility harvesting
5. Conclusion
6. References
7. Appendix A: Reproducibility
8. Appendix B: Notation

## 1. Maxwell's demon

### 1.1 The second law and the demon's promise

The second law of thermodynamics has several equivalent statements. The entropy statement says that the entropy of an isolated system never decreases. The Clausius statement says that heat does not flow spontaneously from a cold body to a hot body. The Kelvin-Planck statement says that no cyclic device can convert heat from a single thermal reservoir entirely into work. All three are bookkeeping rules about energy and entropy, and all three have survived every experimental test.

Maxwell's demon is a challenge to the bookkeeping. In 1867, James Clerk Maxwell wrote to Peter Guthrie Tait about a small being who could observe individual molecules. The being sits next to a tiny door in a partition between two chambers of gas. When a fast molecule approaches from the left, the being opens the door and lets it through to the right. When a slow molecule approaches from the right, the being lets it through to the left. After a while, the right chamber is hotter than the left. The demon has created a temperature difference from a uniform gas, and that temperature difference can run a heat engine. The engine produces work, and the demon appears to have paid nothing for it.

If that were true, the second law would be false. A single heat bath at temperature $T$ would be a source of unlimited work. The demon would be a perpetual motion machine of the second kind, a device that extracts work from equilibrium without a colder reservoir. The fact that no such machine exists is not in doubt. The interesting question is where the demon's bookkeeping fails.

### 1.2 The thought experiment

The setup is deliberately minimal. A box of volume $V$ is divided into two equal halves by an insulated partition. The partition has a small hole with a door. The gas is initially in equilibrium at temperature $T$, so the molecules in both halves have the same Maxwell-Boltzmann distribution.

The demon watches the molecules. It needs to know which ones are fast and which are slow, and it needs to open the door at the right moment. A fast molecule approaching from the left is allowed through to the right. A slow molecule approaching from the right is allowed through to the left. The demon does not push the molecules. It only opens and closes a door.

After many molecules have been sorted, the right half has a higher mean kinetic energy than the left half. The temperature on the right is higher. A heat engine can now run between the two halves, taking heat from the hot side, rejecting heat to the cold side, and producing work. The engine returns the gas to a uniform temperature, and the cycle can repeat.

The demon seems to have created a temperature difference without doing work. The door is massless, the partition is insulating, and the demon's movements are arbitrarily small. The only thing the demon has done is acquire and use information about the molecules. The paradox is that information seems to be free.

### 1.3 Where the entropy goes

The resolution starts with a simple observation. The demon is a physical system. Its memory is made of matter, and the states of that memory have entropy. If the demon is included in the accounting, the second law is safe.

Consider the simplest version, with a single particle in a box of volume $V$. The particle is equally likely to be in the left half or the right half. The Shannon entropy of the side is $\ln 2$ nats, which corresponds to a thermodynamic entropy of $k_B\ln 2$. The demon measures the side and records the result in a one-bit memory. Before the measurement, the memory is in a known state, say 0. After the measurement, the memory is 0 or 1 with equal probability.

The marginal entropy of the memory has increased by $k_B\ln 2$. The marginal entropy of the particle has not changed, because the particle's side was already uncertain. The joint entropy of the particle and the memory, however, has not changed. Before the measurement, the joint state was one of two possibilities, (left, 0) or (right, 0), with equal probability, so the joint entropy was $k_B\ln 2$. After the measurement, the joint state is one of two possibilities, (left, 0) or (right, 1), with equal probability, so the joint entropy is still $k_B\ln 2$. The memory's entropy increase is exactly offset by the correlation between the memory and the particle. The measurement has moved entropy from the particle's side into the correlation, not created it.

The rest of the cycle is easier to track if the stages are kept separate. The table below uses units of $k_B$ for entropy and $kT$ for work and heat. A positive work means the stage does work on the outside world. A positive heat means the stage absorbs heat from the environment.

| Stage | $\Delta S_\text{gas}$ | $\Delta S_\text{memory}$ | $\Delta S_\text{environment}$ | Work | Heat |
|---|---:|---:|---:|---:|---:|
| Confine and measure | $-\ln 2$ | $+\ln 2$ | $0$ | $0$ | $0$ |
| Isothermal expansion | $+\ln 2$ | $0$ | $-\ln 2$ | $+kT\ln 2$ | $+kT\ln 2$ |
| Erase memory | $0$ | $-\ln 2$ | $+\ln 2$ | $-kT\ln 2$ | $-kT\ln 2$ |
| Total | $0$ | $0$ | $0$ | $0$ | $0$ |

The confinement stage is where the gas entropy falls. Inserting the partition while the particle is on one side reduces the available volume from $V$ to $V/2$, and the gas entropy drops by $k_B\ln 2$. The memory's entropy rises by the same amount, so the total is unchanged. The expansion stage returns the gas to volume $V$ and extracts $kT\ln 2$ of work. The gas absorbs $kT\ln 2$ of heat from the environment, so the environment's entropy falls by $k_B\ln 2$. The memory still holds its bit. The erasure stage resets the memory to 0. The memory's entropy falls by $k_B\ln 2$, and the environment's entropy rises by the same amount because the erasure dissipates at least $kT\ln 2$ of heat. The total entropy change over the full cycle is zero in the reversible limit, and positive if any stage is irreversible.

The important point is that the gas does not return to its initial state until the partition is removed. The full cycle is: insert partition, measure, expand, remove partition, erase memory. The gas entropy changes cancel. The memory entropy changes cancel. The environment entropy changes cancel. The net work is zero. The demon has not produced free energy. It has borrowed entropy from the correlation and paid it back when the memory was erased.

### 1.4 Szilard's one-particle engine

Leo Szilard made the argument quantitative in 1929. His engine has one particle in a box of volume $V$ at temperature $T$. A partition is inserted at the midpoint, and the particle is found on one side. The piston is attached to the empty side and the particle is allowed to expand isothermally back to the full volume.

The equation of state for one particle is $PV = kT$. The work done during an isothermal expansion from $V/2$ to $V$ is

$$
W = \int_{V/2}^{V} P\,dV = \int_{V/2}^{V} \frac{kT}{V}\,dV = kT\ln 2.
$$

For an ideal gas at constant temperature, the internal energy does not change, so the first law gives $Q = W$. The gas absorbs $kT\ln 2$ of heat from the environment and does $kT\ln 2$ of work on the piston. The entropy change of the gas is $+k_B\ln 2$, and the entropy change of the environment is $-k_B\ln 2$. The expansion itself is reversible and has zero total entropy production.

The engine converts one bit of information into $kT\ln 2$ of work. The information is the answer to the question "which side is the particle on?" The answer has one bit of entropy, and the engine extracts exactly $kT\ln 2$ per bit. Szilard already saw that the measurement must have a cost. He did not have the language of Landauer erasure, but he understood that the demon's knowledge is not free.

The efficiency of the engine needs care. Relative to the heat absorbed during the expansion, the efficiency is $W/Q = 1$. That looks like a violation of the Kelvin-Planck statement, which forbids a cyclic device from converting heat from a single reservoir entirely into work. The engine is not cyclic until the memory is erased. The erasure stage consumes $kT\ln 2$ of work, so the net work over the full cycle is zero. The expansion stage is a reversible isothermal process, and its efficiency of one is not a violation because it is not a complete cycle.

### 1.5 Landauer's principle and Bennett's exorcism

Rolf Landauer supplied the missing cost in 1961. Erasing one bit of information costs at least $kT\ln 2$ of work, dissipated as heat. The argument is short. A bit with two equally likely states has entropy $k_B\ln 2$. Erasure maps both states to a single state with entropy zero. The entropy of the memory decreases by $k_B\ln 2$. The second law says the environment's entropy must increase by at least the same amount, which requires dissipating at least $kT\ln 2$ of heat. The cost is independent of how the bit is stored. It is a lower bound, and it is saturated by a reversible erasure protocol.

Charles Bennett completed the exorcism in 1982. His key observation is that measurement can be reversible. A measurement is a physical interaction that correlates the memory with the system. If the interaction is unitary and the memory starts in a pure state, the joint entropy of the system and memory does not change. The memory's marginal entropy increases, but the correlation carries the entropy. There is no minimum cost for measurement in principle. The cost is in forgetting.

A demon with a finite memory can run only a finite number of cycles before the memory is full. To continue, it must erase. The erasure cost is exactly the work the engine extracted. The net work over a long run is zero. A demon with an unbounded memory can keep extracting work, but the entropy is stored in the memory, and the total entropy of the universe does not decrease. The demon is not a perpetual motion machine. It is a device that converts information into work and pays for the information when it discards it.

This is the modern statement of the second law for information engines. The demon is not a loophole. It is a bookkeeping device that shows exactly where the entropy goes.

### 1.6 The modern information bound

The Szilard engine is the simplest case of a general result. A feedback-controlled system that measures a state and uses the measurement to choose a protocol can extract at most

$$
\langle W \rangle \le \Delta F + kT\,I(X;Y),
$$

where $\Delta F$ is the free energy change of the system, $I(X;Y)$ is the mutual information between the system state $X$ and the measurement outcome $Y$, and the average is over the measurement outcomes. This is the Sagawa-Ueda bound. For a cyclic process, $\Delta F = 0$, so the extractable work is bounded by $kT\,I$. The Szilard engine saturates the bound with a perfect one-bit measurement, $I = \ln 2$ nats, and $W = kT\ln 2$.

The bound matters most when the measurement is noisy. Suppose the demon measures a fair bit through a binary symmetric channel with error rate $e$. The mutual information is

$$
I = 1 - h(e) \quad \text{bits},
$$

where $h(e) = -e\log_2 e - (1-e)\log_2(1-e)$ is the binary entropy in bits. The maximum extractable work is $kT\ln 2\,[1-h(e)]$. The optimal protocol does not trust the measurement completely. It moves the partition by only a fraction

$$
x = 1 - 2e
$$

of the full expansion. If the measurement is correct, the particle pushes the partition through the fraction $x$ and the work is $kT\ln(1+x)$. If the measurement is wrong, the partition moves into the particle's side and compresses it. The work is $kT\ln(1-x)$, which is negative. The expected work is

$$
\langle W \rangle = (1-e)kT\ln(1+x) + e kT\ln(1-x).
$$

Substituting $x=1-2e$ gives

$$
\langle W \rangle = kT\ln 2\,[1-h(e)].
$$

The derivative of the expected work with respect to $x$ is zero at $x=1-2e$, so this is the optimal fraction. At $e=0$ the demon uses the full expansion. At $e=0.5$ it does not move the partition at all, because the measurement carries no information.

The full-expansion protocol is not physically admissible when the measurement can be wrong. If the demon moves the partition all the way in the measured direction and the measurement is wrong, the partition compresses the particle without bound. The work in that branch diverges to negative infinity. The partial expansion keeps the wrong branch finite and balances it against the correct branch. The balance point is exactly the information bound.

The table below makes the result concrete for $kT=1$. The expansion fraction is $x=1-2e$. The correct and wrong columns are the work in each branch. The expected gross work is the probability-weighted average. The net work subtracts the Landauer cost of erasing the bit, which is $kT\ln 2 = 0.6931$.

| Error rate $e$ | $I$ (bits) | $x$ | Correct branch | Wrong branch | Expected gross | Net after erasure |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 1.0000 | 1.000 | 0.6931 | not reached | 0.6931 | 0.0000 |
| 0.01 | 0.9192 | 0.980 | 0.6831 | -3.9120 | 0.6371 | -0.0560 |
| 0.05 | 0.7136 | 0.900 | 0.6419 | -2.3026 | 0.4946 | -0.1985 |
| 0.10 | 0.5310 | 0.800 | 0.5878 | -1.6094 | 0.3681 | -0.3251 |
| 0.20 | 0.2781 | 0.600 | 0.4700 | -0.9163 | 0.1927 | -0.5004 |
| 0.50 | 0.0000 | 0.000 | 0.0000 | 0.0000 | 0.0000 | -0.6931 |

At $e=0.5$ the measurement is pure noise. The mutual information is zero, the optimal fraction is zero, and the demon does not move the partition. It still pays the erasure cost, so the net work is $-kT\ln 2$. The bound is saturated for every error rate.

The bound also clarifies what "information is physical" means. The mutual information is not a metaphor. It is a resource that can be converted into work, and the conversion rate is $kT$ per nat. The demon is an information engine, and the second law is an entropy accounting rule for information engines.

### 1.7 Experimental status

The Szilard engine was a thought experiment for most of the twentieth century. It is now a laboratory object. Toyabe, Sagawa, Ueda, Muneyuki, and Sano demonstrated an information-to-energy conversion with a colloidal particle in a double-well potential in 2010. They measured the work distribution and checked the generalized Jarzynski relation that includes the mutual information. Bérut, Arakelyan, Petrosyan, Ciliberto, Dillenschneider, and Lutz measured Landauer's erasure cost with a colloidal particle in 2012. Koski, Maisi, Sagawa, and Pekola observed the role of mutual information in a single-electron Maxwell demon in 2014. Jun, Gavrilov, and Bechhoefer built a feedback trap that tests Landauer's principle with high precision.

The experiments agree with the theory at the $kT$ scale. They also show that the demon is not a special kind of being. It is a measurement and feedback loop, and any physical system that implements the loop can act as a demon. The interesting physics is in the information accounting, not in the intelligence of the demon.

### 1.8 The name

Maxwell did not use the word demon. He wrote about a "finite being" with "microscopic eyes" that could "see" individual molecules. William Thomson, later Lord Kelvin, coined the term "demon" in 1874. The Greek word *daimon* means a spirit or a lesser deity, not the Christian devil. The name stuck because it captures the sense of a mischievous intelligence that seems to outwit the laws of physics.

The computing term "daemon" is usually traced to MIT's Compatible Time-Sharing System in the 1960s. Fernando Corbató's team needed a name for background processes that ran without a user, and someone suggested Maxwell's demon. The mailer daemon and the other Unix daemons are descendants of that naming convention. The spelling "daemon" is older than Unix, but the computing usage carries the thermodynamics joke. A daemon is a process that watches for events and acts on them, which is exactly what Maxwell's demon does.

## 2. Simulating the Szilard engine

### 2.1 The model

The simulation uses a one-dimensional box of length $L$ with a single particle at temperature $T$. The particle is overdamped, so its motion is described by the Langevin equation

$$
\gamma\,dx = -\frac{\partial U}{\partial x}\,dt + \sqrt{2\gamma kT}\,dW,
$$

where $\gamma$ is the friction coefficient, $U(x;L)$ is the potential, and $dW$ is a Wiener increment. The box has a hard reflecting wall at $x=0$ and a soft moving wall at $x=L$. The soft wall is

$$
U(x;L) =
\begin{cases}
0, & 0 \le x \le L,\\
\frac{1}{2}\kappa(x-L)^2, & x > L.
\end{cases}
$$

The partition starts at $L_i = L/2$. The particle is measured to be on the left or the right. By symmetry, it is enough to simulate the case where the particle is on the left and the piston moves from $L_i$ to $L_f = L$. The mirror case has the same work distribution.

The work done by the particle on the piston during a small change $dL$ is

$$
dW = \kappa(x-L)\,dL \quad \text{for } x>L,
$$

and zero otherwise. The code accumulates this quantity at every time step. The work is positive when the particle is in the wall and the wall moves outward, which is the case when the particle pushes the piston.

### 2.2 The exact work

The soft wall has a partition function that can be computed exactly. For a wall at $L$,

$$
Z(L) = \int_0^L dx + \int_L^\infty e^{-\kappa(x-L)^2/(2kT)}\,dx
= L + \sqrt{\frac{\pi kT}{2\kappa}}
= L + c,
$$

where $c = \sqrt{\pi kT/(2\kappa)}$. The free energy is $F(L) = -kT\ln Z(L) = -kT\ln(L+c)$, up to a constant that does not depend on $L$. The reversible work done by the particle during an isothermal expansion from $L_i$ to $L_f$ is

$$
W_\text{rev} = F(L_i) - F(L_f)
= kT\ln\frac{L_f+c}{L_i+c}.
$$

In the hard-wall limit $\kappa\to\infty$, $c\to0$ and

$$
W_\text{rev} \to kT\ln\frac{L_f}{L_i} = kT\ln 2.
$$

The soft-wall correction is therefore

$$
\Delta W = kT\ln 2 - kT\ln\frac{L_f+c}{L_i+c}.
$$

The simulation reports the measured soft-wall work, the exact soft-wall work, and the corrected hard-wall estimate. The correction is not a fudge. It is the exact free energy difference between the soft wall and the hard wall.

### 2.3 The Langevin piston

The simulation uses dimensionless units with $kT=1$, $\gamma=1$, and $\kappa=100$. The box starts at $L_i=1$ and ends at $L_f=2$. The protocol is linear in time,

$$
L(t) = L_i + (L_f - L_i)\frac{t}{T_p},
$$

with $T_p = 200$. The time step is $dt=2\times10^{-3}$, so there are $10^5$ steps per cycle. The particle is equilibrated at $L_i$ for 3000 steps before the protocol starts. The simulation runs 600 independent cycles.

The number of cycles is chosen to keep the standard error of the mean below 0.003. The standard deviation of the single-cycle work is about 0.056, so the standard error with 600 cycles is about 0.0023. The work distribution in the histogram spans roughly 0.45 to 0.80, which is consistent with that spread.

The simulation is vectorized over cycles. Each step updates an array of 600 particle positions. The full run takes about half a minute on the machine used for this report.

### 2.4 The soft-wall correction

For $\kappa=100$ and $kT=1$, the offset is

$$
c = \sqrt{\frac{\pi}{200}} = 0.1253.
$$

The exact soft-wall work is

$$
W_\text{soft} = \ln\frac{2+0.1253}{1+0.1253} = \ln(1.8889) = 0.6359.
$$

The hard-wall work is $\ln 2 = 0.6931$. The correction is $0.0573$. The measured soft-wall work is $0.6372 \pm 0.0023$, which is $0.0013$ above the exact soft-wall value, or about half a standard error. The corrected hard-wall estimate is $0.6945 \pm 0.0023$, which is $0.0014$ above the exact value, again about half a standard error. The agreement is good.

The correction is large enough that it cannot be ignored. A raw measurement of 0.637 would look like an 8 percent failure if it were compared directly with $kT\ln 2$. The soft-wall free energy explains the difference exactly. The hard-wall limit is recovered by adding the correction, not by pretending the wall is hard.

### 2.5 Results

The figure below shows the distribution of work over the 600 cycles. The measured mean is the solid grey line. The exact soft-wall value is the dashed orange line. The hard-wall value is the dotted green line.

![Work distribution for the Szilard engine](../results/fig_szilard_work_hist.png)

The distribution is narrow and roughly symmetric around 0.637. The measured mean sits almost on top of the exact soft-wall value. The hard-wall value is visibly to the right, which is the correction at work.

The numerical summary is:

| Quantity | Value |
|---|---:|
| Cycles | 600 |
| Measured mean work | 0.63724 |
| Standard error | 0.00227 |
| Exact soft-wall work | 0.63585 |
| Soft-wall correction | 0.05730 |
| Corrected hard-wall estimate | 0.69454 |
| Exact hard-wall work, $kT\ln 2$ | 0.69315 |

The corrected estimate is within 0.2 percent of $kT\ln 2$. The simulation is not a proof of the Szilard result. The result is exact statistical mechanics. The simulation is a check that the Langevin dynamics and the work definition reproduce the exact free energy difference. They do.

### 2.6 Finite-time convergence

A reversible protocol takes infinite time. The simulation uses a finite protocol time, so the measured work should approach the reversible value from below as the protocol slows down. The figure below shows the hard-wall estimate for protocol times of 50, 100, and 200.

![Finite-time convergence of the Szilard engine](../results/fig_szilard_convergence.png)

The estimates are 0.6769, 0.6872, and 0.6913. The exact value is 0.6931. The convergence is monotonic and roughly linear in $1/T_p$. The remaining gap at $T_p=200$ is about 0.0018, which is within the statistical error of the 300-cycle runs used for the scan. The trend is what matters. A slower piston extracts more work, and the limit is $kT\ln 2$.

The finite-time deficit is dissipation. The particle and the wall are not in equilibrium during the protocol. The friction converts some of the available work into heat, and the measured work is lower than the reversible value. The deficit shrinks as the protocol slows down, which is the standard quasistatic limit.

### 2.7 The full cycle and erasure

The piston simulation covers only the expansion stage. The full cycle includes the measurement, the confinement, the expansion, and the erasure. The `szilard.py` module computes the exact bookkeeping for the ideal cycle. The audit has three stages, and each stage has zero total entropy change.

| Stage | $\Delta S_\text{gas}$ | $\Delta S_\text{memory}$ | $\Delta S_\text{environment}$ | Work | Heat |
|---|---:|---:|---:|---:|---:|
| Confine and measure | $-0.6931$ | $+0.6931$ | $0$ | $0$ | $0$ |
| Isothermal expansion | $+0.6931$ | $0$ | $-0.6931$ | $+0.6931$ | $+0.6931$ |
| Erase memory | $0$ | $-0.6931$ | $+0.6931$ | $-0.6931$ | $-0.6931$ |
| Total | $0$ | $0$ | $0$ | $0$ | $0$ |

The cycle-level simulation confirms the net work. With 20,000 cycles and a perfect measurement, the mean gross work is 0.69315 and the mean net work is exactly zero. With a nominal 10 percent measurement error, the realized error rate is 10.07 percent, the mean gross work is 0.36653, and the mean net work is -0.32662. The exact value at 10 percent is 0.36806. The gross work is below the clean case because the optimal partial expansion is only 0.8 of the full expansion, and the wrong branch has negative work. The net work is negative because the demon still pays the erasure cost on every cycle.

The negative net work is not a problem for the second law. It is the expected result when the demon's information is imperfect and the erasure cost is fixed. The demon would do better to skip cycles when the measurement is uncertain, which is exactly what the optimal protocol does.

### 2.8 Noisy measurement

The table in Section 1.6 gives the optimal work for a binary symmetric measurement. The simulation uses the partial-expansion protocol with $x=1-2e$. At a 10 percent error rate, the expansion fraction is 0.8, the correct branch extracts $\ln(1.8)=0.5878$, and the wrong branch costs $\ln(0.2)=-1.6094$. The expected gross work is 0.36806, which matches the information bound $kT\ln 2[1-h(0.1)]=0.36806$ to five decimal places. The 20,000-cycle run gives 0.36653 at a realized error rate of 10.07 percent, which is consistent with the theoretical value at that realized rate.

The simulation is a check on the protocol, not just the formula. The code draws the measurement error, selects the branch, and averages the work. The result converges to the bound. The optimal fraction is the point where the gain from a larger expansion on the correct branch is exactly offset by the loss on the wrong branch.

### 2.9 What the simulation shows

The simulation shows three things. First, the Langevin piston reproduces the exact soft-wall free energy to within half a standard error. Second, the hard-wall limit is $kT\ln 2$ once the finite stiffness is corrected. Third, the full cycle nets to zero when the erasure cost is included. The Szilard engine is a real engine, but it is not a free-energy machine. It is a machine that converts one bit into $kT\ln 2$ of work and pays the same amount to forget the bit.

## 3. Thermal ratcheting

### 3.1 Feynman's ratchet and pawl

Richard Feynman's ratchet and pawl is the mechanical version of the same idea. A paddle wheel is immersed in a gas at temperature $T_1$. The wheel is connected by an axle to a ratchet at temperature $T_2$. A pawl presses against the ratchet teeth and allows the axle to turn in one direction only. The gas molecules collide with the paddle wheel and try to turn it. The pawl blocks the backward motion.

At $T_1 = T_2$, the ratchet does not turn. The pawl is itself a thermal object. It jiggles, and sometimes it lifts out of a tooth and lets the axle slip backward. The backward slips are as frequent as the forward turns, so the net rotation is zero. If the pawl were perfectly rigid and cold, the ratchet would turn forever, which would violate the second law. The pawl's own fluctuations are what save the law.

If $T_1 > T_2$, the paddle wheel is hotter than the ratchet. The gas does more work on the wheel than the pawl's fluctuations can undo, and the axle turns. The ratchet is a heat engine. It takes heat from the hot gas, rejects heat to the cold ratchet, and does work. The efficiency is bounded by the Carnot efficiency between the two temperatures.

The ratchet is a rectifier of fluctuations. It converts the random motion of the gas into directed motion, but only when there is a temperature difference or another source of free energy. A ratchet in equilibrium does nothing on average.

### 3.2 The flashing ratchet

The flashing ratchet is a simpler model of the same physics. A particle moves in a periodic asymmetric potential $V(x)$. The potential is switched on for a fraction of every cycle and off for the rest. When the potential is on, the particle settles into a well. When the potential is off, the particle diffuses freely. When the potential comes back on, the particle is captured by whichever well is nearest. If the potential is asymmetric, the capture regions have different widths, and the particle has a net drift.

The potential used in the simulation is

$$
V(x) = B\left[\sin(2\pi x) + a\sin(4\pi x)\right],
$$

with $B=2$ and $a=0.25$. The force is

$$
F(x) = -B\left[2\pi\cos(2\pi x) + 4\pi a\cos(4\pi x)\right].
$$

The symmetric control is

$$
V_\text{sym}(x) = B\left[1-\cos(2\pi x)\right],
$$

with force $F_\text{sym}(x) = -2\pi B\sin(2\pi x)$. The symmetric potential has no preferred direction. Flashing it should produce no net current, even though the particle moves.

The flashing protocol has period $\tau$ and duty cycle 0.5. The potential is on for $\tau/2$ and off for $\tau/2$. The simulation uses 2000 particles, 100 cycles, and a time step of $10^{-3}$. The current is the mean unwrapped displacement per unit time.

### 3.3 Fokker-Planck and the zero-current condition

The overdamped Langevin equation is

$$
\gamma\frac{dx}{dt} = -V'(x,t) + \xi(t),
$$

with $\langle \xi(t)\xi(t')\rangle = 2\gamma kT\,\delta(t-t')$. The probability density $\rho(x,t)$ satisfies the Fokker-Planck equation

$$
\frac{\partial \rho}{\partial t}
= \frac{1}{\gamma}\frac{\partial}{\partial x}
\left[\rho\,V'(x,t) + kT\frac{\partial \rho}{\partial x}\right].
$$

For a time-independent potential with periodic boundary conditions, the stationary current is

$$
J = -\frac{1}{\gamma}\left[\rho\,V'(x) + kT\,\rho'(x)\right].
$$

The stationary solution is the Boltzmann distribution $\rho(x) \propto e^{-V(x)/kT}$. Substituting it gives $J=0$. The current vanishes because the potential and the density are in detailed balance. There is no rectification without a non-equilibrium drive.

When the potential is flashed, the density is not Boltzmann, and the current can be nonzero. The external switching does work on the particle. The average current over a period is the rectified motion. The second law is satisfied because the switching energy is at least the work extracted by the current.

### 3.4 Simulation

The simulation is a direct Euler-Maruyama integration of the Langevin equation. The particle position is kept unwrapped, and the force is evaluated at $x \bmod 1$. The displacement is accumulated at every step. The periodic domain is $[0,1)$, and the potential is periodic with period 1.

The control experiments are:

- Static on: the potential is always on. The particle is trapped in a well, and the current should be zero.
- Static off: the potential is always off. The particle diffuses freely, and the current should be zero.
- Symmetric flashing: the potential is flashed, but it is symmetric. The current should be zero by symmetry.

The asymmetric flashing run is the only one that should produce a nonzero current.

### 3.5 Results

The figure below shows the current as a function of the flashing period.

![Current of the flashing ratchet](../results/fig_ratchet_current.png)

The current peaks at $\tau=0.1$ with a value of $0.2857 \pm 0.0090$ periods per unit time. The current at $\tau=0.02$ is $0.0703 \pm 0.0185$, at $\tau=0.05$ is $0.2280 \pm 0.0119$, at $\tau=0.2$ is $0.2233 \pm 0.0062$, at $\tau=0.5$ is $0.0944 \pm 0.0038$, and at $\tau=1.0$ is $0.0409 \pm 0.0025$. The peak is broad. The current falls off for very short periods because the particle does not have time to diffuse between wells, and for very long periods because the potential is on for so long that the particle is always trapped.

The controls are:

| Control | Current | Standard error |
|---|---:|---:|
| Static on | 0.00254 | 0.00417 |
| Static off | 0.00205 | 0.00987 |
| Symmetric flashing | 0.01284 | 0.00926 |

All three are consistent with zero at the two-sigma level. The symmetric flashing value is 1.4 standard errors from zero. The asymmetric current is more than twenty times the symmetric control and more than thirty standard errors from zero.

The trajectory figure shows a few particles over two flashing cycles. The shaded regions are the on phases. The particles drift upward on average, with Brownian fluctuations along the way.

![Trajectories of the flashing ratchet](../results/fig_ratchet_trajectory.png)

### 3.6 What the ratchet shows

The ratchet shows that rectification requires two ingredients. The potential must be asymmetric, and the system must be driven out of equilibrium. Neither ingredient alone is enough. A static asymmetric potential has zero current because of detailed balance. A flashed symmetric potential has zero current because of symmetry. The combination produces a current.

The ratchet is not a perpetual motion machine. The flashing protocol does work on the particle. The current is a conversion of the flashing energy into directed motion. The efficiency is not one, and the second law is safe.

The ratchet is also a useful analogy for the portfolio. A rebalancing rule is a flashing potential in the space of portfolio weights. The target weights are the wells, the price fluctuations are the thermal noise, and the rebalancing trades are the flashing. The excess growth is the net current. The analogy is not exact, but it captures the essential structure: a feedback rule rectifies fluctuations into a directed drift, and the drift requires a source of free energy or information.

## 4. Volatility harvesting

### 4.1 The portfolio as a ratchet

A portfolio of two assets with target weights $w$ and $1-w$ is rebalanced at the start of every period. If asset 1 has simple return $R_1$ and asset 2 has simple return $R_2$, the portfolio's gross return is

$$
G = 1 + wR_1 + (1-w)R_2 = wA + (1-w)B,
$$

where $A = 1+R_1$ and $B = 1+R_2$ are the gross returns. The rebalancing rule sells the asset that has risen relative to its target and buys the asset that has fallen. It is a feedback controller. It measures the current weights, compares them with the target, and trades the difference.

The ratchet analogy is this. The relative price of the two assets is the particle position. The target weight is the potential well. The rebalancing trade is the flashing. The portfolio's log growth is the net current. The volatility of the assets is the temperature. The transaction cost is the erasure cost.

The analogy is a guide, not a proof. The proof is the inequality in the next section.

### 4.2 The exact discrete inequality

The logarithm is concave. For any positive $A$ and $B$ and any $w\in[0,1]$, weighted AM-GM gives

$$
wA + (1-w)B \ge A^w B^{1-w}.
$$

Taking logarithms,

$$
\log\left[wA + (1-w)B\right]
\ge w\log A + (1-w)\log B.
$$

The inequality is strict unless $A=B$. This is the entire mathematics of volatility harvesting in discrete time. The portfolio's log return is at least the weighted average of the assets' log returns. The difference is the rebalancing premium:

$$
P = \log\left[wA + (1-w)B\right] - \left[w\log A + (1-w)\log B\right] \ge 0.
$$

Summing over $T$ periods,

$$
g_p = \frac{1}{T}\sum_{t=1}^{T}\log G_t
= w g_1 + (1-w)g_2 + \frac{1}{T}\sum_{t=1}^{T}P_t,
$$

where $g_1$ and $g_2$ are the assets' average log returns. The premium is nonnegative path by path, not just in expectation. It is zero only when the two assets have identical returns in every period.

For small returns, the premium is approximately

$$
P \approx \frac{1}{2}w(1-w)(R_1-R_2)^2.
$$

The derivation is a second-order Taylor expansion around $R_1=R_2=0$. The first derivatives vanish because the portfolio and the weighted average agree to first order. The second derivative matrix gives the quadratic form above. The premium is proportional to the squared difference in returns, which is why it is called volatility harvesting. The portfolio earns more when the assets disagree.

The exact inequality is stronger than the small-return approximation. It holds for large returns, for non-normal returns, and for any dependence structure. The only requirement is that the assets have positive gross returns and the portfolio is rebalanced to the target weights.

### 4.3 The continuous-time decomposition

The continuous-time version uses geometric Brownian motion. Asset $i$ follows

$$
\frac{dS_i}{S_i} = \mu_i\,dt + \sigma_i\,dW_i,
$$

where $dW_i$ are correlated Brownian motions with correlation $\rho_{ij}$. Ito's lemma gives

$$
d\log S_i = \left(\mu_i - \frac{1}{2}\sigma_i^2\right)dt + \sigma_i\,dW_i.
$$

The asset's log growth rate is $g_i = \mu_i - \frac{1}{2}\sigma_i^2$.

A constant-weight portfolio has value $P$ with

$$
\frac{dP}{P} = \sum_i w_i\frac{dS_i}{S_i} = \mu_p\,dt + \sigma_p\,dW_p,
$$

where

$$
\mu_p = \sum_i w_i\mu_i,
\qquad
\sigma_p^2 = \sum_i\sum_j w_i w_j \rho_{ij}\sigma_i\sigma_j.
$$

Applying Ito to $\log P$,

$$
d\log P = \left(\mu_p - \frac{1}{2}\sigma_p^2\right)dt + \sigma_p\,dW_p.
$$

Substituting $\mu_p = \sum_i w_i(g_i + \frac{1}{2}\sigma_i^2)$ gives

$$
g_p = \sum_i w_i g_i + \frac{1}{2}\left(\sum_i w_i\sigma_i^2 - \sigma_p^2\right).
$$

The second term is the excess growth rate

$$
\gamma_p = \frac{1}{2}\left(\sum_i w_i\sigma_i^2 - \sigma_p^2\right).
$$

It is nonnegative. The pairwise identity is

$$
\sum_i w_i\sigma_i^2 - \sigma_p^2
= \sum_{i<j} w_i w_j\left[(\sigma_i-\sigma_j)^2 + 2(1-\rho_{ij})\sigma_i\sigma_j\right].
$$

Every term on the right is nonnegative. The excess growth is zero if and only if every pair has equal volatility and perfect correlation, or if the portfolio holds only one asset. For two assets with equal volatility $\sigma$ and correlation $\rho$,

$$
\gamma_p = w(1-w)(1-\rho)\sigma^2.
$$

For equal weights, $\gamma_p = \frac{1}{4}(1-\rho)\sigma^2$. With $\sigma=0.4$ and $\rho=0$, $\gamma_p = 0.04$ per year. That is the number the simulation is designed to recover.

The continuous-time formula is the small-time limit of the discrete inequality. The discrete inequality is more general, but the continuous formula is easier to interpret. It separates the assets' growth from the portfolio's diversification benefit. The first term is what the assets do. The second term is what the rebalancing does.

### 4.4 The two-asset round trip

The cleanest example is deterministic. Asset A goes from 100 to 200 to 100. Asset B goes from 100 to 50 to 100. Both assets end exactly where they started, so each has a total return of zero and an average log return of zero.

A 50/50 portfolio is rebalanced after the first period. In the first period, the portfolio holds 50 in A and 50 in B. A rises to 200, so the A holding is worth 100. B falls to 50, so the B holding is worth 25. The portfolio is worth 125, a return of 25 percent. The portfolio is rebalanced back to 50/50, so it holds 62.50 in each asset. In the second period, A falls from 200 to 100, so the A holding is worth 31.25. B rises from 50 to 100, so the B holding is worth 125. The portfolio is worth 156.25, a return of 25 percent.

The total return is 56.25 percent. The assets' total return is zero. The portfolio's log growth per period is $\log(1.25) = 0.2231$. The assets' log growth is zero. The premium is 0.2231 per period.

![Exact two-period round trip](../results/fig_round_trip.png)

The arithmetic mean of each asset's simple returns is not zero. Asset A has returns of +100 percent and -50 percent, so its arithmetic mean is +25 percent. Asset B has -50 percent and +100 percent, also +25 percent. The geometric mean of each asset is zero. The portfolio's geometric mean is +25 percent. The example is a case where the geometric average is the relevant "average return." If the assignment says "average return is zero," this is the sense in which it is true for the assets and false for the portfolio.

### 4.5 Monte Carlo with zero log drift

The continuous-time simulation uses two assets with $\sigma=0.4$, zero correlation, zero log drift, and a ten-year horizon. The time step is one trading day, $dt=1/252$, and there are 2000 independent paths. Each asset's log price is a martingale, so its expected terminal log growth is zero. The expected terminal simple return is positive, $\exp(\frac{1}{2}\sigma^2 T)$, because of the Ito correction.

The results are:

| Strategy | Mean terminal log growth | Standard error |
|---|---:|---:|
| Individual assets | -0.0219 | 0.0200 |
| Buy and hold 50/50 | 0.2983 | 0.0218 |
| Rebalanced 50/50 | 0.3781 | 0.0200 |

The theoretical excess growth is $0.04$ per year, or $0.40$ over ten years. The rebalanced portfolio's mean is 0.3781, which is 1.1 standard errors below the theoretical value. The individual assets' mean is -0.0219, which is consistent with zero. The buy-and-hold portfolio's mean is 0.2983, which is positive because the portfolio value is the sum of the asset prices and the sum of lognormals has a positive log expectation. The rebalancing adds another 0.0798 of log growth on top of the buy-and-hold result.

The buy-and-hold result is a useful control. It shows that some of the "harvest" is just the convexity of the portfolio value. The rebalancing premium proper is the difference between the rebalanced and buy-and-hold portfolios. The exact two-asset example isolates that difference more cleanly because the assets end flat and the buy-and-hold portfolio also ends flat.

The figure below shows the distributions of terminal log growth. The rebalanced distribution is shifted to the right of the individual assets. The buy-and-hold distribution sits between them.

![Terminal log growth distributions](../results/fig_volatility_growth.png)

The median paths figure shows the same effect over time. The median asset path is roughly flat, while the median rebalanced portfolio grows to about 1.7 over ten years. The median buy-and-hold portfolio grows to about 1.45.

![Median paths of assets and portfolios](../results/fig_volatility_paths.png)

The premium depends on correlation and on the number of assets. The figure below shows both. The left panel plots the excess growth against the common correlation for two equal-weight assets with $\sigma=0.4$. The premium falls linearly from 0.06 at $\rho=-0.5$ to zero at $\rho=1$. The simulation point at $\rho=0$ is close to the theoretical line. The right panel plots the excess growth for $n$ equal-weight assets with $\sigma=0.4$ and zero correlation. The premium rises from zero at $n=1$ to 0.08 at $n=10$, approaching the limit $\frac{1}{2}\sigma^2 = 0.08$.

![Excess growth against correlation and asset count](../results/fig_rebalancing_premium.png)

### 4.6 The arithmetic-mean no-go

The phrase "average return is zero" has two possible meanings, and they give opposite results. If the average log return is zero, the assets are martingales in log price, and the rebalanced portfolio has positive expected log growth. If the average arithmetic return is zero, the assets are martingales in price, and the rebalanced portfolio has negative expected log growth.

The second case is the no-go result. If $\mathbb{E}[A] = \mathbb{E}[B] = 1$, then the portfolio's arithmetic expectation is

$$
\mathbb{E}[G] = w\mathbb{E}[A] + (1-w)\mathbb{E}[B] = 1.
$$

The portfolio's expected simple return is zero. Jensen's inequality gives

$$
\mathbb{E}[\log G] \le \log\mathbb{E}[G] = 0,
$$

with strict inequality whenever $G$ has nonzero variance. The expected log growth is negative. Rebalancing cannot turn zero arithmetic mean into positive geometric growth. It can only reduce the loss relative to a single asset.

The simulation with zero arithmetic drift confirms this. The assets' mean terminal log growth is -0.8219 over ten years. The rebalanced portfolio's mean is -0.4219, which matches the theoretical $-0.40$ within 1.1 standard errors. The buy-and-hold portfolio's mean is -0.5017. The rebalanced portfolio loses less than the buy-and-hold portfolio and much less than the individual assets, but it still loses. The premium is relative, not absolute.

![Zero log drift versus zero arithmetic drift](../results/fig_drift_comparison.png)

This is the financial version of the second law. The Szilard engine cannot extract work from a single equilibrium bath without information. The portfolio cannot extract positive growth from zero arithmetic mean assets without a source of return. The volatility is not a source of return in the arithmetic-mean sense. It is a source of dispersion, and dispersion can be harvested into log growth only when the assets' log returns are not already negative enough to cancel it.

The two-asset round trip is not a counterexample. The assets have zero geometric return, but their arithmetic mean returns are +25 percent. The portfolio's geometric return is also +25 percent, because the rebalancing captures the full arithmetic mean instead of suffering each asset's own volatility drag. The geometric framing makes the result look like magic. The arithmetic framing shows where the return comes from.

### 4.7 Transaction costs

Rebalancing is not free. Every trade pays a spread, a commission, or a market impact. The simulation models a proportional cost $c_t$ per unit of one-way turnover. If the current weights are $w$ and the target weights are $w^\star$, the turnover is

$$
u = \frac{1}{2}\sum_i\left|w_i^\star - w_i\right|.
$$

The cost is $c_t u$ times the portfolio value. The portfolio value after the trade is reduced by that amount.

The figure below shows the annualized log growth for rebalancing intervals of 1, 5, 21, 63, and 252 trading days, and for cost rates of 0, 5, 10, 25, and 50 basis points per unit of turnover. The no-cost strategy earns about 0.04 per year, with a Monte Carlo standard error of about 0.006 in the 50-seed average. The 50-basis-point daily strategy earns 0.0361, a drag of 0.0090 per year. The 50-basis-point monthly strategy earns 0.0435, a drag of 0.0019. The 50-basis-point annual strategy earns 0.0408, a drag of 0.0005.

![Transaction costs and rebalancing frequency](../results/fig_transaction_costs.png)

The cost drag is largest for frequent rebalancing because the turnover is largest. The gross premium is fixed by the volatility and the correlation. The net premium is the gross premium minus the cost. There is an optimal rebalancing frequency for each cost level. At 50 basis points, the monthly strategy is the best in this simulation, with the quarterly strategy close behind. At 10 basis points, the monthly strategy is also the best, and the five-day strategy is close. At zero cost, frequent rebalancing captures the full premium.

The cost is the financial analogue of Landauer erasure. The demon must pay $kT\ln 2$ to forget one bit. The investor must pay the spread to reset the weights. The gross harvesting premium must exceed the cost for the strategy to be worth running. If the cost is too high, the ratchet does not turn.

The model is deliberately simple. It ignores taxes, market impact, borrowing costs, and the fact that real asset returns are not geometric Brownian motions. The point is not to recommend a trading strategy. The point is to show that the harvesting premium is a real but finite quantity, and that it has a cost.

### 4.8 The correspondence and its limits

The table below summarizes the correspondence between the three systems.

| Concept | Szilard engine | Flashing ratchet | Rebalanced portfolio |
|---|---|---|---|
| Measured state | which side | which well | relative prices |
| Memory | one bit | potential phase | target weights |
| Feedback | piston placement | flashing | rebalancing trade |
| Directed output | work $kT\ln 2$ | net current | excess growth |
| Cost | erasure $kT\ln 2$ | switching energy | transaction costs |
| Equilibrium control | no measurement, no work | static potential, zero current | buy and hold, no premium |
| No-free-lunch limit | net zero cyclic | zero static current | zero arithmetic mean |

The shared structure is measurement, memory, feedback, and a cost. Each system rectifies fluctuations into a directed output. Each system requires a source of free energy or information. None of them violates the second law.

The analogy has limits. A portfolio is not a physical engine. The "temperature" is a variance parameter, not a thermal bath. The "work" is log growth, not mechanical work. The "potential" is a target weight, not an energy landscape. The mapping is a way to organize the intuition, not a derivation. The derivation is Jensen's inequality in discrete time and Ito's lemma in continuous time.

The most important limit is the one in Section 4.6. Volatility harvesting is not a free lunch. It is a relative premium. If the assets have zero arithmetic mean, the portfolio has zero arithmetic mean and negative expected log growth. The premium can make the portfolio lose less than its components, but it cannot make it win. For constant-weight rebalancing, positive expected log growth requires either positive expected log growth in the assets or a positive excess growth term from dispersion. The excess growth term is bounded by the variances and vanishes when the assets are identical. A separate mechanism, mean reversion, can also produce positive expected returns, but it relies on predictability that the constant-weight model does not assume.

That last caveat matters. A contrarian strategy that buys after price declines and sells after price increases can earn a positive expected return even when the unconditional arithmetic mean is zero, provided the returns are negatively autocorrelated. That is a mean-reversion premium, not a volatility-harvesting premium. The two are often conflated in the popular literature. The math in this report is about the constant-weight rebalancing premium, which does not require predictability. It requires dispersion. The mean-reversion premium is a separate effect, and it is not guaranteed to exist.

## 5. Conclusion

Maxwell's demon is a thought experiment about a being who sorts molecules and appears to defeat the second law. The resolution is that the demon must process information. Measurement can be reversible, but erasure costs at least $kT\ln 2$ per bit. The demon's memory is a physical system, and the entropy it stores is part of the accounting. A cyclic demon extracts $kT\ln 2$ per cycle and pays $kT\ln 2$ to erase the bit. The net work is zero. The second law survives.

The Szilard engine is the minimal information engine. One particle, one partition, one measurement, one bit. The isothermal expansion extracts $kT\ln 2$. The simulation in this report reproduces that value once the finite stiffness of the piston wall is corrected. The measured soft-wall work is 0.6372, the exact soft-wall value is 0.6359, and the corrected hard-wall estimate is 0.6945, against the exact 0.6931. The full cycle, including erasure, nets to zero. The noisy-measurement case shows how a partial expansion saturates the information bound, which is a reminder that the bound is about the protocol, not just the measurement.

The flashing ratchet is the mechanical version of the same idea. A static potential has zero current. A symmetric potential has zero current even when it is flashed. An asymmetric potential that is flashed has a current of 0.2857 periods per unit time at the optimal period, against 0.0128 for the symmetric control and 0.0025 for the static control. The ratchet rectifies fluctuations into directed motion, and it pays for the rectification with the flashing energy.

Volatility harvesting is the financial version. A rebalanced portfolio's log return is at least the weighted average of its assets' log returns, by Jensen's inequality. The gap is the rebalancing premium. In continuous time, the premium is the excess growth rate

$$
\gamma_p = \frac{1}{2}\left(\sum_i w_i\sigma_i^2 - \sigma_p^2\right),
$$

which is nonnegative and equals $0.04$ per year for two equal-weight assets with $\sigma=0.4$ and zero correlation. The simulation recovers 0.3781 over ten years against a theoretical 0.40. The exact two-asset round trip grows 56.25 percent while both assets end flat. The zero-arithmetic-drift control loses money, as it must. The premium is relative, not absolute. It is a diversification return, not a free lunch.

The common thread is Jensen's inequality. The logarithm is concave, so the log of an average is greater than the average of the logs. The Szilard engine exploits the logarithm in the free energy. The ratchet exploits the asymmetry of the potential. The portfolio exploits the concavity of the log. In each case, the gain is bounded by the information or the free energy that is consumed. The demon is not a loophole. The ratchet is not a perpetual motion machine. The portfolio is not a money pump. They are all bookkeeping devices that show where the entropy or the return comes from.

## References

Bennett, C. H. (1982). The thermodynamics of computation, a review. *International Journal of Theoretical Physics*, 21, 905-940.

Bérut, A., Arakelyan, A., Petrosyan, A., Ciliberto, S., Dillenschneider, R., and Lutz, E. (2012). Experimental verification of Landauer's principle linking information and thermodynamics. *Nature*, 483, 187-189.

Bouchey, P., Nemtchinov, V., Paulsen, A., and Stein, D. (2012). Volatility harvesting: why does diversifying and rebalancing create portfolio growth? *Journal of Wealth Management*, 15(2), 26-35.

Cover, T. M., and Thomas, J. A. (2006). *Elements of Information Theory*. Wiley.

Dash, J. W. (2016). *Quantitative Finance and Risk Management: A Physicist's Approach*. World Scientific.

Fernholz, E. R. (2002). *Stochastic Portfolio Theory*. Springer.

Feynman, R. P., Leighton, R. B., and Sands, M. (1963). *The Feynman Lectures on Physics*, Volume I, Chapter 46. Addison-Wesley.

Jun, Y., Gavrilov, M., and Bechhoefer, J. (2014). High-precision test of Landauer's principle in a feedback trap. *Physical Review Letters*, 113, 190601.

Koski, J. V., Maisi, V. F., Sagawa, T., and Pekola, J. P. (2014). Experimental observation of the role of mutual information in the nonequilibrium dynamics of a Maxwell demon. *Physical Review Letters*, 113, 030601.

Landauer, R. (1961). Irreversibility and heat generation in the computing process. *IBM Journal of Research and Development*, 5(3), 183-191.

Leff, H. S., and Rex, A. F. (1990). *Maxwell's Demon: Entropy, Information, Computing*. Princeton University Press.

Luenberger, D. G. (2014). *Investment Science*, second edition. Oxford University Press.

Parrondo, J. M. R., and De Cisneros, B. J. (2002). Energetics of Brownian motors: a review. *Applied Physics A*, 75, 179-191.

Reimann, P. (2002). Brownian motors: noisy transport far from equilibrium. *Physics Reports*, 361, 57-265.

Sagawa, T., and Ueda, M. (2008). Second law of thermodynamics with discrete quantum feedback control. *Physical Review Letters*, 100, 080403.

Sagawa, T., and Ueda, M. (2010). Generalized Jarzynski equality under nonequilibrium feedback control. *Physical Review Letters*, 104, 090602.

Szilard, L. (1929). On the decrease of entropy in a thermodynamic system by the intervention of intelligent beings. *Zeitschrift für Physik*, 53, 840-856.

Toyabe, S., Sagawa, T., Ueda, M., Muneyuki, E., and Sano, M. (2010). Experimental demonstration of information-to-energy conversion and validation of the generalized Jarzynski equality. *Nature Physics*, 6, 988-992.

Ziemann, V. (2021). *Physics and Finance*. Springer.

## Appendix A: Reproducibility

The project runs on Python 3.12 with NumPy and Matplotlib. The development dependencies are pytest, black, and flake8. To reproduce the results:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m maxwell_ec all --output results
```

The full run takes about two minutes on the machine used for this report. The figures are written to `results/`, and the numerical summary is written to `results/summary.json`.

The tests are:

```bash
.venv/bin/python -m pytest
```

The formatting and lint checks are:

```bash
.venv/bin/python -m black --check .
.venv/bin/python -m flake8 .
```

The code is organized as follows:

| Module | Job |
|---|---|
| `maxwell_ec/constants.py` | Physical constants and shared defaults |
| `maxwell_ec/information.py` | Information measures and the noisy protocol |
| `maxwell_ec/entropy_audit.py` | Ideal-cycle entropy accounting |
| `maxwell_ec/szilard.py` | Szilard work and cycle simulation |
| `maxwell_ec/szilard_sim.py` | Langevin piston simulation |
| `maxwell_ec/ratchet.py` | Flashing ratchet simulation |
| `maxwell_ec/portfolio.py` | Synthetic markets and rebalancing |
| `maxwell_ec/analytics.py` | Variance, excess growth, and costs |
| `maxwell_ec/experiments.py` | Experiment orchestration |
| `maxwell_ec/figure_style.py` | Shared Matplotlib style |
| `maxwell_ec/figures_szilard.py` | Szilard figures |
| `maxwell_ec/figures_ratchet.py` | Ratchet figures |
| `maxwell_ec/figures_portfolio.py` | Portfolio path and drift figures |
| `maxwell_ec/figures_growth.py` | Premium and cost figures |
| `maxwell_ec/cli.py` | Command line interface |

The test suite is the specification. Each test is named after the behaviour it checks. The invariant tests cover the ideal work, the entropy sum, the nonnegativity of the excess growth, the zero-current controls, the round-trip example, and the cost drag. The simulation tests cover the soft-wall free energy and the ratchet current.

## Appendix B: Notation

| Symbol | Meaning |
|---|---|
| $k_B$ | Boltzmann constant |
| $T$ | Temperature |
| $kT$ | Thermal energy |
| $S$ | Entropy |
| $I(X;Y)$ | Mutual information between $X$ and $Y$ |
| $h(e)$ | Binary entropy in bits |
| $V$ | Volume |
| $L$ | Box length |
| $\gamma$ | Friction coefficient in the Langevin model |
| $\kappa$ | Wall stiffness |
| $c$ | Soft-wall length offset |
| $W$ | Work |
| $Q$ | Heat |
| $S_i$ | Asset price |
| $\mu_i$ | Arithmetic drift of asset $i$ |
| $\sigma_i$ | Volatility of asset $i$ |
| $\rho_{ij}$ | Correlation between assets $i$ and $j$ |
| $w_i$ | Portfolio weight |
| $g_i$ | Log growth rate of asset $i$ |
| $g_p$ | Log growth rate of the portfolio |
| $\gamma_p$ | Excess growth rate of the portfolio |
| $u$ | One-way portfolio turnover |
| $c_t$ | Transaction cost per unit of turnover |
