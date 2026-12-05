import * as accounts from "./accounts/page.js";
import * as categories from "./categories/page.js";
import { initNavigation, refresh, registerPages } from "./core/navigation.js";
import { loadLookups } from "./core/state.js";
import * as dashboard from "./dashboard/page.js";
import * as importPage from "./import/page.js";
import * as rules from "./rules/page.js";
import * as transactions from "./transactions/page.js";

const pages = { dashboard, transactions, accounts, categories, import: importPage, rules };

registerPages(pages);
initNavigation();
Object.values(pages).forEach((page) => page.init?.());

export const ready = loadLookups().then(refresh);
