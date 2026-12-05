import { entityDialog } from "../components/entity-dialog.js";
import { centsToInput, toCents } from "../core/format.js";

function fill(fields, account) {
  fields.name.value = account?.name || "";
  fields.type.value = account?.type || "checking";
  fields.initial_balance.value = account ? centsToInput(account.initial_balance) : "";
  fields.color.value = account?.color || "#4f7cff";
  fields.active.checked = account ? !!account.active : true;
}

const read = (fields) => ({
  name: fields.name.value.trim(),
  type: fields.type.value,
  initial_balance: toCents(fields.initial_balance.value),
  color: fields.color.value,
  active: fields.active.checked,
});

export const createAccountDialog = (onChange) => entityDialog({
  name: "account",
  resource: "/accounts",
  fill, read, onChange,
  messages: { saved: "Conta salva", deleted: "Conta excluída", confirmDelete: "Excluir esta conta?" },
});
