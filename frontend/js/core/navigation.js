import { $, $$ } from "./dom.js";
import { addMonths, monthLabel } from "./format.js";
import { state } from "./state.js";

const MONTHLY_TABS = ["dashboard", "transactions"];
const pages = {};

export const registerPages = (map) => Object.assign(pages, map);

export function refresh() {
  $("#month-label").textContent = monthLabel(state.month);
  $(".month-picker").style.visibility = MONTHLY_TABS.includes(state.tab) ? "visible" : "hidden";
  return pages[state.tab].render();
}

export function showTab(tab) {
  state.tab = tab;
  $$("nav button").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  $$(".tab").forEach((section) => (section.hidden = section.id !== "tab-" + tab));
  return refresh();
}

export function shiftMonth(delta) {
  state.month = addMonths(state.month, delta);
  return refresh();
}

export function initNavigation() {
  $$("nav button").forEach((button) => (button.onclick = () => showTab(button.dataset.tab)));
  $("#month-prev").onclick = () => shiftMonth(-1);
  $("#month-next").onclick = () => shiftMonth(1);
}
