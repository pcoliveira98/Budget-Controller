import { escapeHtml } from "./format.js";
import { loadLookups, state } from "./state.js";
import { $, api, toast } from "./ui.js";

let editing = null;

export async function renderCategories() {
  await loadLookups();
  const item = (c) => `<li class="clickable" data-id="${c.id}"><span class="dot" style="background:${c.color}"></span>${escapeHtml(c.name)}</li>`;
  $("#categories-expense").innerHTML = state.categories.filter((c) => c.type === "expense").map(item).join("");
  $("#categories-income").innerHTML = state.categories.filter((c) => c.type === "income").map(item).join("");
}

export function openCategory(c = null) {
  editing = c;
  const form = $("#category-form").elements;
  form.name.value = c?.name || "";
  form.type.value = c?.type || "expense";
  form.color.value = c?.color || "#888888";
  $("#category-delete").hidden = !c;
  $("#category-modal").showModal();
}

async function save(e) {
  e.preventDefault();
  const form = e.target.elements;
  const body = {
    name: form.name.value.trim(), type: form.type.value, color: form.color.value,
    monthly_budget: editing?.monthly_budget ?? null,
  };
  try {
    if (editing) await api(`/categories/${editing.id}`, { method: "PUT", body });
    else await api("/categories", { method: "POST", body });
    $("#category-modal").close();
    toast("Categoria salva");
    await renderCategories();
  } catch (err) { toast(err.message); }
}

async function remove() {
  if (!confirm("Excluir esta categoria? Os lançamentos dela ficarão 'Sem categoria'.")) return;
  await api(`/categories/${editing.id}`, { method: "DELETE" });
  $("#category-modal").close();
  toast("Categoria excluída");
  await renderCategories();
}

export function initCategories() {
  $("#new-category").onclick = () => openCategory();
  ["#categories-expense", "#categories-income"].forEach((selector) => $(selector).addEventListener("click", (e) => {
    const li = e.target.closest("li");
    if (li) openCategory(state.categories.find((c) => c.id == li.dataset.id));
  }));
  $("#category-form").addEventListener("submit", save);
  $("#category-delete").onclick = remove;
}
