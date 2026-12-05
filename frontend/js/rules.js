import { escapeHtml, option } from "./format.js";
import { loadLookups, state } from "./state.js";
import { $, api, toast } from "./ui.js";

const GROUPS = { expense: "Despesas", income: "Receitas" };

export async function renderRules() {
  await loadLookups();
  $("#rule-form").elements.category_id.innerHTML = Object.entries(GROUPS).map(([type, label]) => {
    const items = state.categories.filter((c) => c.type === type).map((c) => option(c.id, c.name)).join("");
    return `<optgroup label="${label}">${items}</optgroup>`;
  }).join("");
  const rules = await api("/rules");
  $("#empty-rules").hidden = rules.length > 0;
  $("#rules-list").innerHTML = rules.map((r) => `
    <li>
      <code>${escapeHtml(r.pattern)}</code><span class="arrow">→</span>
      <span class="tag"><span class="dot" style="background:${r.category_color}"></span>${escapeHtml(r.category_name)}</span>
      <button class="icon-button" data-delete="${r.id}" title="Excluir regra">×</button>
    </li>`).join("");
}

async function create(e) {
  e.preventDefault();
  const form = e.target.elements;
  try {
    await api("/rules", { method: "POST", body: { pattern: form.pattern.value.trim(), category_id: Number(form.category_id.value) } });
    form.pattern.value = "";
    toast("Regra criada");
    await renderRules();
  } catch (err) { toast(err.message); }
}

async function remove(e) {
  const id = e.target.dataset.delete;
  if (!id) return;
  await api(`/rules/${id}`, { method: "DELETE" });
  await renderRules();
}

async function applyRules() {
  const result = await api("/rules/apply", { method: "POST" });
  toast(result.updated ? `${result.updated} lançamentos categorizados` : "Nenhum lançamento sem categoria combinou com as regras");
}

export function initRules() {
  $("#rule-form").addEventListener("submit", create);
  $("#rules-list").addEventListener("click", remove);
  $("#rules-apply").onclick = applyRules;
}
