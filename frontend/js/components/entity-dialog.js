import { api } from "../core/api.js";
import { $ } from "../core/dom.js";
import { toast } from "../core/toast.js";

/**
 * Create/edit/delete dialog bound to #<name>-modal, #<name>-form and #<name>-delete.
 * Callers only describe how to fill the form, read it back and validate it.
 * `beforeSave` may add to the body, or return null to cancel saving.
 */
export function entityDialog({ name, resource, fill, read, validate = () => null, beforeSave = (body) => body,
                               messages, onChange }) {
  const modal = $(`#${name}-modal`);
  const form = $(`#${name}-form`);
  const deleteButton = $(`#${name}-delete`);
  let current = null;

  async function run(request, message) {
    try {
      await request();
      modal.close();
      toast(message);
      await onChange();
    } catch (err) {
      toast(err.message);
    }
  }

  async function save(event) {
    event.preventDefault();
    const fields = read(form.elements, current);
    const error = validate(fields);
    if (error) return toast(error);
    const body = await beforeSave(fields, current);
    if (!body) return;
    const request = current
      ? () => api(`${resource}/${current.id}`, { method: "PUT", body })
      : () => api(resource, { method: "POST", body });
    return run(request, messages.saved);
  }

  function remove() {
    if (!confirm(messages.confirmDelete)) return;
    return run(() => api(`${resource}/${current.id}`, { method: "DELETE" }), messages.deleted);
  }

  form.addEventListener("submit", save);
  deleteButton.onclick = remove;
  form.querySelector(".cancel").onclick = () => modal.close();

  return {
    open(item = null) {
      current = item;
      deleteButton.hidden = !item;
      fill(form.elements, item);
      modal.showModal();
    },
  };
}
