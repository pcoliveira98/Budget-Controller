import { escapeHtml, formatDate, formatMoney, option } from "./format.js";
import { loadLookups, state } from "./state.js";
import { $, api, toast } from "./ui.js";

const importState = { file: null, content: null, result: null };

function categoryOptions(type, selectedId) {
  return option("", "Sem categoria") + state.categories
    .filter((c) => c.type === type)
    .map((c) => `<option value="${c.id}" ${c.id === selectedId ? "selected" : ""}>${escapeHtml(c.name)}</option>`)
    .join("");
}

export async function renderImport() {
  await loadLookups();
  const select = $("#import-account");
  const current = select.value;
  select.innerHTML = state.accounts.filter((a) => a.active).map((a) => option(a.id, a.name)).join("");
  if (current) select.value = current;
}

export function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

export function currentMapping() {
  const mapping = { ...importState.result.mapping };
  document.querySelectorAll("[data-map]").forEach((select) => {
    if (select.value === "") delete mapping[select.dataset.map];
    else mapping[select.dataset.map] = Number(select.value);
  });
  mapping.date_format = $("#map-date-format").value;
  mapping.invert = $("#map-invert").checked;
  return mapping;
}

function hidePanels() {
  $("#import-preview").hidden = true;
  $("#import-mapping").hidden = true;
}

export async function loadPreview(mapping = null) {
  if (!importState.file) return;
  try {
    importState.result = await api("/import/preview", {
      method: "POST",
      body: { account_id: Number($("#import-account").value), filename: importState.file.name, content: importState.content, mapping },
    });
  } catch (err) {
    hidePanels();
    return toast(err.message);
  }
  renderMapping();
  renderPreview();
}

function renderMapping() {
  const { format, columns, mapping } = importState.result;
  $("#import-mapping").hidden = format !== "csv";
  if (format !== "csv") return;
  const columnOptions = option("", "—") + columns.map((name, i) => option(i, name || `Coluna ${i + 1}`)).join("");
  document.querySelectorAll("[data-map]").forEach((select) => {
    select.innerHTML = columnOptions;
    select.value = mapping[select.dataset.map] ?? "";
  });
  $("#map-date-format").value = mapping.date_format || "auto";
  $("#map-invert").checked = !!mapping.invert;
}

function renderPreview() {
  const { entries } = importState.result;
  $("#import-preview").hidden = false;
  $("#import-check-all").checked = true;
  $("#import-table").innerHTML = entries.map((e, i) => {
    const status = e.duplicate ? "Já importado" : e.possible_duplicate ? "Possível duplicado" : "";
    return `
      <tr data-index="${i}" class="${e.duplicate ? "muted" : ""}">
        <td><input type="checkbox" class="import-check" ${e.duplicate || e.possible_duplicate ? "" : "checked"}></td>
        <td>${formatDate(e.date)}</td>
        <td class="description">${escapeHtml(e.description || "—")}</td>
        <td><select class="import-category">${categoryOptions(e.type, e.category_id)}</select></td>
        <td class="right ${e.type === "income" ? "pos" : "neg"}">${e.type === "income" ? "+" : "−"} ${formatMoney(e.amount)}</td>
        <td>${status ? `<span class="badge">${status}</span>` : ""}</td>
      </tr>`;
  }).join("");
  updateImportSummary();
}

export function selectedEntries() {
  return [...document.querySelectorAll("#import-table tr")]
    .filter((row) => row.querySelector(".import-check").checked)
    .map((row) => {
      const e = importState.result.entries[row.dataset.index];
      const category = row.querySelector(".import-category").value;
      return {
        date: e.date, amount: e.amount, type: e.type, description: e.description,
        external_id: e.external_id, category_id: category ? Number(category) : null,
      };
    });
}

function updateImportSummary() {
  const { entries, skipped } = importState.result;
  const duplicates = entries.filter((e) => e.duplicate).length;
  const selected = selectedEntries().length;
  const parts = [`${entries.length} lançamentos no arquivo`];
  if (duplicates) parts.push(`${duplicates} já importados`);
  if (skipped) parts.push(`${skipped} linhas ignoradas`);
  $("#import-summary").textContent = parts.join(" · ");
  $("#import-commit").textContent = `Importar ${selected} selecionados`;
  $("#import-commit").disabled = selected === 0;
}

async function commit() {
  const entries = selectedEntries();
  if (!entries.length) return;
  const mapping = importState.result.format === "csv" ? currentMapping() : null;
  try {
    const result = await api("/import/commit", {
      method: "POST", body: { account_id: Number($("#import-account").value), entries, mapping },
    });
    toast(`${result.inserted} lançamentos importados` + (result.ignored ? ` · ${result.ignored} ignorados` : ""));
    Object.assign(importState, { file: null, content: null, result: null });
    $("#import-file").value = "";
    hidePanels();
  } catch (err) { toast(err.message); }
}

export function initImport() {
  $("#import-file").addEventListener("change", async (e) => {
    importState.file = e.target.files[0] || null;
    importState.content = importState.file ? await readFileAsBase64(importState.file) : null;
    if (!importState.file) hidePanels();
    await loadPreview();
  });
  $("#import-account").addEventListener("change", () => loadPreview());
  $("#map-apply").onclick = () => loadPreview(currentMapping());
  $("#import-table").addEventListener("change", updateImportSummary);
  $("#import-check-all").addEventListener("change", (e) => {
    document.querySelectorAll(".import-check").forEach((c) => (c.checked = e.target.checked));
    updateImportSummary();
  });
  $("#import-commit").onclick = commit;
}
