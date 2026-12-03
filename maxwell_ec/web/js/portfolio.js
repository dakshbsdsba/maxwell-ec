"use strict";

const PortfolioLab = (() => {
  const state = {
    data: null,
    mc: null,
    mode: "single",
    scale: "log",
    regime: "zero_log",
    model: "gbm",
    hover: null,
    busy: false,
    pending: null,
  };

  let els = {};
  const charts = {};

  const PRESETS = {
    classic: { model: "gbm", sigma: 40, steps: 504, assets: 2, correlation: 0, weight: 50, every: 21, fee: 0, regime: "zero_log" },
    moves: { model: "binomial", sigma: 40, steps: 100, assets: 1, correlation: 0, weight: 50, every: 1, fee: 0, regime: "zero_log", up: 10000, down: 5000, prob: 50 },
    crypto: { model: "gbm", sigma: 90, steps: 504, assets: 3, correlation: 60, weight: 50, every: 5, fee: 0.1, regime: "zero_log" },
    leveraged: { model: "gbm", sigma: 20, steps: 504, assets: 2, correlation: 80, weight: 100, every: 21, fee: 0.05, regime: "zero_log" },
    single: { model: "gbm", sigma: 40, steps: 252, assets: 1, correlation: 0, weight: 100, every: 0, fee: 0, regime: "zero_log" },
  };

  function cache() {
    els = {
      sigma: UI.$("#sigma"),
      up: UI.$("#up"),
      down: UI.$("#down"),
      prob: UI.$("#prob"),
      steps: UI.$("#steps"),
      assets: UI.$("#assets"),
      capital: UI.$("#capital"),
      correlation: UI.$("#correlation"),
      weight: UI.$("#weight"),
      frequency: UI.$("#frequency"),
      fee: UI.$("#fee"),
      sigmaValue: UI.$("#sigma-value"),
      upValue: UI.$("#up-value"),
      downValue: UI.$("#down-value"),
      probValue: UI.$("#prob-value"),
      stepsValue: UI.$("#steps-value"),
      corrValue: UI.$("#corr-value"),
      weightValue: UI.$("#weight-value"),
      feeValue: UI.$("#fee-value"),
      sigmaHint: UI.$("#sigma-hint"),
      volBadge: UI.$("#vol-badge"),
      regimeNote: UI.$("#regime-note"),
      run: UI.$("#run"),
      monteCarlo: UI.$("#monte-carlo"),
      reset: UI.$("#reset"),
      log: UI.$("#log"),
      linear: UI.$("#linear"),
      mode: UI.$("#mode"),
      status: UI.$("#status"),
      chart: UI.$("#chart"),
      chartTip: UI.$("#chart-tip"),
      chartSub: UI.$("#chart-sub"),
      chartFootLeft: UI.$("#chart-foot-left"),
      metrics: UI.$("#metrics"),
      edgeValue: UI.$("#edge-value"),
      edgeCopy: UI.$("#edge-copy"),
      barRebal: UI.$("#bar-rebal"),
      barHold: UI.$("#bar-hold"),
      barCash: UI.$("#bar-cash"),
      barRebalValue: UI.$("#bar-rebal-value"),
      barHoldValue: UI.$("#bar-hold-value"),
      barCashValue: UI.$("#bar-cash-value"),
    };
  }

  function read() {
    return {
      sigma: Number(els.sigma.value) / 100,
      steps: Number(els.steps.value),
      assets: UI.clamp(Math.round(Number(els.assets.value) || 2), 1, 8),
      capital: UI.clamp(Number(els.capital.value) || 10000, 100, 10000000),
      correlation: Number(els.correlation.value) / 100,
      weight: Number(els.weight.value) / 100,
      every: Number(els.frequency.value),
      fee: Number(els.fee.value) / 100,
      regime: state.regime,
      model: state.model,
      up: Number(els.up.value) / 10000,
      down: Number(els.down.value) / 10000,
      probability: Number(els.prob.value) / 100,
    };
  }

  function query(params) {
    const search = new URLSearchParams();
    search.set("sigma", params.sigma);
    search.set("steps", params.steps);
    search.set("assets", params.assets);
    search.set("capital", params.capital);
    search.set("correlation", params.correlation);
    search.set("weight", params.weight);
    search.set("every", params.every);
    search.set("fee", params.fee);
    search.set("regime", params.regime);
    search.set("model", params.model);
    search.set("up", params.up);
    search.set("down", params.down);
    search.set("probability", params.probability);
    return search.toString();
  }

  function frequencyLabel(every) {
    if (every === 0) return "never";
    if (every === 1) return "daily";
    if (every === 5) return "weekly";
    if (every === 21) return "monthly";
    if (every === 63) return "quarterly";
    if (every === 252) return "yearly";
    return `every ${every} days`;
  }

  function updateCorrelationRange() {
    const assets = UI.clamp(
      Math.round(Number(els.assets.value) || 2),
      1,
      8
    );
    const lower = Math.max(-50, Math.ceil(-100 / assets / 5) * 5);
    els.correlation.min = String(lower);
    if (Number(els.correlation.value) < lower) {
      els.correlation.value = String(lower);
    }
  }

  function syncLabels() {
    updateCorrelationRange();
    const params = read();
    els.sigmaValue.textContent = `${Math.round(params.sigma * 100)}%`;
    els.upValue.textContent = `+${(params.up * 100).toFixed(2)}%`;
    els.downValue.textContent = `−${(params.down * 100).toFixed(2)}%`;
    els.probValue.textContent = `${Math.round(params.probability * 100)}%`;
    els.stepsValue.textContent =
      `${params.steps} ${params.model === "binomial" ? "steps" : "days"}`;
    els.corrValue.textContent = params.correlation.toFixed(2);
    els.weightValue.textContent = `${Math.round(params.weight * 100)}%`;
    els.feeValue.textContent = `${(params.fee * 100).toFixed(2)}%`;
    els.volBadge.textContent =
      params.model === "binomial"
        ? `+${Math.round(params.up * 100)}% / −${Math.round(params.down * 100)}%`
        : `σ ${Math.round(params.sigma * 100)}% annual`;
    els.regimeNote.textContent =
      params.model === "binomial"
        ? "explicit moves"
        : params.regime === "zero_log"
          ? "zero log drift"
          : "zero arithmetic";
  }

  async function refresh() {
    if (state.busy) {
      state.pending = "single";
      return;
    }
    state.busy = true;
    state.pending = null;
    syncLabels();
    const params = read();
    els.status.textContent = "Running in Python…";
    const started = performance.now();
    try {
      const data = await UI.json(`/api/portfolio?${query(params)}`);
      state.data = data;
      state.mc = null;
      state.mode = "single";
      state.hover = null;
      setMode("single");
      paint(data, (performance.now() - started).toFixed(0));
    } catch (error) {
      els.status.textContent = `Error: ${error.message}`;
    } finally {
      state.busy = false;
      const next = state.pending;
      state.pending = null;
      if (next === "single") refresh();
      else if (next === "mc") refreshMonteCarlo();
    }
  }

  async function refreshMonteCarlo() {
    if (state.busy) {
      state.pending = "mc";
      return;
    }
    state.busy = true;
    state.pending = null;
    syncLabels();
    const params = read();
    els.status.textContent = "Running 200 paths in Python…";
    const started = performance.now();
    try {
      const data = await UI.json(`/api/portfolio/mc?${query(params)}&paths=200`);
      state.mc = data;
      state.mode = "mc";
      state.hover = null;
      setMode("mc");
      paint(data, (performance.now() - started).toFixed(0));
    } catch (error) {
      els.status.textContent = `Error: ${error.message}`;
    } finally {
      state.busy = false;
      const next = state.pending;
      state.pending = null;
      if (next === "single") refresh();
      else if (next === "mc") refreshMonteCarlo();
    }
  }

  function setMode(mode) {
    state.mode = mode;
    els.mode.textContent = mode === "mc" ? "Monte Carlo · 200" : "Single path";
    els.chartSub.textContent =
      mode === "mc"
        ? "Median and 10th to 90th percentile across 200 paths computed in Python."
        : "Rebalanced basket against the same basket left alone, and cash.";
  }

  function paint(data, elapsed) {
    const market = data.market;
    els.status.textContent = `Done in ${elapsed} ms`;
    if (state.mode === "mc" && state.mc) {
      els.mode.textContent = `Monte Carlo · ${state.mc.paths}`;
      els.chartSub.textContent =
        `Median and 10th to 90th percentile across ${state.mc.paths} paths computed in Python.`;
    } else if (
      state.mode === "single" &&
      market.model === "gbm" &&
      market.steps > 2000
    ) {
      els.chartSub.textContent =
        "One path over a long horizon. Use Monte Carlo for the median across paths.";
    }
    if (market.model === "gbm") {
      els.up.value = Math.max(1, Math.round(market.up * 10000));
      els.down.value = Math.max(1, Math.round(market.down * 10000));
      els.prob.value = Math.round(market.probability * 100);
      els.sigmaHint.textContent =
        `Daily move ±${(market.up * 100).toFixed(2)}%, up probability ${(market.probability * 100).toFixed(1)}%.`;
    } else {
      els.sigmaHint.textContent =
        `Explicit moves: +${(market.up * 100).toFixed(0)}% up, ` +
        `−${(market.down * 100).toFixed(0)}% down, ` +
        `${(market.probability * 100).toFixed(0)}% up probability.`;
    }
    syncLabels();
    els.chartFootLeft.textContent =
      `${market.assets} ${market.assets === 1 ? "asset" : "assets"} · ` +
      `${Math.round(market.weight * 100)}% risky · ${frequencyLabel(market.every)}`;
    drawChart();
    drawMetrics();
    drawEdge();
  }

  function seriesForChart() {
    if (state.mode === "mc") {
      return {
        rebalanced: state.mc.bands.p50,
        hold: state.mc.bands.hold,
        cash: state.mc.bands.cash,
        p10: state.mc.bands.p10,
        p90: state.mc.bands.p90,
      };
    }
    return {
      rebalanced: state.data.series.rebalanced,
      hold: state.data.series.hold,
      cash: state.data.series.cash,
      p10: null,
      p90: null,
    };
  }

  function drawChart() {
    const data = state.mode === "mc" ? state.mc : state.data;
    if (!data) return;
    const { ctx, width, height } = UI.canvas(els.chart);
    ctx.clearRect(0, 0, width, height);
    const series = seriesForChart();
    const left = 58;
    const right = 16;
    const top = 14;
    const bottom = 30;
    const plotW = width - left - right;
    const plotH = height - top - bottom;
    let min = Infinity;
    let max = -Infinity;
    const scan = (values) => {
      for (let index = 0; index < values.length; index += 1) {
        const value = values[index];
        if (value < min) min = value;
        if (value > max) max = value;
      }
    };
    scan(series.rebalanced);
    scan(series.hold);
    scan(series.cash);
    if (series.p10) {
      scan(series.p10);
      scan(series.p90);
    }
    if (!Number.isFinite(min) || !Number.isFinite(max)) return;
    if (!(min > 0)) {
      min = Math.max(1, max * 0.01);
    }
    const logScale = state.scale === "log" && min > 0;
    const transform = (value) => (logScale ? Math.log10(Math.max(value, min)) : value);
    let yMin = transform(min);
    let yMax = transform(max);
    const pad = (yMax - yMin) * 0.08 || 1;
    yMin -= pad;
    yMax += pad;
    const count = series.rebalanced.length;
    const xPos = (index) => left + (index / Math.max(1, count - 1)) * plotW;
    const yPos = (value) => top + ((yMax - transform(value)) / (yMax - yMin)) * plotH;
    const stride = Math.max(1, Math.ceil(count / 1600));
    const sampled = (values) => {
      const points = [];
      for (let index = 0; index < values.length; index += stride) {
        points.push([index, values[index]]);
      }
      if (points.length === 0 || points[points.length - 1][0] !== values.length - 1) {
        points.push([values.length - 1, values[values.length - 1]]);
      }
      return points;
    };

    ctx.font = "10px ui-monospace, monospace";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i += 1) {
      const y = top + (plotH * i) / 4;
      ctx.strokeStyle = UI.colors.grid;
      ctx.beginPath();
      ctx.moveTo(left, y);
      ctx.lineTo(width - right, y);
      ctx.stroke();
      const raw = yMax - ((yMax - yMin) * i) / 4;
      const label = logScale ? 10 ** raw : raw;
      ctx.fillStyle = UI.colors.dim;
      ctx.textAlign = "right";
      ctx.fillText(UI.money(label), left - 8, y + 3);
    }
    ctx.textAlign = "center";
    for (let i = 0; i <= 5; i += 1) {
      const index = Math.round((count - 1) * (i / 5));
      ctx.fillStyle = UI.colors.dim;
      ctx.fillText(String(index), xPos(index), height - 10);
    }

    if (series.p10 && series.p90) {
      const high = sampled(series.p90);
      const low = sampled(series.p10);
      ctx.beginPath();
      high.forEach(([index, value], position) => {
        const x = xPos(index);
        const y = yPos(value);
        if (position === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      for (let position = low.length - 1; position >= 0; position -= 1) {
        ctx.lineTo(xPos(low[position][0]), yPos(low[position][1]));
      }
      ctx.closePath();
      ctx.fillStyle = "rgba(52, 211, 153, 0.09)";
      ctx.fill();
      ctx.strokeStyle = "rgba(52, 211, 153, 0.16)";
      ctx.stroke();
    }

    const line = (points, color, lineWidth, dash = []) => {
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = lineWidth;
      ctx.setLineDash(dash);
      ctx.beginPath();
      points.forEach(([index, value], position) => {
        const x = xPos(index);
        const y = yPos(value);
        if (position === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
      ctx.restore();
    };

    line(sampled(series.cash), UI.colors.slate, 1.2, [4, 4]);
    line(sampled(series.hold), UI.colors.rose, 1.9);
    line(sampled(series.rebalanced), UI.colors.emerald, 2.4);

    if (state.hover !== null) drawHover(ctx, series, xPos, yPos, left, top, plotH, count);
    else els.chartTip.hidden = true;
  }

  function drawHover(ctx, series, xPos, yPos, left, top, plotH, count) {
    const index = UI.clamp(state.hover, 0, count - 1);
    const active = state.mode === "mc" ? state.mc : state.data;
    const unit = active.market.model === "binomial" ? "Step" : "Day";
    const x = xPos(index);
    ctx.save();
    ctx.strokeStyle = "rgba(226, 232, 240, 0.28)";
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(x, top);
    ctx.lineTo(x, top + plotH);
    ctx.stroke();
    ctx.restore();
    const points = [
      [series.rebalanced[index], UI.colors.emerald],
      [series.hold[index], UI.colors.rose],
    ];
    points.forEach(([value, color]) => {
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(x, yPos(value), 3, 0, Math.PI * 2);
      ctx.fill();
    });

    const tip = els.chartTip;
    const wrap = els.chart.parentElement.getBoundingClientRect();
    tip.hidden = false;
    if (state.mode === "mc") {
      tip.innerHTML =
        `${unit} ${index}<br><b>${UI.money(series.rebalanced[index])}</b> median<br>` +
        `P10 ${UI.money(series.p10[index])} · P90 ${UI.money(series.p90[index])}`;
    } else {
      tip.innerHTML =
        `${unit} ${index}<br><b>${UI.money(series.rebalanced[index])}</b> rebalanced<br>` +
        `<span class="tip-hold">${UI.money(series.hold[index])}</span> hold`;
    }
    const tipWidth = tip.offsetWidth || 140;
    const relative = x + (els.chart.getBoundingClientRect().left - wrap.left);
    tip.style.left = `${UI.clamp(relative + 12, 6, wrap.width - tipWidth - 6)}px`;
    tip.style.top = "10px";
  }

  function metricCard(title, tag, finalValue, totalReturn, rows, foot, variant) {
    const card = document.createElement("div");
    card.className = `metric-card${variant ? ` metric-card--${variant}` : ""}`;
    card.innerHTML = `
      <div class="metric-card__head">
        <span>${title}</span>
        <span class="metric-card__tag">${tag}</span>
      </div>
      <div class="metric-card__value">${finalValue}</div>
      <div class="metric-card__sub">${totalReturn} total return</div>
      <div class="metric-card__grid">
        ${rows.map(([label, value]) => `<div><span>${label}</span><strong>${value}</strong></div>`).join("")}
      </div>
      <div class="metric-card__foot">${foot}</div>
    `;
    return card;
  }

  function drawMetrics() {
    const data = state.mode === "mc" ? state.mc : state.data;
    if (!data) return;
    const market = data.market;
    const rebalanced = data.metrics.rebalanced;
    const hold = data.metrics.hold;
    const stepMode = market.model === "binomial";
    const tag =
      stepMode && market.every === 1
        ? "every step"
        : frequencyLabel(market.every);
    const horizon = stepMode
      ? `${market.steps} steps`
      : `${market.steps} days · ${market.years.toFixed(2)} years`;
    const foot =
      state.mode === "mc"
        ? `${data.paths} paths · ${stepMode ? `${market.steps} steps` : `${market.years.toFixed(2)} years`}`
        : horizon;
    els.metrics.innerHTML = "";
    els.metrics.appendChild(
      metricCard(
        "Rebalanced",
        tag,
        UI.money(rebalanced.final),
        UI.pct(rebalanced.total_return),
        [
          [stepMode ? "Log / step" : "Log growth", UI.pct(rebalanced.log_growth)],
          ["Max drawdown", UI.pct(-rebalanced.max_drawdown)],
          ["Volatility", `${(rebalanced.volatility * 100).toFixed(1)}%`],
          ["Fees", UI.money(data.metrics.fees || 0)],
        ],
        foot,
        "emerald"
      )
    );
    els.metrics.appendChild(
      metricCard(
        "Buy & hold",
        "never trades",
        UI.money(hold.final),
        UI.pct(hold.total_return),
        [
          [stepMode ? "Log / step" : "Log growth", UI.pct(hold.log_growth)],
          ["Max drawdown", UI.pct(-hold.max_drawdown)],
          ["Volatility", `${(hold.volatility * 100).toFixed(1)}%`],
          ["Rebalances", "0"],
        ],
        foot,
        "rose"
      )
    );
    const costs = document.createElement("div");
    costs.className = "metric-card";
    const odds =
      state.mode === "mc"
        ? ["Loss probability", `${(data.metrics.loss_probability * 100).toFixed(1)}%`]
        : stepMode
          ? ["Model", "explicit moves"]
          : ["Regime", market.regime === "zero_log" ? "zero log" : "zero arithmetic"];
    costs.innerHTML = `
      <div class="metric-card__head">
        <span>Costs &amp; odds</span>
        <span class="metric-card__tag">${state.mode === "mc" ? "cross-section" : "this path"}</span>
      </div>
      <div class="metric-card__value">${UI.money(data.metrics.fees || 0)}</div>
      <div class="metric-card__sub">total fees and slippage</div>
      <div class="metric-card__grid">
        <div><span>Rebalances</span><strong>${data.metrics.rebalances ?? "median"}</strong></div>
        <div><span>Fee rate</span><strong>${(market.fee * 100).toFixed(2)}%</strong></div>
        <div><span>${odds[0]}</span><strong>${odds[1]}</strong></div>
        <div><span>Horizon</span><strong>${stepMode ? `${market.steps} steps` : `${market.years.toFixed(2)} yr`}</strong></div>
      </div>
      <div class="metric-card__foot">${foot}</div>
    `;
    els.metrics.appendChild(costs);
  }

  function drawEdge() {
    const data = state.mode === "mc" ? state.mc : state.data;
    if (!data) return;
    const rebalanced = data.metrics.rebalanced.final;
    const hold = data.metrics.hold.final;
    const cash = data.market.capital;
    const edge = rebalanced - hold;
    els.edgeValue.textContent = `${edge >= 0 ? "+" : "-"}${UI.money(Math.abs(edge))}`;
    els.edgeValue.style.color = edge >= 0 ? "var(--emerald)" : "var(--rose)";
    els.edgeCopy.textContent =
      edge >= 0
        ? "The rebalanced portfolio ends above the same basket left alone."
        : "Trading costs and drift outweigh the harvest on this path.";
    const scale = Math.max(rebalanced, hold, cash, 1);
    els.barRebal.style.width = `${(rebalanced / scale) * 100}%`;
    els.barHold.style.width = `${(hold / scale) * 100}%`;
    els.barCash.style.width = `${(cash / scale) * 100}%`;
    els.barRebalValue.textContent = UI.money(rebalanced);
    els.barHoldValue.textContent = UI.money(hold);
    els.barCashValue.textContent = UI.money(cash);
  }

  function setScale(scale) {
    state.scale = scale;
    els.log.classList.toggle("is-active", scale === "log");
    els.linear.classList.toggle("is-active", scale === "linear");
    drawChart();
  }

  function setRegime(regime) {
    state.regime = regime;
    UI.$$("#regime .segmented__btn").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.regime === regime);
    });
    syncLabels();
    refresh();
  }

  function setModel(model) {
    state.model = model;
    UI.$$("#model .segmented__btn").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.model === model);
    });
    syncLabels();
  }

  function applyPreset(name) {
    const preset = PRESETS[name];
    if (!preset) return;
    els.sigma.value = preset.sigma;
    els.steps.value = preset.steps;
    els.assets.value = preset.assets;
    els.correlation.value = preset.correlation;
    els.weight.value = preset.weight;
    els.frequency.value = String(preset.every);
    els.fee.value = preset.fee;
    state.model = preset.model || "gbm";
    UI.$$("#model .segmented__btn").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.model === state.model);
    });
    if (preset.up !== undefined) els.up.value = preset.up;
    if (preset.down !== undefined) els.down.value = preset.down;
    if (preset.prob !== undefined) els.prob.value = preset.prob;
    state.regime = preset.regime;
    UI.$$("#regime .segmented__btn").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.regime === preset.regime);
    });
    UI.$$(".preset").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.preset === name);
    });
    syncLabels();
    refresh();
  }

  function bindChartHover() {
    els.chart.addEventListener("mousemove", (event) => {
      const data = state.mode === "mc" ? state.mc : state.data;
      if (!data) return;
      const rect = els.chart.getBoundingClientRect();
      const left = 58;
      const right = 16;
      const plotW = rect.width - left - right;
      const ratio = (event.clientX - rect.left - left) / plotW;
      const count = state.mode === "mc" ? state.mc.bands.p50.length : state.data.series.rebalanced.length;
      state.hover = UI.clamp(Math.round(ratio * (count - 1)), 0, count - 1);
      drawChart();
    });
    els.chart.addEventListener("mouseleave", () => {
      state.hover = null;
      drawChart();
    });
  }

  function bind() {
    [els.steps, els.correlation, els.weight, els.fee, els.assets, els.capital].forEach(
      (input) => {
        input.addEventListener("input", () => {
          syncLabels();
          schedule();
        });
      }
    );
    els.sigma.addEventListener("input", () => {
      if (state.model !== "gbm") setModel("gbm");
      syncLabels();
      schedule();
    });
    [els.up, els.down, els.prob].forEach((input) => {
      input.addEventListener("input", () => {
        if (state.model !== "binomial") setModel("binomial");
        syncLabels();
        schedule();
      });
    });
    els.frequency.addEventListener("change", refresh);
    els.run.addEventListener("click", refresh);
    els.monteCarlo.addEventListener("click", refreshMonteCarlo);
    els.reset.addEventListener("click", () => applyPreset("classic"));
    els.log.addEventListener("click", () => setScale("log"));
    els.linear.addEventListener("click", () => setScale("linear"));
    UI.$$("#regime .segmented__btn").forEach((button) => {
      button.addEventListener("click", () => setRegime(button.dataset.regime));
    });
    UI.$$("#model .segmented__btn").forEach((button) => {
      button.addEventListener("click", () => {
        setModel(button.dataset.model);
        refresh();
      });
    });
    UI.$$(".preset").forEach((button) => {
      button.addEventListener("click", () => applyPreset(button.dataset.preset));
    });
    bindChartHover();
    window.addEventListener("resize", UI.debounce(drawChart, 120));
  }

  const schedule = UI.debounce(refresh, 140);

  function init() {
    cache();
    bind();
    syncLabels();
    refresh();
  }

  return {
    init,
    refresh,
    refreshMonteCarlo,
    get data() {
      return state.data;
    },
    get mc() {
      return state.mc;
    },
  };
})();
