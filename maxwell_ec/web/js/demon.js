"use strict";

const DemonLab = (() => {
  const state = {
    data: null,
    frame: 0,
    running: true,
    ended: false,
    speed: 1,
    demon: 1,
    seed: 1,
    fetching: false,
    pending: false,
  };

  let els = {};

  function cache() {
    els = {
      canvas: UI.$("#demon-canvas"),
      state: UI.$("#demon-state"),
      badge: UI.$("#demon-badge"),
      run: UI.$("#demon-run"),
      reset: UI.$("#demon-reset"),
      door: UI.$("#demon-door"),
      doorValue: UI.$("#demon-door-value"),
      threshold: UI.$("#demon-threshold"),
      thresholdValue: UI.$("#demon-threshold-value"),
      speed: UI.$("#demon-speed"),
      speedValue: UI.$("#demon-speed-value"),
      left: UI.$("#demon-left"),
      right: UI.$("#demon-right"),
      gap: UI.$("#demon-gap"),
      fast: UI.$("#demon-fast"),
      actions: UI.$("#demon-actions"),
      erasure: UI.$("#demon-erasure"),
      time: UI.$("#demon-time"),
    };
  }

  function params() {
    return {
      door: Number(els.door.value) / 100,
      threshold: Number(els.threshold.value) / 100,
      demon: state.demon,
      speed: Number(els.speed.value) / 100,
    };
  }

  function syncLabels() {
    const p = params();
    state.speed = p.speed;
    els.doorValue.textContent = `${Math.round(p.door * 100)}%`;
    els.thresholdValue.textContent = `${p.threshold.toFixed(2)}× median`;
    els.speedValue.textContent = `${p.speed.toFixed(2)}×`;
  }

  async function load() {
    if (state.fetching) {
      state.pending = true;
      return;
    }
    state.fetching = true;
    const p = params();
    els.badge.textContent = "computing";
    try {
      const data = await UI.json(
        `/api/demon?door=${p.door}&threshold=${p.threshold}` +
          `&demon=${p.demon}&steps=8000&particles=140&seed=${state.seed}`
      );
      state.data = data;
      state.frame = 0;
      state.running = true;
      state.ended = false;
      els.run.textContent = "Pause";
      els.badge.textContent = "recorded run";
      paint();
    } catch (error) {
      els.badge.textContent = "error";
      els.state.textContent = `Python error: ${error.message}`;
    } finally {
      state.fetching = false;
      if (state.pending) {
        state.pending = false;
        load();
      }
    }
  }

  function paint() {
    if (!state.data) return;
    const index = Math.min(
      state.data.frames.length - 1,
      Math.floor(state.frame)
    );
    const frame = state.data.frames[index];
    const left = state.data.temperatures.left[index];
    const right = state.data.temperatures.right[index];
    let fastRight = 0;
    let rightCount = 0;
    frame.forEach((point, particle) => {
      if (point[0] < 0.5) return;
      rightCount += 1;
      if (state.data.fast[particle]) fastRight += 1;
    });
    els.left.textContent = left.toFixed(2);
    els.right.textContent = right.toFixed(2);
    els.gap.textContent = (right - left).toFixed(2);
    els.fast.textContent = rightCount
      ? `${Math.round((fastRight / rightCount) * 100)}%`
      : "0%";
    els.actions.textContent = String(state.data.metrics.actions);
    els.erasure.textContent = `${state.data.metrics.erasure_cost.toFixed(1)} kT`;
    els.time.textContent =
      `t ${((index / (state.data.frames.length - 1)) * state.data.metrics.duration).toFixed(1)}`;
  }

  function draw() {
    const { ctx, width, height } = UI.canvas(els.canvas);
    ctx.clearRect(0, 0, width, height);
    if (!state.data) return;
    const margin = 28;
    const left = margin;
    const top = margin;
    const boxW = width - margin * 2;
    const boxH = height - margin * 2;
    const index = Math.min(
      state.data.frames.length - 1,
      Math.floor(state.frame)
    );
    const frame = state.data.frames[index];
    const door = state.data.config.door;

    ctx.fillStyle = "rgba(15, 23, 42, 0.55)";
    ctx.fillRect(left, top, boxW, boxH);
    ctx.strokeStyle = "#243352";
    ctx.lineWidth = 1.4;
    ctx.strokeRect(left, top, boxW, boxH);

    const wallX = left + boxW / 2;
    const gapTop = top + (0.5 - door / 2) * boxH;
    const gapBottom = top + (0.5 + door / 2) * boxH;
    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(wallX, top);
    ctx.lineTo(wallX, gapTop);
    ctx.moveTo(wallX, gapBottom);
    ctx.lineTo(wallX, top + boxH);
    ctx.stroke();

    ctx.fillStyle = "rgba(251, 191, 36, 0.10)";
    ctx.fillRect(wallX - 4, gapTop, 8, gapBottom - gapTop);

    frame.forEach((point, particle) => {
      const color = state.data.fast[particle] ? "#fbbf24" : "#60a5fa";
      ctx.fillStyle = color;
      ctx.globalAlpha = 0.9;
      ctx.beginPath();
      ctx.arc(left + point[0] * boxW, top + point[1] * boxH, 2.3, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.globalAlpha = 1;

    const leftT = state.data.temperatures.left[index];
    const rightT = state.data.temperatures.right[index];
    ctx.font = "11px ui-monospace, monospace";
    ctx.textAlign = "left";
    ctx.fillStyle = "#93a4bd";
    ctx.fillText(`T ${leftT.toFixed(2)}`, left + 8, top + 18);
    ctx.textAlign = "right";
    ctx.fillText(`T ${rightT.toFixed(2)}`, left + boxW - 8, top + 18);

    if (state.demon === 1) {
      ctx.textAlign = "center";
      ctx.fillStyle = "#fbbf24";
      ctx.font = "9px ui-monospace, monospace";
      ctx.fillText("DEMON", wallX, top - 8);
    }
  }

  let previous = 0;
  function frame(timestamp) {
    const dt = Math.min(0.05, (timestamp - previous) / 1000 || 0);
    previous = timestamp;
    if (state.running && state.data) {
      state.frame += dt * 26 * state.speed;
      if (state.frame >= state.data.frames.length - 1) {
        state.frame = state.data.frames.length - 1;
        state.running = false;
        state.ended = true;
        els.run.textContent = "Replay";
        els.badge.textContent = "run complete";
      }
    }
    paint();
    draw();
    window.requestAnimationFrame(frame);
  }

  function setDemon(value) {
    state.demon = Number(value);
    UI.$$("#demon-mode .segmented__btn").forEach((button) => {
      button.classList.toggle(
        "is-active",
        Number(button.dataset.demon) === state.demon
      );
    });
    els.state.textContent =
      state.demon === 1
        ? "Demon on. Sorting fast particles to the right."
        : "Demon off. The gas is left alone and returns to equilibrium.";
    load();
  }

  function bind() {
    els.run.addEventListener("click", () => {
      if (state.ended) {
        state.frame = 0;
        state.running = true;
        state.ended = false;
        els.run.textContent = "Pause";
        els.badge.textContent = "recorded run";
        return;
      }
      state.running = !state.running;
      els.run.textContent = state.running ? "Pause" : "Resume";
    });
    els.reset.addEventListener("click", () => {
      state.seed += 1;
      load();
    });
    UI.$$("#demon-mode .segmented__btn").forEach((button) => {
      button.addEventListener("click", () => setDemon(button.dataset.demon));
    });
    [els.door, els.threshold].forEach((input) => {
      input.addEventListener("input", () => {
        syncLabels();
        schedule();
      });
    });
    els.speed.addEventListener("input", syncLabels);
  }

  const schedule = UI.debounce(load, 240);

  function init() {
    cache();
    syncLabels();
    bind();
    load();
    window.requestAnimationFrame(frame);
  }

  return { init };
})();
