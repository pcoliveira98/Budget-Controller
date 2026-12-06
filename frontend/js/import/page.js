import { options } from "../components/options.js";
import { api } from "../core/api.js";
import { $ } from "../core/dom.js";
import { activeAccounts, loadLookups, state } from "../core/state.js";
import { toast } from "../core/toast.js";
import { readFileAsBase64 } from "./file-reader.js";
import { readMapping, renderMappingPanel } from "./mapping-panel.js";
import { renderPreviewTable, renderSelectionSummary, selectedEntries, setAllChecked } from "./preview-table.js";

const current = { file: null, content: null, result: null };

const accountId = () => Number($("#import-account").value);

function hidePanels() {
  $("#import-preview").hidden = true;
  $("#import-mapping").hidden = true;
}

function reset() {
  Object.assign(current, { file: null, content: null, result: null });
  $("#import-file").value = "";
  hidePanels();
}

const updateSummary = () => renderSelectionSummary(current.result.entries, current.result.skipped);

async function loadPreview(mapping = null) {
  if (!current.file) return hidePanels();
  try {
    current.result = await api("/import/preview", {
      method: "POST",
      body: { account_id: accountId(), filename: current.file.name, content: current.content, mapping },
    });
  } catch (err) {
    hidePanels();
    return toast(err.message);
  }
  renderMappingPanel(current.result);
  renderPreviewTable(current.result.entries, state.categories);
  updateSummary();
}

async function commit() {
  const entries = selectedEntries(current.result.entries);
  if (!entries.length) return;
  const mapping = current.result.format === "csv" ? readMapping(current.result.mapping) : null;
  try {
    const result = await api("/import/commit", { method: "POST", body: { account_id: accountId(), entries, mapping } });
    toast(`${result.inserted} lançamentos importados`
      + (result.updated ? ` · ${result.updated} recorrentes atualizados` : "")
      + (result.ignored ? ` · ${result.ignored} ignorados` : ""));
    reset();
  } catch (err) {
    toast(err.message);
  }
}

async function chooseFile(event) {
  current.file = event.target.files[0] || null;
  current.content = current.file ? await readFileAsBase64(current.file) : null;
  await loadPreview();
}

export async function render() {
  await loadLookups();
  const select = $("#import-account");
  select.innerHTML = options(activeAccounts(), { selected: select.value });
}

export function init() {
  $("#import-file").addEventListener("change", chooseFile);
  $("#import-account").addEventListener("change", () => loadPreview());
  $("#map-apply").onclick = () => loadPreview(readMapping(current.result.mapping));
  $("#import-table").addEventListener("change", updateSummary);
  $("#import-check-all").addEventListener("change", (event) => {
    setAllChecked(event.target.checked);
    updateSummary();
  });
  $("#import-commit").onclick = commit;
}
