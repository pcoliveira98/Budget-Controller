import { entityDialog } from "../components/entity-dialog.js";

function fill(fields, category) {
  fields.name.value = category?.name || "";
  fields.type.value = category?.type || "expense";
  fields.color.value = category?.color || "#888888";
}

const read = (fields, category) => ({
  name: fields.name.value.trim(),
  type: fields.type.value,
  color: fields.color.value,
  monthly_budget: category?.monthly_budget ?? null,
});

export const createCategoryDialog = (onChange) => entityDialog({
  name: "category",
  resource: "/categories",
  fill, read, onChange,
  messages: {
    saved: "Categoria salva",
    deleted: "Categoria excluída",
    confirmDelete: "Excluir esta categoria? Os lançamentos dela ficarão 'Sem categoria'.",
  },
});
