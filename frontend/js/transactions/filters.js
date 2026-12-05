import { options } from "../components/options.js";
import { $ } from "../core/dom.js";
import { state } from "../core/state.js";

const SEARCH_DELAY_MS = 250;

export function renderFilters() {
  const account = $("#filter-account");
  const category = $("#filter-category");
  account.innerHTML = options(state.accounts, { selected: account.value, placeholder: "Todas as contas" });
  category.innerHTML = options(state.categories, { selected: category.value, placeholder: "Todas as categorias" });
}

export function filterQuery(month) {
  const params = new URLSearchParams({ month });
  const values = {
    account_id: $("#filter-account").value,
    category_id: $("#filter-category").value,
    search: $("#filter-search").value.trim(),
  };
  Object.entries(values).filter(([, value]) => value).forEach(([key, value]) => params.set(key, value));
  return params.toString();
}

export function onFiltersChange(callback) {
  let timer;
  $("#filter-search").addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(callback, SEARCH_DELAY_MS);
  });
  $("#filter-account").onchange = callback;
  $("#filter-category").onchange = callback;
}
