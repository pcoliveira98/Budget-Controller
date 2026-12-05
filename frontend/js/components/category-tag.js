import { escapeHtml } from "../core/format.js";

const UNCATEGORIZED_COLOR = "#a1a1aa";

export const categoryTag = (name, color) =>
  `<span class="tag"><span class="dot" style="background:${escapeHtml(color || UNCATEGORIZED_COLOR)}"></span>${escapeHtml(name || "Sem categoria")}</span>`;
