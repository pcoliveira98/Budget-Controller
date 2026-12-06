import { entityDialog } from "../components/entity-dialog.js";
import { categoryOptions, options } from "../components/options.js";
import { ask } from "../components/question.js";
import { $ } from "../core/dom.js";
import { centsToInput, formatDate, toCents, today } from "../core/format.js";
import { activeAccounts, state } from "../core/state.js";

function fillCategories(fields, type, selected = null) {
  fields.category_id.innerHTML = categoryOptions(state.categories, type, selected);
}

function fill(fields, r) {
  $("#recurring-title").textContent = r ? "Editar recorrência" : "Nova recorrência";
  $("#recurring-edit-hint").hidden = !r;
  const type = r?.type || "expense";
  fields.type.value = type;
  fields.amount.value = r ? centsToInput(r.amount) : "";
  fields.description.value = r?.description || "";
  fields.frequency.value = r?.frequency || "monthly";
  fields.start_date.value = r?.start_date || today();
  fields.end_date.value = r?.end_date || "";
  fields.account_id.innerHTML = options(activeAccounts(r?.account_id), { selected: r?.account_id });
  fillCategories(fields, type, r?.category_id);
}

const read = (fields) => ({
  type: fields.type.value,
  amount: toCents(fields.amount.value),
  description: fields.description.value.trim(),
  frequency: fields.frequency.value,
  start_date: fields.start_date.value,
  end_date: fields.end_date.value || null,
  account_id: Number(fields.account_id.value),
  category_id: fields.category_id.value ? Number(fields.category_id.value) : null,
});

function validate(body) {
  if (body.amount <= 0) return "Informe um valor maior que zero";
  if (!body.description) return "Informe uma descrição";
  if (!body.account_id) return "Cadastre uma conta primeiro";
  if (body.end_date && body.end_date < body.start_date) return "O último lançamento deve ser depois do primeiro";
  return null;
}

async function beforeSave(body, current) {
  const month = today().slice(0, 7);
  if (!current?.last_entry_date?.startsWith(month)) return body;
  const answer = await ask(current.frequency === "weekly"
    ? "Atualizar também os lançamentos deste mês que já foram criados?"
    : `Atualizar também o lançamento de ${formatDate(current.last_entry_date)}, que já foi criado?`);
  if (answer === null) return null;
  return answer ? { ...body, update_entries_from: `${month}-01` } : body;
}

export function createRecurringDialog(onChange) {
  const form = $("#recurring-form");
  form.querySelectorAll("input[name=type]").forEach((radio) =>
    radio.addEventListener("change", (event) => fillCategories(form.elements, event.target.value)));
  return entityDialog({
    name: "recurring",
    resource: "/recurring",
    fill, read, validate, beforeSave, onChange,
    messages: {
      saved: "Recorrência salva",
      deleted: "Recorrência excluída",
      confirmDelete: "Excluir esta recorrência? Os lançamentos já criados continuam.",
    },
  });
}
