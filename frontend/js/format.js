export const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

export const formatMoney = (cents) => brl.format((cents || 0) / 100);

export function toCents(text) {
  let s = String(text ?? "").replace(/[^\d,.-]/g, "");
  const negative = s.startsWith("-");
  s = s.replace(/-/g, "");
  const comma = s.lastIndexOf(",");
  const dot = s.lastIndexOf(".");
  let decimal = null;
  if (comma >= 0 && dot >= 0) decimal = comma > dot ? "," : ".";
  else if (comma >= 0) decimal = s.indexOf(",") === comma ? "," : null;
  else if (dot >= 0) {
    const isThousands = s.indexOf(".") !== dot || (s.length - dot - 1 === 3 && /[1-9]/.test(s.slice(0, dot)));
    decimal = isThousands ? null : ".";
  }
  const at = decimal ? s.lastIndexOf(decimal) : s.length;
  const number = `${s.slice(0, at).replace(/[,.]/g, "")}.${s.slice(at + 1)}`;
  const cents = Math.round(parseFloat(number) * 100) || 0;
  return negative ? -cents : cents;
}

export const centsToInput = (cents) => (cents / 100).toFixed(2).replace(".", ",");

const HTML_ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
export const escapeHtml = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => HTML_ESCAPES[c]);

export const pad = (n) => String(n).padStart(2, "0");

export const today = (now = new Date()) => `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;

export const formatDate = (iso) => iso.split("-").reverse().join("/");

export function monthLabel(month) {
  const [year, m] = month.split("-").map(Number);
  const label = new Date(year, m - 1, 1).toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
  return label.charAt(0).toUpperCase() + label.slice(1);
}

export function addMonths(month, delta) {
  const [year, m] = month.split("-").map(Number);
  const d = new Date(year, m - 1 + delta, 1);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
}

export const option = (value, label) => `<option value="${value}">${escapeHtml(label)}</option>`;
