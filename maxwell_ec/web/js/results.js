"use strict";

const ResultsPanel = (() => {
  const FIGURES = [
    ["fig_volatility_paths.png", "Median wealth paths. Rebalancing lifts the middle of the distribution."],
    ["fig_rebalancing_premium.png", "Correlation reduces the harvest, and more assets raise it."],
    ["fig_round_trip.png", "The exact two-period round trip. Both assets end flat, the portfolio does not."],
    ["fig_transaction_costs.png", "Transaction costs set a rebalancing speed limit."],
    ["fig_drift_comparison.png", "Zero log drift against zero arithmetic drift."],
    ["fig_szilard_work_hist.png", "Work per Szilard cycle over 600 cycles."],
    ["fig_szilard_convergence.png", "The cycle average converging to kT ln 2."],
    ["fig_ratchet_current.png", "Ratchet current against flashing period."],
    ["fig_ratchet_trajectory.png", "Recorded particle trajectories and the on phases."],
    ["fig_volatility_growth.png", "Zero log drift: rebalancing shifts the distribution right."],
  ];

  const COMMANDS = [
    "python -m maxwell_ec all --output results",
    "python -m maxwell_ec szilard",
    "python -m maxwell_ec ratchet",
    "python -m maxwell_ec portfolio --output results",
    "python -m maxwell_ec ui",
  ];

  let els = {};

  function row(label, value, accent = false) {
    return (
      `<div class="rtable__row${accent ? " rtable__row--accent" : ""}">` +
      `<span>${label}</span><strong>${value}</strong></div>`
    );
  }

  function renderSummary(data) {
    const szilard = data.szilard;
    const main = szilard.main;
    const clean = szilard.cycle_accounting.clean;
    const noisy = szilard.cycle_accounting.noisy;
    els.szilard.innerHTML =
      row("Ideal cycle, kT ln 2", main.ideal_kt_ln2.toFixed(4)) +
      row("Simulated mean work", main.mean_work.toFixed(4)) +
      row("Soft-wall exact", main.exact_soft_wall_work.toFixed(4)) +
      row("Hard-wall estimate", main.hard_wall_estimate.toFixed(4)) +
      row("Clean net work", clean.mean_net_work.toFixed(4)) +
      row(
        `Net at ${(noisy.measurement_error_rate * 100).toFixed(1)}% error`,
        noisy.mean_net_work.toFixed(4)
      );

    const ratchet = data.ratchet;
    const best = ratchet.scan.reduce((a, b) => (a.current > b.current ? a : b));
    const ratio = best.current / ratchet.symmetric_flashing;
    els.ratchet.innerHTML =
      row("Static potential on", ratchet.static_on.toFixed(4)) +
      row("Static potential off", ratchet.static_off.toFixed(4)) +
      row("Symmetric flashing", ratchet.symmetric_flashing.toFixed(4)) +
      row(`Best period ${best.period.toFixed(2)}`, best.current.toFixed(4)) +
      row("Rectification ratio", `${ratio.toFixed(1)}×`, true);

    const market = data.portfolio.market;
    const control = data.portfolio.zero_arithmetic;
    els.portfolio.innerHTML =
      row("Asset log growth", market.mean_asset_log_growth.toFixed(4)) +
      row("Buy & hold", market.mean_buy_hold_log_growth.toFixed(4)) +
      row("Rebalanced", market.mean_rebalanced_log_growth.toFixed(4), true) +
      row("Excess growth, theory", data.portfolio.theory.excess_growth.toFixed(4)) +
      row("Zero arithmetic, rebalanced", control.mean_rebalanced_log_growth.toFixed(4)) +
      row("Zero arithmetic, asset", control.mean_asset_log_growth.toFixed(4));
  }

  function renderCommands() {
    els.commands.innerHTML = COMMANDS.map(
      (command) =>
        `<div class="cmd" title="${command}"><code>${command}</code>` +
        `<button type="button" data-command="${command}">copy</button></div>`
    ).join("");
    UI.$$("#cmdlist button").forEach((button) => {
      button.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(button.dataset.command);
          button.textContent = "copied";
          window.setTimeout(() => {
            button.textContent = "copy";
          }, 1200);
        } catch (error) {
          button.textContent = "select";
        }
      });
    });
  }

  function renderFigures() {
    els.figures.innerHTML = FIGURES.map(
      ([file, caption]) =>
        `<figure class="figure"><img loading="lazy" src="/results/${file}" alt="${caption}">` +
        `<figcaption>${caption}</figcaption></figure>`
    ).join("");
    UI.$$("#figures img").forEach((image) => {
      image.addEventListener("error", () => {
        const figure = image.closest(".figure");
        if (figure) figure.remove();
      });
    });
  }

  async function init() {
    els = {
      szilard: UI.$("#rtable-szilard"),
      ratchet: UI.$("#rtable-ratchet"),
      portfolio: UI.$("#rtable-portfolio"),
      commands: UI.$("#cmdlist"),
      figures: UI.$("#figures"),
      badge: UI.$("#results-badge"),
    };
    renderCommands();
    renderFigures();
    try {
      const data = await UI.json("/api/summary");
      renderSummary(data);
      els.badge.textContent = "live from summary.json";
    } catch (error) {
      els.badge.textContent = "summary.json not found";
    }
  }

  return { init };
})();
