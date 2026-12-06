import { emptyState } from "../components/empty-state.js";
import { $ } from "../core/dom.js";
import { escapeHtml, formatDate, formatMoney } from "../core/format.js";

const item = (expense) => `
  <li><div><div>${escapeHtml(expense.description || "(sem descrição)")}${expense.projected ? '<span class="projected-tag">previsto</span>' : ""}</div>
  <small>${formatDate(expense.date)} · ${escapeHtml(expense.category_name || "Sem categoria")}</small></div>
  <span class="amount neg">${formatMoney(expense.amount)}</span></li>`;

export function renderTopExpenses(expenses) {
  $("#top-expenses").innerHTML = expenses.map(item).join("") || emptyState("Sem despesas.");
}
