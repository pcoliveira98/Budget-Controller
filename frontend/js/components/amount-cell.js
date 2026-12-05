import { formatMoney } from "../core/format.js";

export const amountCell = (type, cents) => type === "income"
  ? `<td class="right pos">+ ${formatMoney(cents)}</td>`
  : `<td class="right neg">− ${formatMoney(cents)}</td>`;
