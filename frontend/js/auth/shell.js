import { $ } from "../core/dom.js";

export function showLogin() {
  $("#app").hidden = true;
  $("#login-screen").hidden = false;
  $("#login-form").elements.email.focus();
}

export function showApp(user) {
  $("#user-email").textContent = user.email;
  $("#login-screen").hidden = true;
  $("#app").hidden = false;
}
