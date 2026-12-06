import { api } from "../core/api.js";
import { downloadFile, reloadPage } from "../core/browser.js";
import { $ } from "../core/dom.js";
import { toast } from "../core/toast.js";

const CONFIRM_DELETE = "Excluir sua conta e todos os seus dados? Isso não pode ser desfeito.";

async function exportData() {
  try {
    const data = await api("/user/export");
    downloadFile(`budget-controller-${data.exported_at.slice(0, 10)}.json`, JSON.stringify(data, null, 2));
  } catch (err) {
    toast(err.message);
  }
}

async function deleteAccount(event) {
  event.preventDefault();
  const { password } = event.target.elements;
  if (!confirm(CONFIRM_DELETE)) return;
  try {
    await api("/user", { method: "DELETE", body: { password: password.value } });
  } catch (err) {
    password.value = "";
    return toast(err.message);
  }
  reloadPage();
}

export function initProfile() {
  const modal = $("#profile-modal");
  const form = $("#profile-form");
  $("#user-email").onclick = () => {
    form.reset();
    modal.showModal();
  };
  $("#profile-export").onclick = exportData;
  $("#profile-close").onclick = () => modal.close();
  form.addEventListener("submit", deleteAccount);
}
