import { emptyState } from "../components/empty-state.js";
import { $ } from "../core/dom.js";
import { escapeHtml, formatMoney } from "../core/format.js";

const bar = (category, share) => `
  <li><div class="row"><span>${escapeHtml(category.name)}</span><span>${formatMoney(category.total)} · ${Math.round(share)}%</span></div>
  <div class="track"><div class="fill" style="width:${share}%;background:${escapeHtml(category.color)}"></div></div></li>`;

export function renderCategoryBars(byCategory, totalExpenses) {
  const total = totalExpenses || 1;
  $("#category-bars").innerHTML = byCategory.map((c) => bar(c, (c.total / total) * 100)).join("") || emptyState("Sem despesas.");
}
