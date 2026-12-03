const SPECS = {
  portfolio: [
    { key: "volatility", label: "Volatility", min: 0.05, max: 0.8, step: 0.01, fmt: (v) => v.toFixed(2) },
    { key: "correlation", label: "Correlation", min: -0.5, max: 0.9, step: 0.05, fmt: (v) => v.toFixed(2) },
    { key: "cost_bps", label: "Cost per turnover", min: 0, max: 100, step: 1, fmt: (v) => `${v.toFixed(0)} bp` },
    { key: "rebalance_days", label: "Rebalance interval", min: 1, max: 252, step: 1, fmt: (v) => `${v.toFixed(0)} d` },
    { key: "years", label: "Horizon", min: 1, max: 10, step: 1, fmt: (v) => `${v.toFixed(0)} y` },
    { key: "paths", label: "Monte Carlo paths", min: 100, max: 2000, step: 100, fmt: (v) => v.toFixed(0) },
  ],
  round_trip: [
    { key: "gain_pct", label: "Gain", min: 5, max: 300, step: 5, fmt: (v) => `${v.toFixed(0)}%` },
    { key: "loss_pct", label: "Loss", min: 5, max: 95, step: 5, fmt: (v) => `${v.toFixed(0)}%` },
    { key: "cost_bps", label: "Cost per turnover", min: 0, max: 100, step: 1, fmt: (v) => `${v.toFixed(0)} bp` },
    { key: "weight", label: "Initial weight, asset A", min: 0.05, max: 0.95, step: 0.05, fmt: (v) => v.toFixed(2) },
  ],
  szilard: [
    { key: "cycles", label: "Cycles", min: 50, max: 500, step: 10, fmt: (v) => v.toFixed(0) },
    { key: "stiffness", label: "Wall stiffness", min: 20, max: 1000, step: 10, fmt: (v) => v.toFixed(0) },
    { key: "kT", label: "Temperature kT", min: 0.2, max: 3.0, step: 0.1, fmt: (v) => v.toFixed(1) },
    { key: "steps", label: "Steps per cycle", min: 5000, max: 30000, step: 1000, fmt: (v) => v.toFixed(0) },
  ],
  ratchet: [
    { key: "period", label: "Flashing period", min: 0.02, max: 0.5, step: 0.01, fmt: (v) => v.toFixed(2) },
    { key: "barrier", label: "Barrier", min: 0.5, max: 4.0, step: 0.1, fmt: (v) => v.toFixed(1) },
    { key: "asymmetry", label: "Asymmetry", min: 0, max: 0.6, step: 0.05, fmt: (v) => v.toFixed(2) },
    { key: "particles", label: "Particles", min: 100, max: 1000, step: 100, fmt: (v) => v.toFixed(0) },
    { key: "cycles", label: "Cycles", min: 20, max: 100, step: 10, fmt: (v) => v.toFixed(0) },
    { key: "kT", label: "Temperature kT", min: 0.2, max: 3.0, step: 0.1, fmt: (v) => v.toFixed(1) },
  ],
};

const META = {
  portfolio: { eyebrow: "Experiment 01", note: "Zero log drift, two assets, constant-weight rebalancing." },
  round_trip: { eyebrow: "Experiment 02", note: "One gain and one loss, reversed between two assets." },
  szilard: { eyebrow: "Experiment 03", note: "A single particle, a moving soft wall, a finite-time protocol." },
  ratchet: { eyebrow: "Experiment 04", note: "A flashing asymmetric potential against a symmetric control." },
};

const COLORS = ["#8a8578", "#2d5a4e", "#b23a1f", "#1c1b18"];
const state = { experiment: "portfolio", params: {}, defaults: {}, lastResult: null };

function formatMetric(value) {
  const abs = Math.abs(value);
  if (abs >= 10) return value.toFixed(2);
  if (abs >= 1) return value.toFixed(3);
  return value.toFixed(4);
}

function renderTabs() {
  document.querySelectorAll(".tab").forEach((button) => {
    button.addEventListener("click", () => setExperiment(button.dataset.experiment));
  });
}

function setExperiment(name) {
  state.experiment = name;
  state.params = { ...state.defaults[name] };
  state.lastResult = null;
  document.querySelectorAll(".tab").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.experiment === name);
  });
  document.getElementById("stage-eyebrow").textContent = META[name].eyebrow;
  document.getElementById("stage-title").textContent = name === "round_trip" ? "Round trip" : name[0].toUpperCase() + name.slice(1);
  document.getElementById("stage-note").textContent = META[name].note;
  document.getElementById("metrics").innerHTML = "";
  document.getElementById("notes").textContent = "Set the parameters and run the simulation.";
  document.getElementById("status").textContent = "Ready.";
  document.getElementById("status").classList.remove("is-error");
  renderControls();
  clearCanvas();
}

function renderControls() {
  const host = document.getElementById("controls");
  host.innerHTML = "";
  for (const spec of SPECS[state.experiment]) {
    const row = document.createElement("div");
    row.className = "control";
    const value = state.params[spec.key];
    row.innerHTML = `
      <div class="control__head">
        <span class="control__label">${spec.label}</span>
        <span class="control__value" data-value="${spec.key}">${spec.fmt(value)}</span>
      </div>
      <input type="range" min="${spec.min}" max="${spec.max}" step="${spec.step}" value="${value}" data-key="${spec.key}">
    `;
    const input = row.querySelector("input");
    input.addEventListener("input", () => {
      const next = Number(input.value);
      state.params[spec.key] = next;
      row.querySelector("[data-value]").textContent = spec.fmt(next);
    });
    host.appendChild(row);
  }
}

async function run() {
  const button = document.getElementById("run");
  const status = document.getElementById("status");
  button.disabled = true;
  status.classList.remove("is-error");
  status.textContent = "Running...";
  const started = performance.now();
  try {
    const response = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ experiment: state.experiment, params: state.params }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) throw new Error(payload.error || "request failed");
    const elapsed = ((performance.now() - started) / 1000).toFixed(1);
    status.textContent = `Done in ${elapsed}s.`;
    renderResult(payload.result);
  } catch (error) {
    status.classList.add("is-error");
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

function renderResult(result) {
  state.lastResult = result;
  const metrics = document.getElementById("metrics");
  metrics.innerHTML = "";
  for (const metric of result.metrics) {
    const card = document.createElement("div");
    card.className = "metric";
    card.innerHTML = `
      <div class="metric__label">${metric.label}</div>
      <div class="metric__value">${formatMetric(metric.value)}</div>
      <div class="metric__unit">${metric.unit}</div>
    `;
    metrics.appendChild(card);
  }
  document.getElementById("notes").textContent = result.notes;
  drawChart(result.chart);
}

function setupCanvas() {
  const canvas = document.getElementById("chart");
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const width = rect.width || 900;
  const height = rect.height || 360;
  canvas.width = Math.round(width * dpr);
  canvas.height = Math.round(height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, width, height };
}

function clearCanvas() {
  const { ctx, width, height } = setupCanvas();
  ctx.clearRect(0, 0, width, height);
}

function bounds(values) {
  let min = Math.min(...values, 0);
  let max = Math.max(...values, 0);
  if (min === max) { min -= 1; max += 1; }
  const pad = (max - min) * 0.12;
  return { min: min - pad, max: max + pad };
}

function drawAxes(ctx, width, height, min, max) {
  const left = 48;
  const right = 16;
  const top = 18;
  const bottom = 40;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  ctx.font = "10px ui-monospace, monospace";
  ctx.fillStyle = "#6f6a60";
  ctx.strokeStyle = "#d8d0c0";
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i += 1) {
    const value = min + (max - min) * (i / 4);
    const y = top + plotH * (1 - i / 4);
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(width - right, y);
    ctx.stroke();
    ctx.fillText(value.toFixed(3), 4, y + 3);
  }
  return { left, right, top, bottom, plotW, plotH };
}

function drawBars(chart) {
  const { ctx, width, height } = setupCanvas();
  ctx.clearRect(0, 0, width, height);
  const { min, max } = bounds(chart.values);
  const { left, top, plotW, plotH } = drawAxes(ctx, width, height, min, max);
  const zeroY = top + plotH * (max / (max - min));
  ctx.strokeStyle = "#1c1b18";
  ctx.beginPath();
  ctx.moveTo(left, zeroY);
  ctx.lineTo(width - 16, zeroY);
  ctx.stroke();
  const slot = plotW / chart.values.length;
  const barW = Math.min(54, slot * 0.55);
  chart.values.forEach((value, index) => {
    const x = left + slot * index + (slot - barW) / 2;
    const y = top + plotH * ((max - value) / (max - min));
    ctx.fillStyle = COLORS[index % COLORS.length];
    ctx.fillRect(x, Math.min(y, zeroY), barW, Math.abs(zeroY - y));
    ctx.fillStyle = "#1c1b18";
    ctx.font = "10px ui-monospace, monospace";
    ctx.textAlign = "center";
    ctx.fillText(formatMetric(value), x + barW / 2, y - 5);
    ctx.fillStyle = "#6f6a60";
    ctx.font = "10px -apple-system, sans-serif";
    ctx.fillText(chart.labels[index], x + barW / 2, height - 18);
  });
  ctx.textAlign = "left";
}

function drawHistogram(chart) {
  const { ctx, width, height } = setupCanvas();
  ctx.clearRect(0, 0, width, height);
  const { min, max } = bounds(chart.bins);
  const { left, top, plotW, plotH } = drawAxes(ctx, width, height, min, max);
  const maxCount = Math.max(...chart.counts, 1);
  const binW = plotW / chart.counts.length;
  chart.counts.forEach((count, index) => {
    const h = (count / maxCount) * plotH * 0.9;
    ctx.fillStyle = "#b23a1f";
    ctx.fillRect(left + index * binW, top + plotH - h, Math.max(2, binW - 2), h);
  });
  const scaleX = (value) => left + ((value - min) / (max - min)) * plotW;
  chart.markers.forEach((marker, index) => {
    const x = scaleX(marker.value);
    ctx.strokeStyle = index === 0 ? "#2d5a4e" : "#1c1b18";
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(x, top);
    ctx.lineTo(x, top + plotH);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = index === 0 ? "#2d5a4e" : "#1c1b18";
    ctx.font = "10px ui-monospace, monospace";
    ctx.textAlign = "center";
    ctx.fillText(marker.label, x, top - 4);
  });
  ctx.textAlign = "left";
}

function drawLines(chart) {
  const { ctx, width, height } = setupCanvas();
  ctx.clearRect(0, 0, width, height);
  const all = chart.series.flatMap((series) => series.values);
  const { min, max } = bounds(all);
  const { left, top, plotW, plotH } = drawAxes(ctx, width, height, min, max);
  const xMin = chart.x[0];
  const xMax = chart.x[chart.x.length - 1];
  const scaleX = (value) => left + ((value - xMin) / (xMax - xMin)) * plotW;
  const scaleY = (value) => top + ((max - value) / (max - min)) * plotH;
  chart.series.forEach((series, seriesIndex) => {
    ctx.strokeStyle = COLORS[(seriesIndex + 2) % COLORS.length];
    ctx.fillStyle = ctx.strokeStyle;
    ctx.lineWidth = 2;
    ctx.beginPath();
    series.values.forEach((value, index) => {
      const x = scaleX(chart.x[index]);
      const y = scaleY(value);
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
    series.values.forEach((value, index) => {
      ctx.beginPath();
      ctx.arc(scaleX(chart.x[index]), scaleY(value), 3, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.font = "10px -apple-system, sans-serif";
    ctx.fillText(series.label, left + 8, top + 12 + seriesIndex * 14);
  });
}

function drawChart(chart) {
  if (!chart) return;
  if (chart.kind === "bars") drawBars(chart);
  else if (chart.kind === "histogram") drawHistogram(chart);
  else if (chart.kind === "lines") drawLines(chart);
}

async function init() {
  renderTabs();
  document.getElementById("run").addEventListener("click", run);
  try {
    const response = await fetch("/api/defaults");
    if (!response.ok) throw new Error("could not load defaults");
    state.defaults = await response.json();
    setExperiment("portfolio");
  } catch (error) {
    document.getElementById("status").textContent = error.message;
    document.getElementById("status").classList.add("is-error");
  }
}

let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    if (state.lastResult) drawChart(state.lastResult.chart);
  }, 120);
});

init();
