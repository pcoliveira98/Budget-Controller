import { api } from "../core/api.js";
import { $ } from "../core/dom.js";
import { refresh } from "../core/navigation.js";
import { loadLookups, state } from "../core/state.js";
import { openRecurring } from "../recurring/page.js";
import { createTransactionDialog } from "./dialog.js";
import { filterQuery, onFiltersChange, renderFilters } from "./filters.js";
import { onRowClick, renderTable } from "./table.js";

let transactions = [];

async function loadTransactions() {
  transactions = await api(`/transactions?${filterQuery(state.month)}`);
  renderTable(transactions);
}

export async function render() {
  await loadLookups();
  renderFilters();
  await loadTransactions();
}

export function init() {
  const dialog = createTransactionDialog(refresh);
  $("#new-transaction").onclick = () => dialog.open();
  $("#fab").onclick = () => dialog.open();
  onRowClick((id) => dialog.open(transactions.find((t) => t.id === id)), openRecurring);
  onFiltersChange(loadTransactions);
}
