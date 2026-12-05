import { escapeHtml } from "../core/format.js";

export const emptyState = (message) => `<p class="empty">${escapeHtml(message)}</p>`;
