import { addMonths, monthLabel } from "./format.js";
import { state } from "./state.js";
import { $ } from "./ui.js";

const MONTHLY_TABS = ["dashboard", "transactions"];
const renderers = {};

export const registerTabs = (map) => Object.assign(renderers, map);

export function refresh() {
  $("#month-label").textContent = monthLabel(state.month);
  $(".month-picker").style.visibility = MONTHLY_TABS.includes(state.tab) ? "visible" : "hidden";
  return renderers[state.tab]();
}

export function showTab(tab) {
  state.tab = tab;
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".tab").forEach((s) => (s.hidden = s.id !== "tab-" + tab));
  return refresh();
}

export function shiftMonth(delta) {
  state.month = addMonths(state.month, delta);
  return refresh();
}

export function initNavigation() {
  document.querySelectorAll("nav button").forEach((button) => (button.onclick = () => showTab(button.dataset.tab)));
  $("#month-prev").onclick = () => shiftMonth(-1);
  $("#month-next").onclick = () => shiftMonth(1);
  document.querySelectorAll("dialog .cancel").forEach((button) => (button.onclick = () => button.closest("dialog").close()));
}
