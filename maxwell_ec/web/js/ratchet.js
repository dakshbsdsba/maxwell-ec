"use strict";

const RatchetLab = (() => {
  const state = {
    data: null,
    frame: 0,
    running: true,
    speed: 1,
    fetching: false,
  };

  let els = {};

  function cache() {
    els = {
      canvas: UI.$("#ratchet-canvas"),
      state: UI.$("#ratchet-state"),
      badge: UI.$("#ratchet-badge"),
      run: UI.$("#ratchet-run"),
      reset: UI.$("#ratchet-reset"),
      asymmetry: UI.$("#asymmetry"),
      asymmetryValue: UI.$("#asym-value"),
      barrier: UI.$("#barrier"),
      barrierValue: UI.$("#barrier-value"),
      period: UI.$("#period"),
      periodValue: UI.$("#period-value"),
      duty: UI.$("#duty"),
      dutyValue: UI.$("#duty-value"),
      kt: UI.$("#ratchet-kt"),
      ktValue: UI.$("#ratchet-kt-value"),
      speed: UI.$("#ratchet-speed"),
      speedValue: UI.$("#ratchet-speed-value"),
      asymCurrent: UI.$("#ratchet-asym"),
      symCurrent: UI.$("#ratchet-sym"),
      ratio: UI.$("#ratchet-ratio"),
      time: UI.$("#ratchet-time"),
    };
  }

  function params() {
    return {
      asymmetry: Number(els.asymmetry.value) / 100,
      barrier: Number(els.barrier.value) / 100,
      period: Number(els.period.value) / 100,
      duty: Number(els.duty.value) / 100,
      kt: Number(els.kt.value) / 100,
    };
  }

  function syncLabels() {
    const p = params();
    state.speed = Number(els.speed.value) / 100;
    els.asymmetryValue.textContent = p.asymmetry.toFixed(2);
    els.barrierValue.textContent = `${p.barrier.toFixed(1)} kT`;
    els.periodValue.textContent = p.period.toFixed(2);
    els.dutyValue.textContent = `${Math.round(p.duty * 100)}%`;
    els.ktValue.textContent = `${p.kt.toFixed(2)} kT`;
    els.speedValue.textContent = `${state.speed.toFixed(2)}×`;
  }

  async function load() {
    if (state.fetching) return;
    state.fetching = true;
    const p = params();
    els.badge.textContent = "computing";
    try {
      const data = await UI.json(
        `/api/ratchet?asymmetry=${p.asymmetry}&barrier=${p.barrier}` +
          `&period=${p.period}&duty=${p.duty}&kt=${p.kt}&particles=90&cycles=8&seed=5`
      );
      state.data = data;
      state.frame = 0;
      els.badge.textContent = "running";
      paintReadout();
    } catch (error) {
      els.badge.textContent = "error";
      els.state.textContent = `Python error: ${error.message}`;
    } finally {
      state.fetching = false;
    }
  }

  function paintReadout() {
    if (!state.data) return;
    const current = state.data.current;
    els.asymCurrent.textContent = current.asymmetric.toFixed(4);
    els.symCurrent.textContent = current.symmetric.toFixed(4);
    const magnitude = Math.abs(current.symmetric);
    els.ratio.textContent =
      magnitude < 1e-5 ? "∞" : `${(current.asymmetric / magnitude).toFixed(1)}×`;
  }

  function drawPotential(ctx, width, top, height) {
    const { grid, asymmetric, symmetric } = state.data.potential;
    const values = [...asymmetric, ...symmetric];
    const low = Math.min(...values);
    const high = Math.max(...values);
    const span = high - low || 1;
    const left = 18;
    const plotW = width - left * 2;
    const y = (value) => top + height - ((value - low) / span) * height;

    ctx.strokeStyle = "#182642";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(left, top + height);
    ctx.lineTo(left + plotW, top + height);
    ctx.stroke();

    const path = (series, color, lineWidth, dash) => {
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = lineWidth;
      ctx.setLineDash(dash);
      ctx.beginPath();
      series.forEach((value, index) => {
        const x = left + (grid[index] / 3) * plotW;
        if (index === 0) ctx.moveTo(x, y(value));
        else ctx.lineTo(x, y(value));
      });
      ctx.stroke();
      ctx.restore();
    };

    const on = state.data.frames.on[Math.floor(state.frame) % state.data.frames.on.length];
    const alpha = on ? 0.95 : 0.32;
    path(symmetric, `rgba(251, 113, 133, ${alpha * 0.7})`, 1.3, [4, 4]);
    path(asymmetric, `rgba(52, 211, 153, ${alpha})`, 2.0, []);
    ctx.fillStyle = on ? UI.colors.emerald : UI.colors.dim;
    ctx.font = "10px ui-monospace, monospace";
    ctx.textAlign = "left";
    ctx.fillText(on ? "potential ON" : "potential OFF", left, top - 8);
    ctx.textAlign = "right";
    ctx.fillStyle = UI.colors.dim;
    ctx.fillText("V(x) over three periods", left + plotW, top - 8);
  }

  function drawParticles(ctx, width, laneTop, laneHeight) {
    const frames = state.data.frames;
    const index = Math.floor(state.frame) % frames.asymmetric.length;
    const left = 18;
    const plotW = width - left * 2;
    const draw = (positions, color, radius) => {
      positions.forEach((position, particle) => {
        const period = particle % 3;
        const x = left + ((period + position) / 3) * plotW;
        const jitter = (((particle * 37) % 100) / 100 - 0.5) * laneHeight * 0.7;
        const y = laneTop + laneHeight / 2 + jitter;
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fill();
      });
    };
    draw(frames.symmetric[index], "rgba(251, 113, 133, 0.5)", 1.8);
    draw(frames.asymmetric[index], "rgba(52, 211, 153, 0.85)", 2.1);

    ctx.strokeStyle = "#182642";
    ctx.lineWidth = 1;
    for (let period = 0; period <= 3; period += 1) {
      const x = left + (period / 3) * plotW;
      ctx.beginPath();
      ctx.moveTo(x, laneTop - 6);
      ctx.lineTo(x, laneTop + laneHeight);
      ctx.stroke();
    }
  }

  function draw() {
    const { ctx, width, height } = UI.canvas(els.canvas);
    ctx.clearRect(0, 0, width, height);
    if (!state.data) return;
    drawPotential(ctx, width, 34, height * 0.42);
    drawParticles(ctx, width, height * 0.62, height * 0.3);
    const index = Math.floor(state.frame) % state.data.frames.asymmetric.length;
    const on = state.data.frames.on[index];
    els.state.textContent = on ? "Potential on. Particles slide downhill." : "Potential off. Particles diffuse freely.";
    const duration = state.data.config.duration;
    els.time.textContent = ((index / state.data.frames.asymmetric.length) * duration).toFixed(2);
  }

  let previous = 0;
  function frame(timestamp) {
    const dt = Math.min(0.05, (timestamp - previous) / 1000 || 0);
    previous = timestamp;
    if (state.running && state.data) {
      const count = state.data.frames.asymmetric.length;
      state.frame = (state.frame + dt * 32 * state.speed) % count;
    }
    draw();
    window.requestAnimationFrame(frame);
  }

  function bind() {
    els.run.addEventListener("click", () => {
      state.running = !state.running;
      els.run.textContent = state.running ? "Pause" : "Resume";
    });
    els.reset.addEventListener("click", () => {
      state.frame = 0;
    });
    [els.asymmetry, els.barrier, els.period, els.duty, els.kt].forEach((input) => {
      input.addEventListener("input", () => {
        syncLabels();
        schedule();
      });
    });
    els.speed.addEventListener("input", syncLabels);
  }

  const schedule = UI.debounce(load, 260);

  function init() {
    cache();
    syncLabels();
    bind();
    load();
    window.requestAnimationFrame(frame);
  }

  return { init };
})();
