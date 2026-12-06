import { $ } from "../core/dom.js";
import { formatMoney } from "../core/format.js";

function setKpi(selector, cents, positiveClass = "") {
  const el = $(selector);
  el.textContent = formatMoney(cents);
  el.className = cents >= 0 ? positiveClass : "neg";
}

function setNote(selector, text) {
  $(selector).hidden = !text;
  $(selector).textContent = text || "";
}

export function renderKpis(summary) {
  $("#kpi-income").textContent = formatMoney(summary.income);
  $("#kpi-expenses").textContent = formatMoney(summary.expenses);
  setKpi("#kpi-month-balance", summary.month_balance, "pos");
  setKpi("#kpi-net-worth", summary.net_worth);
  setNote("#kpi-income-note", summary.projected_income && `inclui ${formatMoney(summary.projected_income)} previsto`);
  setNote("#kpi-expenses-note", summary.projected_expenses && `inclui ${formatMoney(summary.projected_expenses)} previsto`);
  setNote("#kpi-net-worth-note", summary.projected_net_worth !== summary.net_worth
    && `Previsto no fim do mês: ${formatMoney(summary.projected_net_worth)}`);
}
