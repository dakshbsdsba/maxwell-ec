"use strict";

const MathPanel = (() => {
  const els = {};

  function cache() {
    els.portfolioVariance = UI.$("#math-portvar");
    els.gamma = UI.$("#math-gamma");
    els.netGamma = UI.$("#math-netgamma");
    els.rebalances = UI.$("#math-turnover");
    els.drag = UI.$("#math-drag");
    els.error = UI.$("#math-e");
    els.info = UI.$("#math-info");
    els.work = UI.$("#math-wmax");
  }

  function setPortfolio(data) {
    if (!els.gamma) cache();
    const theory = data.theory;
    const drag = data.metrics.cost_drag || 0;
    els.portfolioVariance.textContent = theory.portfolio_variance.toFixed(4);
    els.gamma.textContent = `${theory.excess_growth.toFixed(4)} / yr`;
    els.netGamma.textContent = `${(theory.expected_log_growth - drag).toFixed(4)} / yr`;
    els.rebalances.textContent = String(data.metrics.rebalances ?? 0);
    els.drag.textContent = `${(drag * 100).toFixed(3)}%`;
  }

  function setSzilard(summary) {
    if (!els.error) cache();
    els.error.textContent = `${Math.round(summary.error_rate * 100)}%`;
    els.info.textContent = summary.information_bits.toFixed(3);
    els.work.textContent = summary.expected_gross.toFixed(3);
  }

  return { setPortfolio, setSzilard };
})();
