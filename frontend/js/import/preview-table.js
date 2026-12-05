import { amountCell } from "../components/amount-cell.js";
import { categoryOptions } from "../components/options.js";
import { $, $$ } from "../core/dom.js";
import { escapeHtml, formatDate } from "../core/format.js";

function status(entry) {
  if (entry.duplicate) return "Já importado";
  if (entry.possible_duplicate) return "Possível duplicado";
  return "";
}

const row = (entry, index, categories) => `
  <tr data-index="${index}" class="${entry.duplicate ? "muted" : ""}">
    <td><input type="checkbox" class="import-check" ${status(entry) ? "" : "checked"}></td>
    <td>${formatDate(entry.date)}</td>
    <td class="description">${escapeHtml(entry.description || "—")}</td>
    <td><select class="import-category">${categoryOptions(categories, entry.type, entry.category_id)}</select></td>
    ${amountCell(entry.type, entry.amount)}
    <td>${status(entry) ? `<span class="badge">${status(entry)}</span>` : ""}</td>
  </tr>`;

export function renderPreviewTable(entries, categories) {
  $("#import-preview").hidden = false;
  $("#import-check-all").checked = true;
  $("#import-table").innerHTML = entries.map((entry, i) => row(entry, i, categories)).join("");
}

export function selectedEntries(entries) {
  return $$("#import-table tr")
    .filter((tr) => tr.querySelector(".import-check").checked)
    .map((tr) => {
      const { date, amount, type, description, external_id } = entries[tr.dataset.index];
      const category = tr.querySelector(".import-category").value;
      return { date, amount, type, description, external_id, category_id: category ? Number(category) : null };
    });
}

export function renderSelectionSummary(entries, skipped) {
  const duplicates = entries.filter((e) => e.duplicate).length;
  const selected = selectedEntries(entries).length;
  const parts = [`${entries.length} lançamentos no arquivo`];
  if (duplicates) parts.push(`${duplicates} já importados`);
  if (skipped) parts.push(`${skipped} linhas ignoradas`);
  $("#import-summary").textContent = parts.join(" · ");
  $("#import-commit").textContent = `Importar ${selected} selecionados`;
  $("#import-commit").disabled = selected === 0;
}

export function setAllChecked(checked) {
  $$(".import-check").forEach((checkbox) => (checkbox.checked = checked));
}
