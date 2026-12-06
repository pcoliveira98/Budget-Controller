import { amountCell } from "../components/amount-cell.js";
import { categoryTag } from "../components/category-tag.js";
import { $ } from "../core/dom.js";
import { escapeHtml, formatDate } from "../core/format.js";

const RECURRING_MARK = '<span class="recurring-mark" title="Recorrente">↻</span>';
const PROJECTED_TAG = '<span class="projected-tag">previsto</span>';

const rowAttributes = (t) => t.projected
  ? `class="projected" data-recurring-id="${t.recurring_id}" title="Previsto pela recorrência. Clique para editá-la."`
  : `data-id="${t.id}"`;

const row = (t) => `
  <tr ${rowAttributes(t)}>
    <td>${formatDate(t.date)}</td>
    <td class="description">${t.recurring_id ? RECURRING_MARK : ""}${escapeHtml(t.description || "—")}${t.projected ? PROJECTED_TAG : ""}</td>
    <td>${categoryTag(t.category_name, t.category_color)}</td>
    <td>${escapeHtml(t.account_name)}</td>
    ${amountCell(t.type, t.amount)}
  </tr>`;

export function renderTable(transactions) {
  $("#empty-transactions").hidden = transactions.length > 0;
  $("#transactions-table").innerHTML = transactions.map(row).join("");
}

export function onRowClick(onEntry, onProjected) {
  $("#transactions-table").addEventListener("click", (event) => {
    const tr = event.target.closest("tr");
    if (!tr) return;
    if (tr.dataset.recurringId) onProjected(Number(tr.dataset.recurringId));
    else onEntry(Number(tr.dataset.id));
  });
}
