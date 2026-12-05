import { centsToInput, escapeHtml, formatDate, formatMoney, option, toCents, today } from "./format.js";
import { refresh } from "./navigation.js";
import { state } from "./state.js";
import { $, api, toast } from "./ui.js";

let transactions = [];
let editing = null;
let searchTimer;

export async function renderTransactions() {
  const params = new URLSearchParams({ month: state.month });
  if ($("#filter-account").value) params.set("account_id", $("#filter-account").value);
  if ($("#filter-category").value) params.set("category_id", $("#filter-category").value);
  if ($("#filter-search").value.trim()) params.set("search", $("#filter-search").value.trim());
  transactions = await api(`/transactions?${params}`);
  $("#empty-transactions").hidden = transactions.length > 0;
  $("#transactions-table").innerHTML = transactions.map((t) => `
    <tr data-id="${t.id}">
      <td>${formatDate(t.date)}</td>
      <td class="description">${escapeHtml(t.description || "—")}</td>
      <td><span class="tag"><span class="dot" style="background:${t.category_color || "#a1a1aa"}"></span>${escapeHtml(t.category_name || "Sem categoria")}</span></td>
      <td>${escapeHtml(t.account_name)}</td>
      <td class="right ${t.type === "income" ? "pos" : "neg"}">${t.type === "income" ? "+" : "−"} ${formatMoney(t.amount)}</td>
    </tr>`).join("");
}

export function fillCategorySelect(type, selectedId) {
  const select = $("#transaction-form").elements.category_id;
  select.innerHTML = option("", "Sem categoria") + state.categories
    .filter((c) => c.type === type).map((c) => option(c.id, c.name)).join("");
  select.value = selectedId ?? "";
}

export function openTransaction(t = null) {
  editing = t;
  const form = $("#transaction-form").elements;
  $("#transaction-title").textContent = t ? "Editar lançamento" : "Novo lançamento";
  $("#transaction-delete").hidden = !t;
  const type = t?.type || "expense";
  form.type.value = type;
  form.amount.value = t ? centsToInput(t.amount) : "";
  form.description.value = t?.description || "";
  form.date.value = t?.date || (today().startsWith(state.month) ? today() : state.month + "-01");
  fillCategorySelect(type, t?.category_id);
  if (t) form.account_id.value = t.account_id;
  $("#transaction-modal").showModal();
  form.amount.focus();
}

async function save(e) {
  e.preventDefault();
  const form = e.target.elements;
  const body = {
    type: form.type.value,
    amount: toCents(form.amount.value),
    description: form.description.value.trim(),
    date: form.date.value,
    account_id: Number(form.account_id.value),
    category_id: form.category_id.value ? Number(form.category_id.value) : null,
  };
  if (body.amount <= 0) return toast("Informe um valor maior que zero");
  if (!body.account_id) return toast("Cadastre uma conta primeiro");
  try {
    if (editing) await api(`/transactions/${editing.id}`, { method: "PUT", body });
    else await api("/transactions", { method: "POST", body });
    $("#transaction-modal").close();
    toast("Lançamento salvo");
    await refresh();
  } catch (err) { toast(err.message); }
}

async function remove() {
  if (!confirm("Excluir este lançamento?")) return;
  await api(`/transactions/${editing.id}`, { method: "DELETE" });
  $("#transaction-modal").close();
  toast("Lançamento excluído");
  await refresh();
}

export function initTransactions() {
  $("#transactions-table").addEventListener("click", (e) => {
    const row = e.target.closest("tr");
    if (row) openTransaction(transactions.find((t) => t.id == row.dataset.id));
  });
  $("#filter-search").addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(renderTransactions, 250);
  });
  $("#filter-account").onchange = renderTransactions;
  $("#filter-category").onchange = renderTransactions;
  $("#new-transaction").onclick = () => openTransaction();
  $("#fab").onclick = () => openTransaction();
  $("#transaction-form").querySelectorAll("input[name=type]").forEach((radio) =>
    radio.addEventListener("change", (e) => fillCategorySelect(e.target.value)));
  $("#transaction-form").addEventListener("submit", save);
  $("#transaction-delete").onclick = remove;
}
