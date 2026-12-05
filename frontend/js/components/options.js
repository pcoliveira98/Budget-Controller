import { escapeHtml } from "../core/format.js";

const GROUP_LABELS = { expense: "Despesas", income: "Receitas" };

export const option = (value, label, selected = false) =>
  `<option value="${escapeHtml(value)}"${selected ? " selected" : ""}>${escapeHtml(label)}</option>`;

export function options(items, { selected = null, placeholder = null } = {}) {
  const first = placeholder === null ? "" : option("", placeholder);
  return first + items.map((item) => option(item.id, item.name, String(item.id) === String(selected))).join("");
}

export const categoryOptions = (categories, type, selected = null) =>
  options(categories.filter((c) => c.type === type), { selected, placeholder: "Sem categoria" });

export const groupedCategoryOptions = (categories) => Object.entries(GROUP_LABELS)
  .map(([type, label]) => `<optgroup label="${label}">${options(categories.filter((c) => c.type === type))}</optgroup>`)
  .join("");
