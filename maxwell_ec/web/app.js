const DEFAULTS = {
  classic: { capital: 10000, steps: 100, up: 100, down: 50, prob: 50, weight: 50, frequency: 1, fee: 0 },
  crypto: { capital: 10000, steps: 100, up: 40, down: 25, prob: 50, weight: 50, frequency: 1, fee: 0 },
  leveraged: { capital: 10000, steps: 100, up: 20, down: 15, prob: 50, weight: 50, frequency: 1, fee: 0 },
};

const state = {
  params: { ...DEFAULTS.classic },
  scale: "log",
  mode: "single",
  data: null,
  mc: null,
};

const els = {
  capital: document.getElementById("capital"),
  steps: document.getElementById("steps"),
  up: document.getElementById("up"),
  down: document.getElementById("down"),
  prob: document.getElementById("prob"),
  weight: document.getElementById("weight"),
  frequency: document.getElementById("frequency"),
  fee: document.getElementById("fee"),
  upValue: document.getElementById("up-value"),
  downValue: document.getElementById("down-value"),
  probValue: document.getElementById("prob-value"),
  weightValue: document.getElementById("weight-value"),
  feeValue: document.getElementById("fee-value"),
  mathArith: document.getElementById("math-arith"),
  mathAsset: document.getElementById("math-asset"),
  mathRebal: document.getElementById("math-rebal"),
  run: document.getElementById("run"),
  monteCarlo: document.getElementById("monte-carlo"),
  reset: document.getElementById("reset"),
  log: document.getElementById("log"),
  linear: document.getElementById("linear"),
  mode: document.getElementById("mode"),
  status: document.getElementById("status"),
  chart: document.getElementById("chart"),
  chartSub: document.getElementById("chart-sub"),
  metrics: document.getElementById("metrics"),
};

function clamp(value, low, high) {
  return Math.min(high, Math.max(low, value));
}

function readParams() {
  return {
    capital: clamp(Number(els.capital.value) || 10000, 100, 10000000),
    steps: clamp(Math.round(Number(els.steps.value) || 100), 10, 1000),
    up: clamp(Number(els.up.value) || 0, 5, 200) / 100,
    down: clamp(Number(els.down.value) || 0, 5, 90) / 100,
    prob: clamp(Number(els.prob.value) || 50, 10, 90) / 100,
    weight: clamp(Number(els.weight.value) || 0, 0, 100) / 100,
    frequency: Number(els.frequency.value),
    fee: clamp(Number(els.fee.value) || 0, 0, 2) / 100,
  };
}

function syncLabels() {
  const p = readParams();
  els.upValue.textContent = `+${Math.round(p.up * 100)}%`;
  els.downValue.textContent = `−${Math.round(p.down * 100)}%`;
  els.probValue.textContent = `${Math.round(p.prob * 100)}%`;
  els.weightValue.textContent = `${Math.round(p.weight * 100)}%`;
  els.feeValue.textContent = `${(p.fee * 100).toFixed(2)}%`;
  updateMath(p);
}

function updateMath(p = readParams()) {
  const q = 1 - p.prob;
  const arith = p.prob * p.up - q * p.down;
  const geomAsset = Math.exp(p.prob * Math.log(1 + p.up) + q * Math.log(1 - p.down)) - 1;
  const geomRebal = Math.exp(
    p.prob * Math.log(1 + p.weight * p.up) + q * Math.log(1 - p.weight * p.down)
  ) - 1;
  paintPercent(els.mathArith, arith);
  paintPercent(els.mathAsset, geomAsset);
  paintPercent(els.mathRebal, geomRebal);
}

function paintPercent(el, value) {
  const sign = value > 0 ? "+" : "";
  el.textContent = `${sign}${(value * 100).toFixed(2)}%`;
  el.style.color = value > 1e-9 ? "var(--emerald)" : value < -1e-9 ? "var(--rose)" : "var(--muted)";
}

function simulatePath(p) {
  let asset = p.capital * p.weight;
  let cash = p.capital * (1 - p.weight);
  let risky = p.capital;
  let fees = 0;
  let trades = 0;
  let wins = 0;
  let losses = 0;
  const rebalanced = [p.capital];
  const riskySeries = [p.capital];
  const cashSeries = [p.capital];
  for (let step = 1; step <= p.steps; step += 1) {
    const isUp = Math.random() < p.prob;
    const multiplier = isUp ? 1 + p.up : 1 - p.down;
    if (isUp) wins += 1;
    else losses += 1;
    asset *= multiplier;
    risky *= multiplier;
    let total = asset + cash;
    if (p.frequency > 0 && step % p.frequency === 0 && total > 0) {
      const target = total * p.weight;
      const trade = Math.abs(target - asset);
      if (trade > 1e-9) {
        const fee = trade * p.fee;
        total = Math.max(0, total - fee);
        fees += fee;
        trades += 1;
        asset = total * p.weight;
        cash = total * (1 - p.weight);
      }
    }
    rebalanced.push(total);
    riskySeries.push(risky);
    cashSeries.push(p.capital);
  }
  return { rebalanced, risky: riskySeries, cash: cashSeries, fees, trades, wins, losses };
}

function percentile(sorted, fraction) {
  const index = Math.min(sorted.length - 1, Math.floor(fraction * sorted.length));
  return sorted[index];
}

function computeMonteCarlo(p, n = 500) {
  const rebalancedByStep = Array.from({ length: p.steps + 1 }, () => new Float64Array(n));
  const riskyByStep = Array.from({ length: p.steps + 1 }, () => new Float64Array(n));
  let feeSum = 0;
  let tradeSum = 0;
  for (let path = 0; path < n; path += 1) {
    const result = simulatePath(p);
    for (let step = 0; step <= p.steps; step += 1) {
      rebalancedByStep[step][path] = result.rebalanced[step];
      riskyByStep[step][path] = result.risky[step];
    }
    feeSum += result.fees;
    tradeSum += result.trades;
  }
  const rebalancedMedian = [];
  const rebalancedP10 = [];
  const rebalancedP90 = [];
  const riskyMedian = [];
  for (let step = 0; step <= p.steps; step += 1) {
    const sortedRebal = Array.from(rebalancedByStep[step]).sort((a, b) => a - b);
    const sortedRisky = Array.from(riskyByStep[step]).sort((a, b) => a - b);
    rebalancedMedian.push(percentile(sortedRebal, 0.5));
    rebalancedP10.push(percentile(sortedRebal, 0.1));
    rebalancedP90.push(percentile(sortedRebal, 0.9));
    riskyMedian.push(percentile(sortedRisky, 0.5));
  }
  return {
    rebalanced: rebalancedMedian,
    p10: rebalancedP10,
    p90: rebalancedP90,
    risky: riskyMedian,
    cash: Array(p.steps + 1).fill(p.capital),
    fees: feeSum / n,
    trades: tradeSum / n,
  };
}

function stats(series) {
  if (!series || series.length < 2) {
    return { total: 0, geometric: 0, drawdown: 0, volatility: 0 };
  }
  const start = series[0];
  const end = series[series.length - 1];
  const steps = series.length - 1;
  const total = start > 0 ? end / start - 1 : 0;
  const geometric = start > 0 && end > 0 ? Math.pow(end / start, 1 / steps) - 1 : -1;
  let peak = series[0];
  let drawdown = 0;
  const returns = [];
  for (let i = 1; i < series.length; i += 1) {
    if (series[i] > peak) peak = series[i];
    if (peak > 0) drawdown = Math.max(drawdown, (peak - series[i]) / peak);
    if (series[i - 1] > 0) returns.push(series[i] / series[i - 1] - 1);
  }
  const mean = returns.reduce((a, b) => a + b, 0) / Math.max(1, returns.length);
  const variance = returns.reduce((a, r) => a + (r - mean) ** 2, 0) / Math.max(1, returns.length);
  return { total, geometric, drawdown, volatility: Math.sqrt(variance) };
}

function formatCurrency(value) {
  if (!Number.isFinite(value)) return "—";
  if (Math.abs(value) >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
  if (Math.abs(value) >= 1e3) return `$${(value / 1e3).toFixed(1)}k`;
  return `$${value.toFixed(0)}`;
}

function formatPercent(value, digits = 2) {
  if (!Number.isFinite(value)) return "—";
  const sign = value > 0 ? "+" : "";
  return `${sign}${(value * 100).toFixed(digits)}%`;
}

function setupCanvas() {
  const canvas = els.chart;
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const width = rect.width || 1000;
  const height = rect.height || 440;
  canvas.width = Math.round(width * dpr);
  canvas.height = Math.round(height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, width, height };
}

function drawChart() {
  const { ctx, width, height } = setupCanvas();
  ctx.clearRect(0, 0, width, height);
  const data = state.mode === "mc" ? state.mc : state.data;
  if (!data) return;
  const left = 58;
  const right = 18;
  const top = 16;
  const bottom = 34;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const all = [
    ...data.rebalanced,
    ...data.risky,
    ...(data.p10 || []),
    ...(data.p90 || []),
  ];
  let min = Math.min(...all);
  let max = Math.max(...all);
  if (min <= 0) min = Math.max(1, max * 0.01);
  const logScale = state.scale === "log" && min > 0;
  const transform = (value) => (logScale ? Math.log10(Math.max(value, min)) : value);
  let yMin = transform(min);
  let yMax = transform(max);
  const pad = (yMax - yMin) * 0.08 || 1;
  yMin -= pad;
  yMax += pad;
  const xPos = (index) => left + (index / (data.rebalanced.length - 1)) * plotW;
  const yPos = (value) => top + ((yMax - transform(value)) / (yMax - yMin)) * plotH;

  ctx.strokeStyle = "#1e2a44";
  ctx.fillStyle = "#94a3b8";
  ctx.lineWidth = 1;
  ctx.font = "10px ui-monospace, monospace";
  for (let i = 0; i <= 4; i += 1) {
    const value = yMin + ((yMax - yMin) * i) / 4;
    const y = top + plotH * (1 - i / 4);
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(width - right, y);
    ctx.stroke();
    const labelValue = logScale ? 10 ** value : value;
    ctx.fillText(formatCurrency(labelValue), 6, y + 3);
  }
  ctx.textAlign = "center";
  for (let i = 0; i <= 4; i += 1) {
    const index = Math.round((data.rebalanced.length - 1) * (i / 4));
    const x = xPos(index);
    ctx.fillText(String(index), x, height - 12);
  }
  ctx.textAlign = "left";

  const drawLine = (series, color, widthPx, dash = []) => {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = widthPx;
    ctx.setLineDash(dash);
    ctx.beginPath();
    series.forEach((value, index) => {
      const x = xPos(index);
      const y = yPos(value);
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.restore();
  };

  if (state.mode === "mc" && data.p10 && data.p90) {
    ctx.beginPath();
    data.p90.forEach((value, index) => {
      const x = xPos(index);
      const y = yPos(value);
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    for (let index = data.p10.length - 1; index >= 0; index -= 1) {
      ctx.lineTo(xPos(index), yPos(data.p10[index]));
    }
    ctx.closePath();
    ctx.fillStyle = "rgba(52, 211, 153, 0.10)";
    ctx.fill();
  }

  drawLine(data.cash, "#64748b", 1.4, [5, 5]);
  drawLine(data.risky, "#fb7185", 2.0);
  drawLine(data.rebalanced, "#34d399", 2.6);

  if (state.mode === "single" && data.rebalanced.length <= 40) {
    const point = (series, color) => {
      ctx.fillStyle = color;
      series.forEach((value, index) => {
        ctx.beginPath();
        ctx.arc(xPos(index), yPos(value), 2.4, 0, Math.PI * 2);
        ctx.fill();
      });
    };
    point(data.risky, "#fb7185");
    point(data.rebalanced, "#34d399");
  }
}

function metricCard(title, tag, series, extra, variant) {
  const s = stats(series);
  const final = series[series.length - 1];
  const card = document.createElement("div");
  card.className = `metric-card${variant ? ` metric-card--${variant}` : ""}`;
  card.innerHTML = `
    <div class="metric-card__head">
      <span>${title}</span>
      <span class="metric-card__tag">${tag}</span>
    </div>
    <div class="metric-card__value">${formatCurrency(final)}</div>
    <div class="metric-card__sub">${formatPercent(s.total)} total return</div>
    <div class="metric-card__grid">
      <div><span>Geom / step</span><strong>${formatPercent(s.geometric)}</strong></div>
      <div><span>Max drawdown</span><strong>${formatPercent(-s.drawdown)}</strong></div>
      <div><span>Step vol</span><strong>${(s.volatility * 100).toFixed(1)}%</strong></div>
      <div><span>${extra.label}</span><strong>${extra.value}</strong></div>
    </div>
    <div class="metric-card__foot">${extra.foot}</div>
  `;
  return card;
}

function updateMetrics() {
  const data = state.mode === "mc" ? state.mc : state.data;
  if (!data) return;
  const p = state.params;
  const tag =
    p.frequency === 0
      ? "Buy & hold"
      : p.frequency === 1
        ? "Every step"
        : `Every ${p.frequency} steps`;
  const foot =
    state.mode === "mc"
      ? "Median across 500 paths"
      : `${p.steps} steps · ${state.data.wins}W / ${state.data.losses}L`;
  els.metrics.innerHTML = "";
  els.metrics.appendChild(
    metricCard(
      "Rebalanced",
      tag,
      data.rebalanced,
      {
        label: "Fees paid",
        value: formatCurrency(state.mode === "mc" ? data.fees : data.fees),
        foot,
      },
      "emerald"
    )
  );
  els.metrics.appendChild(
    metricCard(
      "100% risky asset",
      "Buy & hold",
      data.risky,
      {
        label: "Start value",
        value: formatCurrency(state.params.capital),
        foot,
      },
      "rose"
    )
  );
  const cashCard = document.createElement("div");
  cashCard.className = "metric-card";
  cashCard.innerHTML = `
    <div class="metric-card__head">
      <span>Cash & costs</span>
      <span class="metric-card__tag">0% return</span>
    </div>
    <div class="metric-card__value">${formatCurrency(p.capital)}</div>
    <div class="metric-card__sub">Capital held in cash</div>
    <div class="metric-card__grid">
      <div><span>Fees paid</span><strong>${formatCurrency(state.mode === "mc" ? state.mc.fees : state.data.fees)}</strong></div>
      <div><span>Trades</span><strong>${state.mode === "mc" ? state.mc.trades.toFixed(0) : state.data.trades}</strong></div>
      <div><span>Win / loss</span><strong>${state.mode === "mc" ? "median" : `${state.data.wins}W / ${state.data.losses}L`}</strong></div>
      <div><span>Fee rate</span><strong>${(p.fee * 100).toFixed(2)}%</strong></div>
    </div>
    <div class="metric-card__foot">${foot}</div>
  `;
  els.metrics.appendChild(cashCard);
}

function setMode(mode) {
  state.mode = mode;
  els.mode.textContent = mode === "mc" ? "Monte Carlo · 500" : "Single path";
  els.chartSub.textContent =
    mode === "mc"
      ? "Median and 10th–90th percentile across 500 randomized paths."
      : "Rebalanced portfolio against the 100% risky asset and cash.";
}

function runSingle() {
  state.params = readParams();
  syncLabels();
  const started = performance.now();
  state.data = simulatePath(state.params);
  state.mc = null;
  setMode("single");
  drawChart();
  updateMetrics();
  const elapsed = (performance.now() - started).toFixed(1);
  els.status.textContent = `Done in ${elapsed} ms`;
}

function runMonteCarlo() {
  state.params = readParams();
  syncLabels();
  const started = performance.now();
  state.mc = computeMonteCarlo(state.params, 500);
  state.data = null;
  setMode("mc");
  drawChart();
  updateMetrics();
  const elapsed = (performance.now() - started).toFixed(0);
  els.status.textContent = `500 paths in ${elapsed} ms`;
}

function applyPreset(name) {
  const preset = DEFAULTS[name];
  if (!preset) return;
  state.params = { ...preset };
  els.capital.value = preset.capital;
  els.steps.value = preset.steps;
  els.up.value = preset.up;
  els.down.value = preset.down;
  els.prob.value = preset.prob;
  els.weight.value = preset.weight;
  els.frequency.value = String(preset.frequency);
  els.fee.value = preset.fee;
  document.querySelectorAll(".preset").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.preset === name);
  });
  runSingle();
}

function reset() {
  applyPreset("classic");
}

function setScale(scale) {
  state.scale = scale;
  els.log.classList.toggle("is-active", scale === "log");
  els.linear.classList.toggle("is-active", scale === "linear");
  drawChart();
}

function bind() {
  [els.up, els.down, els.prob, els.weight, els.fee].forEach((input) => {
    input.addEventListener("input", syncLabels);
  });
  els.run.addEventListener("click", runSingle);
  els.monteCarlo.addEventListener("click", runMonteCarlo);
  els.reset.addEventListener("click", reset);
  els.log.addEventListener("click", () => setScale("log"));
  els.linear.addEventListener("click", () => setScale("linear"));
  document.querySelectorAll(".preset").forEach((button) => {
    button.addEventListener("click", () => applyPreset(button.dataset.preset));
  });
  window.addEventListener("resize", () => {
    if (state.mode === "mc" && state.mc) drawChart();
    else if (state.data) drawChart();
  });
}

function init() {
  bind();
  state.params = { ...DEFAULTS.classic };
  syncLabels();
  runSingle();
}

init();
