import { api } from "./api.js";
import { today } from "./format.js";

export const state = { month: today().slice(0, 7), tab: "dashboard", accounts: [], categories: [] };

export async function loadLookups() {
  [state.accounts, state.categories] = await Promise.all([api("/accounts"), api("/categories")]);
}

export const activeAccounts = (keepId = null) => state.accounts.filter((a) => a.active || a.id === keepId);

export const categoriesOf = (type) => state.categories.filter((c) => c.type === type);
