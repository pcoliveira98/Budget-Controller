import { entityDialog } from "../components/entity-dialog.js";
import { categoryOptions, options } from "../components/options.js";
import { $ } from "../core/dom.js";
import { centsToInput, toCents, today } from "../core/format.js";
import { activeAccounts, state } from "../core/state.js";

function defaultDate() {
  return today().startsWith(state.month) ? today() : `${state.month}-01`;
}

function fillCategories(fields, type, selected = null) {
  fields.category_id.innerHTML = categoryOptions(state.categories, type, selected);
}

function fill(fields, t) {
  $("#transaction-title").textContent = t ? "Editar lançamento" : "Novo lançamento";
  const type = t?.type || "expense";
  fields.type.value = type;
  fields.amount.value = t ? centsToInput(t.amount) : "";
  fields.description.value = t?.description || "";
  fields.date.value = t?.date || defaultDate();
  fields.account_id.innerHTML = options(activeAccounts(t?.account_id), { selected: t?.account_id });
  fillCategories(fields, type, t?.category_id);
}

const read = (fields) => ({
  type: fields.type.value,
  amount: toCents(fields.amount.value),
  description: fields.description.value.trim(),
  date: fields.date.value,
  account_id: Number(fields.account_id.value),
  category_id: fields.category_id.value ? Number(fields.category_id.value) : null,
});

function validate(body) {
  if (body.amount <= 0) return "Informe um valor maior que zero";
  if (!body.account_id) return "Cadastre uma conta primeiro";
  return null;
}

export function createTransactionDialog(onChange) {
  const form = $("#transaction-form");
  form.querySelectorAll("input[name=type]").forEach((radio) =>
    radio.addEventListener("change", (event) => fillCategories(form.elements, event.target.value)));
  return entityDialog({
    name: "transaction",
    resource: "/transactions",
    fill, read, validate, onChange,
    messages: { saved: "Lançamento salvo", deleted: "Lançamento excluído", confirmDelete: "Excluir este lançamento?" },
  });
}
