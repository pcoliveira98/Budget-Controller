import { amountCell } from "../components/amount-cell.js";
import { categoryTag } from "../components/category-tag.js";
import { $ } from "../core/dom.js";
import { escapeHtml, formatDate, pad } from "../core/format.js";

const WEEKDAYS = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"];

export function frequencyLabel({ frequency, start_date }) {
  const [year, month, day] = start_date.split("-").map(Number);
  if (frequency === "weekly") return `Semanal, ${WEEKDAYS[new Date(year, month - 1, day).getDay()]}`;
  if (frequency === "yearly") return `Anual, ${pad(day)}/${pad(month)}`;
  return `Mensal, dia ${day}`;
}

const row = (r) => `
  <tr data-id="${r.id}">
    <td class="description">${escapeHtml(r.description)}</td>
    <td>${frequencyLabel(r)}</td>
    <td>${r.next_date ? formatDate(r.next_date) : "Encerrada"}</td>
    <td>${categoryTag(r.category_name, r.category_color)}</td>
    <td>${escapeHtml(r.account_name)}</td>
    ${amountCell(r.type, r.amount)}
  </tr>`;

export function renderTable(items) {
  $("#empty-recurring").hidden = items.length > 0;
  $("#recurring-table").innerHTML = items.map(row).join("");
}

export function onRowClick(callback) {
  $("#recurring-table").addEventListener("click", (event) => {
    const tr = event.target.closest("tr");
    if (tr) callback(Number(tr.dataset.id));
  });
}
