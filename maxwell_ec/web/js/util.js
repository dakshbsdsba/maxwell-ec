"use strict";

const UI = {
  $(selector, root = document) {
    return root.querySelector(selector);
  },

  $$(selector, root = document) {
    return Array.from(root.querySelectorAll(selector));
  },

  clamp(value, low, high) {
    return Math.min(high, Math.max(low, value));
  },

  money(value) {
    if (!Number.isFinite(value)) return "—";
    const sign = value < 0 ? "-" : "";
    const size = Math.abs(value);
    if (size >= 1e9) return `${sign}$${(size / 1e9).toFixed(2)}B`;
    if (size >= 1e6) return `${sign}$${(size / 1e6).toFixed(2)}M`;
    if (size >= 1e3) return `${sign}$${(size / 1e3).toFixed(1)}k`;
    return `${sign}$${size.toFixed(0)}`;
  },

  pct(value, digits = 2) {
    if (!Number.isFinite(value)) return "—";
    const sign = value > 0 ? "+" : "";
    return `${sign}${(value * 100).toFixed(digits)}%`;
  },

  num(value, digits = 3) {
    if (!Number.isFinite(value)) return "—";
    return value.toFixed(digits);
  },

  debounce(fn, wait) {
    let timer = null;
    return (...args) => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => fn(...args), wait);
    };
  },

  async json(url) {
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    let payload = null;
    try {
      payload = await response.json();
    } catch (error) {
      throw new Error(`Bad response (${response.status})`);
    }
    if (!response.ok) throw new Error(payload.error || `Request failed (${response.status})`);
    return payload;
  },

  canvas(element) {
    const dpr = window.devicePixelRatio || 1;
    const rect = element.getBoundingClientRect();
    const width = Math.max(1, rect.width);
    const height = Math.max(1, rect.height);
    element.width = Math.round(width * dpr);
    element.height = Math.round(height * dpr);
    const ctx = element.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, width, height };
  },

  colors: {
    ink: "#e6edf7",
    muted: "#93a4bd",
    dim: "#61738f",
    line: "#1d2a44",
    grid: "#182642",
    emerald: "#34d399",
    rose: "#fb7185",
    slate: "#64748b",
    amber: "#fbbf24",
  },
};
