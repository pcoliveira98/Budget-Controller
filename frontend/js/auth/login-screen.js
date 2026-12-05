import { $ } from "../core/dom.js";
import { login, register } from "../core/session.js";
import { toast } from "../core/toast.js";

const MIN_PASSWORD = 8;

const MODES = {
  login: { title: "Entrar", toggle: "Criar uma conta", autocomplete: "current-password", submit: login },
  register: { title: "Criar conta", toggle: "Já tenho conta", autocomplete: "new-password", submit: register },
};

let mode = "login";

function setMode(next) {
  mode = next;
  const { title, toggle, autocomplete } = MODES[mode];
  $("#login-title").textContent = title;
  $("#login-submit").textContent = title;
  $("#login-toggle").textContent = toggle;
  $("#login-form").elements.password.setAttribute("autocomplete", autocomplete);
}

function validate(password) {
  if (mode === "register" && password.length < MIN_PASSWORD) return `A senha precisa ter pelo menos ${MIN_PASSWORD} caracteres`;
  return null;
}

export function initLoginScreen(onSignedIn) {
  const form = $("#login-form");
  setMode("login");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const credentials = { email: form.elements.email.value.trim(), password: form.elements.password.value };
    const error = validate(credentials.password);
    if (error) return toast(error);
    try {
      await MODES[mode].submit(credentials);
      form.reset();
      await onSignedIn();
    } catch (err) {
      toast(err.message);
    }
  });
  $("#login-toggle").onclick = () => setMode(mode === "login" ? "register" : "login");
}
