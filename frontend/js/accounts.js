import { centsToInput, escapeHtml, formatMoney, toCents } from "./format.js";
import { loadLookups, state } from "./state.js";
import { $, api, toast } from "./ui.js";

const ACCOUNT_TYPES = {
  checking: "Conta corrente", savings: "Poupança", credit_card: "Cartão de crédito",
  cash: "Dinheiro", investment: "Investimento", crypto: "Cripto",
};
let editing = null;

export async function renderAccounts() {
  await loadLookups();
  $("#accounts-list").innerHTML = state.accounts.map((a) => `
    <div class="card account ${a.active ? "" : "inactive"}" data-id="${a.id}" style="--color:${a.color}">
      <span>${escapeHtml(a.name)} · ${ACCOUNT_TYPES[a.type] || escapeHtml(a.type)}${a.active ? "" : " (inativa)"}</span>
      <strong class="${a.balance < 0 ? "neg" : ""}">${formatMoney(a.balance)}</strong>
    </div>`).join("");
}

export function openAccount(a = null) {
  editing = a;
  const form = $("#account-form").elements;
  form.name.value = a?.name || "";
  form.type.value = a?.type || "checking";
  form.initial_balance.value = a ? centsToInput(a.initial_balance) : "";
  form.color.value = a?.color || "#4f7cff";
  form.active.checked = a ? !!a.active : true;
  $("#account-delete").hidden = !a;
  $("#account-modal").showModal();
}

async function save(e) {
  e.preventDefault();
  const form = e.target.elements;
  const body = {
    name: form.name.value.trim(), type: form.type.value, initial_balance: toCents(form.initial_balance.value),
    color: form.color.value, active: form.active.checked,
  };
  try {
    if (editing) await api(`/accounts/${editing.id}`, { method: "PUT", body });
    else await api("/accounts", { method: "POST", body });
    $("#account-modal").close();
    toast("Conta salva");
    await renderAccounts();
  } catch (err) { toast(err.message); }
}

async function remove() {
  if (!confirm("Excluir esta conta?")) return;
  try {
    await api(`/accounts/${editing.id}`, { method: "DELETE" });
    $("#account-modal").close();
    toast("Conta excluída");
    await renderAccounts();
  } catch (err) { toast(err.message); }
}

export function initAccounts() {
  $("#new-account").onclick = () => openAccount();
  $("#accounts-list").addEventListener("click", (e) => {
    const card = e.target.closest(".account");
    if (card) openAccount(state.accounts.find((a) => a.id == card.dataset.id));
  });
  $("#account-form").addEventListener("submit", save);
  $("#account-delete").onclick = remove;
}
