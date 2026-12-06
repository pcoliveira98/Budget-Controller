import { amountCell } from "../components/amount-cell.js";
import { categoryTag } from "../components/category-tag.js";
import { $ } from "../core/dom.js";
import { escapeHtml, formatDate } from "../core/format.js";

const RECURRING_MARK = '<span class="recurring-mark" title="Recorrente">↻</span>';

const row = (t) => `
  <tr data-id="${t.id}">
    <td>${formatDate(t.date)}</td>
    <td class="description">${t.recurring_id ? RECURRING_MARK : ""}${escapeHtml(t.description || "—")}</td>
    <td>${categoryTag(t.category_name, t.category_color)}</td>
    <td>${escapeHtml(t.account_name)}</td>
    ${amountCell(t.type, t.amount)}
  </tr>`;

export function renderTable(transactions) {
  $("#empty-transactions").hidden = transactions.length > 0;
  $("#transactions-table").innerHTML = transactions.map(row).join("");
}

export function onRowClick(callback) {
  $("#transactions-table").addEventListener("click", (event) => {
    const tr = event.target.closest("tr");
    if (tr) callback(Number(tr.dataset.id));
  });
}
