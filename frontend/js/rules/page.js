import { groupedCategoryOptions } from "../components/options.js";
import { api } from "../core/api.js";
import { $ } from "../core/dom.js";
import { loadLookups, state } from "../core/state.js";
import { toast } from "../core/toast.js";
import { onDeleteClick, renderRuleList } from "./rule-list.js";

export async function render() {
  await loadLookups();
  $("#rule-form").elements.category_id.innerHTML = groupedCategoryOptions(state.categories);
  renderRuleList(await api("/rules"));
}

async function create(event) {
  event.preventDefault();
  const fields = event.target.elements;
  try {
    await api("/rules", { method: "POST", body: { pattern: fields.pattern.value.trim(), category_id: Number(fields.category_id.value) } });
    fields.pattern.value = "";
    toast("Regra criada");
    await render();
  } catch (err) {
    toast(err.message);
  }
}

async function remove(id) {
  await api(`/rules/${id}`, { method: "DELETE" });
  await render();
}

async function applyToUncategorized() {
  const { updated } = await api("/rules/apply", { method: "POST" });
  toast(updated ? `${updated} lançamentos categorizados` : "Nenhum lançamento sem categoria combinou com as regras");
}

export function init() {
  $("#rule-form").addEventListener("submit", create);
  onDeleteClick(remove);
  $("#rules-apply").onclick = applyToUncategorized;
}
