import { $ } from "../core/dom.js";
import { formatMoney } from "../core/format.js";

function setKpi(selector, cents, positiveClass = "") {
  const el = $(selector);
  el.textContent = formatMoney(cents);
  el.className = cents >= 0 ? positiveClass : "neg";
}

export function renderKpis(summary) {
  $("#kpi-income").textContent = formatMoney(summary.income);
  $("#kpi-expenses").textContent = formatMoney(summary.expenses);
  setKpi("#kpi-month-balance", summary.month_balance, "pos");
  setKpi("#kpi-net-worth", summary.net_worth);
}
