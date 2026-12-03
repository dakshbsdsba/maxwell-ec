"use strict";

const SzilardLab = (() => {
  const DURATIONS = [0.5, 0.35, 0.22, 0.95, 0.35];
  const state = {
    batch: null,
    queue: null,
    fetching: false,
    index: 0,
    phase: 0,
    phaseTime: 0,
    running: true,
    speed: 1,
    error: 0,
    kT: 1,
    fraction: 1,
    ledger: { gross: 0, erase: 0, cycles: 0 },
    particle: { position: 0.5, velocity: 0.18 },
    trail: [],
    last: null,
    nextSeed: 11,
    clock: 0,
  };

  let els = {};

  function cache() {
    els = {
      canvas: UI.$("#szilard-canvas"),
      phase: UI.$("#szilard-phase"),
      run: UI.$("#szilard-run"),
      reset: UI.$("#szilard-reset"),
      error: UI.$("#error-rate"),
      errorValue: UI.$("#err-value"),
      kt: UI.$("#kt"),
      ktValue: UI.$("#kt-value"),
      speed: UI.$("#szilard-speed"),
      speedValue: UI.$("#speed-value"),
      cycles: UI.$("#szilard-cycles"),
      gross: UI.$("#ledger-gross"),
      erase: UI.$("#ledger-erase"),
      net: UI.$("#ledger-net"),
      avg: UI.$("#ledger-avg"),
      splitGross: UI.$("#split-gross"),
      splitErase: UI.$("#split-erase"),
      info: UI.$("#sz-info"),
      fractionOut: UI.$("#sz-x"),
      expectedGross: UI.$("#sz-gross"),
      expectedNet: UI.$("#sz-net"),
    };
  }

  function syncLabels() {
    state.error = Number(els.error.value) / 100;
    state.kT = Number(els.kt.value) / 100;
    state.speed = Number(els.speed.value) / 100;
    els.errorValue.textContent = `${Math.round(state.error * 100)}%`;
    els.ktValue.textContent = state.kT.toFixed(2);
    els.speedValue.textContent = `${state.speed.toFixed(2)}×`;
  }

  async function load(resetLedger = true) {
    if (state.fetching) return;
    state.fetching = true;
    try {
      const data = await UI.json(
        `/api/szilard?error=${state.error}&kt=${state.kT}&cycles=120&seed=${state.nextSeed}`
      );
      state.nextSeed += 1;
      state.batch = data;
      state.index = 0;
      state.phase = 0;
      state.phaseTime = 0;
      state.fraction = data.summary.fraction;
      if (resetLedger) state.ledger = { gross: 0, erase: 0, cycles: 0 };
      paintExpected(data.summary);
      paintLedger();
      els.phase.textContent = "Particle equilibrates in the full box.";
    } catch (error) {
      els.phase.textContent = `Python error: ${error.message}`;
    } finally {
      state.fetching = false;
    }
  }

  async function prefetch() {
    if (state.fetching || state.queue) return;
    state.fetching = true;
    try {
      state.queue = await UI.json(
        `/api/szilard?error=${state.error}&kt=${state.kT}&cycles=120&seed=${state.nextSeed}`
      );
      state.nextSeed += 1;
    } catch (error) {
      state.queue = null;
    } finally {
      state.fetching = false;
    }
  }

  function paintExpected(summary) {
    els.info.textContent = `${summary.information_bits.toFixed(3)} bit`;
    els.fractionOut.textContent = `${Math.round(summary.fraction * 100)}%`;
    els.expectedGross.textContent = `${summary.expected_gross.toFixed(3)} kT`;
    els.expectedNet.textContent = `${summary.expected_net.toFixed(3)} kT`;
    if (typeof MathPanel !== "undefined") MathPanel.setSzilard(summary);
  }

  function paintLedger() {
    const { gross, erase, cycles } = state.ledger;
    const net = gross - erase;
    els.cycles.textContent = `${cycles} ${cycles === 1 ? "cycle" : "cycles"}`;
    els.gross.textContent = gross.toFixed(3);
    els.erase.textContent = erase.toFixed(3);
    els.net.textContent = net.toFixed(3);
    els.net.style.color = net >= 0 ? "var(--emerald)" : "var(--rose)";
    els.avg.textContent = cycles ? (net / cycles).toFixed(3) : "0.000";
    const scale = Math.max(Math.abs(gross), Math.abs(erase), 1e-6);
    els.splitGross.style.width = `${(Math.max(gross, 0) / scale) * 50}%`;
    els.splitErase.style.width = `${(Math.max(erase, 0) / scale) * 50}%`;
  }

  function currentCycle() {
    return state.batch ? state.batch.cycles[state.index] : null;
  }

  function advance(dt) {
    if (!state.batch) return;
    state.phaseTime += dt * state.speed;
    if (state.phaseTime < DURATIONS[state.phase]) return;
    state.phaseTime = 0;
    state.phase += 1;
    if (state.phase < DURATIONS.length) return;
    state.phase = 0;
    const cycle = currentCycle();
    if (cycle) {
      state.ledger.gross += cycle.work;
      state.ledger.erase += cycle.erase;
      state.ledger.cycles += 1;
      paintLedger();
    }
    state.index += 1;
    if (state.index >= state.batch.cycles.length) {
      if (state.queue) {
        state.batch = state.queue;
        state.queue = null;
        state.index = 0;
      } else {
        state.batch = null;
        state.index = 0;
        state.phase = 0;
      }
    }
    state.particle.position = 0.08 + Math.random() * 0.84;
    state.particle.velocity = (Math.random() < 0.5 ? -1 : 1) * (0.12 + Math.random() * 0.2);
    if (state.batch && state.index > state.batch.cycles.length - 12) prefetch();
  }

  function particleBounds() {
    const cycle = currentCycle();
    if (!cycle || state.phase < 2) return [0.03, 0.97];
    const partition = partitionFraction();
    if (cycle.actual === 0) return [0.03, Math.max(0.06, partition - 0.03)];
    return [Math.min(0.94, partition + 0.03), 0.97];
  }

  function partitionFraction() {
    const cycle = currentCycle();
    if (!cycle) return 0.5;
    if (state.phase < 2) return 0.5;
    if (state.phase === 2) return 0.5;
    const target = state.fraction;
    const progress = UI.clamp(state.phaseTime / DURATIONS[3], 0, 1);
    const eased = 1 - (1 - progress) ** 3;
    if (cycle.measured === 0) return 0.5 + 0.5 * target * eased;
    return 0.5 - 0.5 * target * eased;
  }

  function stepParticle(dt) {
    const [low, high] = particleBounds();
    state.particle.position += state.particle.velocity * dt;
    if (state.particle.position < low) {
      state.particle.position = low;
      state.particle.velocity = Math.abs(state.particle.velocity);
    }
    if (state.particle.position > high) {
      state.particle.position = high;
      state.particle.velocity = -Math.abs(state.particle.velocity);
    }
    state.trail.push(state.particle.position);
    if (state.trail.length > 14) state.trail.shift();
  }

  function roundRect(ctx, x, y, width, height, radius) {
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.arcTo(x + width, y, x + width, y + height, radius);
    ctx.arcTo(x + width, y + height, x, y + height, radius);
    ctx.arcTo(x, y + height, x, y, radius);
    ctx.arcTo(x, y, x + width, y, radius);
    ctx.closePath();
  }

  function draw() {
    const { ctx, width, height } = UI.canvas(els.canvas);
    ctx.clearRect(0, 0, width, height);
    const x0 = 44;
    const x1 = width - 44;
    const y0 = height * 0.3;
    const y1 = height * 0.8;
    const boxW = x1 - x0;
    const boxH = y1 - y0;
    const cycle = currentCycle();

    ctx.fillStyle = "rgba(15, 23, 42, 0.55)";
    roundRect(ctx, x0, y0, boxW, boxH, 10);
    ctx.fill();
    ctx.strokeStyle = "#243352";
    ctx.lineWidth = 1.4;
    ctx.stroke();

    if (cycle && state.phase >= 1) {
      const measuredLeft = cycle.measured === 0;
      const tintX = measuredLeft ? x0 : x0 + boxW / 2;
      ctx.fillStyle = "rgba(52, 211, 153, 0.05)";
      ctx.fillRect(tintX, y0 + 1, boxW / 2, boxH - 2);
    }

    if (cycle && state.phase >= 2) {
      const px = x0 + partitionFraction() * boxW;
      const gradient = ctx.createLinearGradient(px - 3, 0, px + 3, 0);
      gradient.addColorStop(0, "rgba(100, 116, 139, 0)");
      gradient.addColorStop(0.5, "rgba(148, 163, 184, 0.95)");
      gradient.addColorStop(1, "rgba(100, 116, 139, 0)");
      ctx.fillStyle = gradient;
      ctx.fillRect(px - 3, y0 + 6, 6, boxH - 12);
    }

    if (cycle && state.phase === 1) {
      ctx.strokeStyle = "rgba(251, 191, 36, 0.7)";
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(x0 + boxW / 2, y0 + 6);
      ctx.lineTo(x0 + boxW / 2, y1 - 6);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    state.trail.forEach((value, index) => {
      const alpha = (index / state.trail.length) * 0.18;
      ctx.fillStyle = `rgba(52, 211, 153, ${alpha})`;
      ctx.beginPath();
      ctx.arc(x0 + value * boxW, y0 + boxH / 2, 5, 0, Math.PI * 2);
      ctx.fill();
    });

    const particleX = x0 + state.particle.position * boxW;
    const particleY = y0 + boxH / 2 + Math.sin(state.clock * 2.4) * 6;
    const glow = ctx.createRadialGradient(particleX, particleY, 1, particleX, particleY, 18);
    glow.addColorStop(0, "rgba(52, 211, 153, 1)");
    glow.addColorStop(0.35, "rgba(52, 211, 153, 0.55)");
    glow.addColorStop(1, "rgba(52, 211, 153, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(particleX, particleY, 18, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#d1fae5";
    ctx.beginPath();
    ctx.arc(particleX, particleY, 5.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.font = "10px ui-monospace, monospace";
    ctx.textAlign = "left";
    ctx.fillStyle = UI.colors.dim;
    ctx.fillText(`cycle ${state.ledger.cycles + 1}`, x0, y0 - 14);
    if (cycle) {
      const correct = cycle.actual === cycle.measured;
      const side = (value) => (value === 0 ? "left" : "right");
      ctx.textAlign = "right";
      ctx.fillStyle = correct ? UI.colors.emerald : UI.colors.rose;
      ctx.fillText(
        `actual ${side(cycle.actual)} · measured ${side(cycle.measured)}${correct ? "" : " · WRONG"}`,
        x1,
        y0 - 14
      );
    }

    ctx.textAlign = "center";
    ctx.fillStyle = UI.colors.dim;
    ctx.fillText("volume V", x0 + boxW / 2, y1 + 18);

    if (state.phase === 4 && cycle) {
      ctx.fillStyle = "rgba(251, 113, 133, 0.9)";
      ctx.font = "11px ui-monospace, monospace";
      ctx.fillText(`memory erased  −${cycle.erase.toFixed(3)} kT`, x0 + boxW / 2, y0 - 34);
    }

    if (state.phase === 3 && cycle) {
      ctx.fillStyle = cycle.work >= 0 ? "rgba(52, 211, 153, 0.95)" : "rgba(251, 113, 133, 0.95)";
      ctx.font = "12px ui-monospace, monospace";
      const sign = cycle.work >= 0 ? "+" : "";
      ctx.fillText(`${sign}${cycle.work.toFixed(3)} kT`, x0 + boxW / 2, y0 - 34);
    }
  }

  function phaseCopy() {
    const cycle = currentCycle();
    if (!cycle) return "Waiting for the first batch from Python.";
    const side = (value) => (value === 0 ? "left" : "right");
    if (state.phase === 0) return "Particle equilibrates in the full box.";
    if (state.phase === 1) {
      return `Demon measures. Actual ${side(cycle.actual)}, measured ${side(cycle.measured)}.`;
    }
    if (state.phase === 2) return "Partition inserted at the midpoint.";
    if (state.phase === 3) {
      if (cycle.work >= 0) {
        return `Isothermal expansion, ${cycle.work.toFixed(3)} kT extracted.`;
      }
      return `Wrong guess. The piston compresses the particle, ${cycle.work.toFixed(3)} kT.`;
    }
    return `Memory erased. Landauer cost ${cycle.erase.toFixed(3)} kT.`;
  }

  let previous = 0;
  function frame(timestamp) {
    const dt = Math.min(0.05, (timestamp - previous) / 1000 || 0);
    previous = timestamp;
    state.clock += dt;
    if (!state.batch) {
      if (state.queue) {
        state.batch = state.queue;
        state.queue = null;
        state.index = 0;
      } else if (!state.fetching) {
        load(false);
      }
    }
    if (state.running) {
      advance(dt);
      stepParticle(dt);
    }
    els.phase.textContent = phaseCopy();
    draw();
    window.requestAnimationFrame(frame);
  }

  function bind() {
    els.run.addEventListener("click", () => {
      state.running = !state.running;
      els.run.textContent = state.running ? "Pause" : "Resume";
    });
    els.reset.addEventListener("click", () => {
      state.ledger = { gross: 0, erase: 0, cycles: 0 };
      paintLedger();
    });
    [els.error, els.kt].forEach((input) => {
      input.addEventListener("input", () => {
        syncLabels();
        schedule();
      });
    });
    els.speed.addEventListener("input", syncLabels);
  }

  const schedule = UI.debounce(() => load(true), 200);

  function init() {
    cache();
    syncLabels();
    bind();
    load(true);
    window.requestAnimationFrame(frame);
  }

  return { init, get summary() { return state.batch ? state.batch.summary : null; } };
})();
