import { initAccounts, renderAccounts } from "./accounts.js";
import { initCategories, renderCategories } from "./categories.js";
import { renderDashboard } from "./dashboard.js";
import { initImport, renderImport } from "./import.js";
import { initNavigation, refresh, registerTabs } from "./navigation.js";
import { initRules, renderRules } from "./rules.js";
import { loadLookups } from "./state.js";
import { initTransactions, renderTransactions } from "./transactions.js";

registerTabs({
  dashboard: renderDashboard, transactions: renderTransactions, accounts: renderAccounts,
  categories: renderCategories, import: renderImport, rules: renderRules,
});
[initNavigation, initTransactions, initAccounts, initCategories, initImport, initRules].forEach((init) => init());

export const ready = loadLookups().then(refresh);
