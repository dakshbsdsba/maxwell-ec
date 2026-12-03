"use strict";

const MathPanel = (() => {
  const els = {};

  function cache() {
    els.gamma = UI.$("#math-gamma");
    els.gammaUnit = UI.$("#math-gamma-unit");
    els.netGamma = UI.$("#math-netgamma");
    els.netUnit = UI.$("#math-net-unit");
    els.rebalances = UI.$("#math-turnover");
    els.drag = UI.$("#math-drag");
    els.error = UI.$("#math-e");
    els.info = UI.$("#math-info");
    els.work = UI.$("#math-wmax");
  }

  function setText(element, value) {
    if (element) element.textContent = value;
  }

  function setPortfolio(data) {
    if (!els.gamma) cache();
    const theory = data.theory;
    const drag = data.metrics.cost_drag || 0;
    const stepMode = data.market.model === "binomial";
    const unit = stepMode ? "/ step" : "/ yr";
    setText(els.gamma, theory.excess_growth.toFixed(4));
    setText(els.gammaUnit, unit);
    setText(els.netGamma, `${(theory.expected_log_growth - drag).toFixed(4)}`);
    setText(els.netUnit, unit);
    setText(els.rebalances, String(data.metrics.rebalances ?? 0));
    setText(
      els.drag,
      stepMode ? `${(drag * 100).toFixed(3)}% / step` : `${(drag * 100).toFixed(3)}%`
    );
  }

  function setSzilard(summary) {
    if (!els.error) cache();
    setText(els.error, `${Math.round(summary.error_rate * 100)}%`);
    setText(els.info, summary.information_bits.toFixed(3));
    setText(els.work, summary.expected_gross.toFixed(3));
  }

  return { setPortfolio, setSzilard };
})();
