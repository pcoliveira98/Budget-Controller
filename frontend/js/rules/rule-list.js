import { categoryTag } from "../components/category-tag.js";
import { $ } from "../core/dom.js";
import { escapeHtml } from "../core/format.js";

const item = (rule) => `
  <li>
    <code>${escapeHtml(rule.pattern)}</code><span class="arrow">→</span>
    ${categoryTag(rule.category_name, rule.category_color)}
    <button class="icon-button" data-delete="${rule.id}" title="Excluir regra">×</button>
  </li>`;

export function renderRuleList(rules) {
  $("#empty-rules").hidden = rules.length > 0;
  $("#rules-list").innerHTML = rules.map(item).join("");
}

export function onDeleteClick(callback) {
  $("#rules-list").addEventListener("click", (event) => {
    const id = event.target.dataset.delete;
    if (id) callback(Number(id));
  });
}
