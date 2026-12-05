import { $, $$ } from "../core/dom.js";
import { escapeHtml } from "../core/format.js";
import { categoriesOf, loadLookups, state } from "../core/state.js";
import { createCategoryDialog } from "./dialog.js";

const LISTS = { expense: "#categories-expense", income: "#categories-income" };

const item = (category) => `
  <li class="clickable" data-id="${category.id}"><span class="dot" style="background:${escapeHtml(category.color)}"></span>${escapeHtml(category.name)}</li>`;

export async function render() {
  await loadLookups();
  Object.entries(LISTS).forEach(([type, selector]) => ($(selector).innerHTML = categoriesOf(type).map(item).join("")));
}

export function init() {
  const dialog = createCategoryDialog(render);
  $("#new-category").onclick = () => dialog.open();
  $$(Object.values(LISTS).join(",")).forEach((list) => list.addEventListener("click", (event) => {
    const li = event.target.closest("li");
    if (li) dialog.open(state.categories.find((c) => c.id === Number(li.dataset.id)));
  }));
}
