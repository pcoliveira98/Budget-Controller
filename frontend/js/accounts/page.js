import { $ } from "../core/dom.js";
import { loadLookups, state } from "../core/state.js";
import { accountCard } from "./account-card.js";
import { createAccountDialog } from "./dialog.js";

export async function render() {
  await loadLookups();
  $("#accounts-list").innerHTML = state.accounts.map(accountCard).join("");
}

export function init() {
  const dialog = createAccountDialog(render);
  $("#new-account").onclick = () => dialog.open();
  $("#accounts-list").addEventListener("click", (event) => {
    const card = event.target.closest(".account");
    if (card) dialog.open(state.accounts.find((a) => a.id === Number(card.dataset.id)));
  });
}
