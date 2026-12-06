import { $ } from "../core/dom.js";

/** Yes/no question. Resolves true or false, or null when closed with Escape. */
export function ask(message) {
  const modal = $("#question-modal");
  $("#question-text").textContent = message;
  return new Promise((resolve) => {
    const answer = (value) => {
      modal.close();
      resolve(value);
    };
    $("#question-yes").onclick = () => answer(true);
    $("#question-no").onclick = () => answer(false);
    modal.oncancel = () => resolve(null);
    modal.showModal();
  });
}
