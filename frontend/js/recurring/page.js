import { api } from "../core/api.js";
import { $ } from "../core/dom.js";
import { today } from "../core/format.js";
import { loadLookups } from "../core/state.js";
import { toast } from "../core/toast.js";
import { createRecurringDialog } from "./dialog.js";
import { onRowClick, renderTable } from "./table.js";

let items = [];

// The browser's date decides what is due, since the server runs in UTC.
export async function generateDue() {
  const { created } = await api("/recurring/generate", { method: "POST", body: { today: today() } });
  return created;
}

export async function render() {
  await loadLookups();
  items = await api("/recurring");
  renderTable(items);
}

async function afterChange() {
  const created = await generateDue();
  if (created) toast(created === 1 ? "1 lançamento criado" : `${created} lançamentos criados`);
  await render();
}

export function init() {
  const dialog = createRecurringDialog(afterChange);
  $("#new-recurring").onclick = () => dialog.open();
  onRowClick((id) => dialog.open(items.find((r) => r.id === id)));
}
