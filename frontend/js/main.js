import * as accounts from "./accounts/page.js";
import { initLoginScreen } from "./auth/login-screen.js";
import { showApp, showLogin } from "./auth/shell.js";
import * as categories from "./categories/page.js";
import { setUnauthorizedHandler } from "./core/api.js";
import { reloadPage } from "./core/browser.js";
import { $ } from "./core/dom.js";
import { initNavigation, refresh, registerPages } from "./core/navigation.js";
import { currentUser, logout, refreshSession } from "./core/session.js";
import { loadLookups } from "./core/state.js";
import * as dashboard from "./dashboard/page.js";
import * as importPage from "./import/page.js";
import { toast } from "./core/toast.js";
import { initProfile } from "./profile/dialog.js";
import * as recurring from "./recurring/page.js";
import * as rules from "./rules/page.js";
import * as transactions from "./transactions/page.js";

const pages = { dashboard, transactions, recurring, accounts, categories, import: importPage, rules };

async function enter() {
  showApp(currentUser());
  await recurring.generateDue().catch((err) => toast(err.message));
  await loadLookups();
  await refresh();
}

// Reloading drops every piece of the previous user's data from memory and from the page.
async function leave() {
  await logout();
  reloadPage();
}

registerPages(pages);
initNavigation();
Object.values(pages).forEach((page) => page.init?.());
initProfile();
initLoginScreen(enter);
setUnauthorizedHandler(showLogin);
$("#logout").onclick = leave;

export const ready = refreshSession().then((user) => (user ? enter() : showLogin()));
