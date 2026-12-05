import { escapeHtml, formatMoney } from "../core/format.js";

export const ACCOUNT_TYPES = {
  checking: "Conta corrente", savings: "Poupança", credit_card: "Cartão de crédito",
  cash: "Dinheiro", investment: "Investimento", crypto: "Cripto",
};

export const accountCard = (account) => `
  <div class="card account ${account.active ? "" : "inactive"}" data-id="${account.id}" style="--color:${escapeHtml(account.color)}">
    <span>${escapeHtml(account.name)} · ${escapeHtml(ACCOUNT_TYPES[account.type] || account.type)}${account.active ? "" : " (inativa)"}</span>
    <strong class="${account.balance < 0 ? "neg" : ""}">${formatMoney(account.balance)}</strong>
  </div>`;
