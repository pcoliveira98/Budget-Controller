import { option, today } from "./format.js";
import { $, api } from "./ui.js";

export const state = { month: today().slice(0, 7), tab: "dashboard", accounts: [], categories: [] };

export async function loadLookups() {
  [state.accounts, state.categories] = await Promise.all([api("/accounts"), api("/categories")]);
  $("#filter-account").innerHTML = option("", "Todas as contas") + state.accounts.map((a) => option(a.id, a.name)).join("");
  $("#filter-category").innerHTML = option("", "Todas as categorias") + state.categories.map((c) => option(c.id, c.name)).join("");
  $("#transaction-form").elements.account_id.innerHTML = state.accounts.filter((a) => a.active).map((a) => option(a.id, a.name)).join("");
}
