import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { vi } from "vitest";

const html = readFileSync(resolve(process.cwd(), "index.html"), "utf8");
const body = html.slice(html.indexOf("<body>") + 6, html.indexOf("</body>")).replace(/<script[\s\S]*?<\/script>/g, "");

export function resetPage() {
  document.body.innerHTML = body;
  vi.resetModules();
}

export const ACCOUNTS = [
  { id: 1, name: "Main bank", type: "checking", initial_balance: 10000, color: "#111111", active: 1, balance: 25050 },
  { id: 2, name: "Old card", type: "credit_card", initial_balance: 0, color: "#222222", active: 0, balance: -4000 },
  { id: 3, name: "Wallet", type: "cash", initial_balance: 0, color: "#333333", active: 1, balance: 0 },
];

export const CATEGORIES = [
  { id: 10, name: "Groceries", type: "expense", color: "#ff0000", monthly_budget: 50000 },
  { id: 11, name: "Transport", type: "expense", color: "#00ff00", monthly_budget: null },
  { id: 20, name: "Salary", type: "income", color: "#0000ff", monthly_budget: null },
];

export const fail = (status, detail) => ({ __fail: true, status, detail });

export function mockApi(routes = {}) {
  const calls = [];
  const fetch = vi.fn(async (url, options = {}) => {
    const method = options.method || "GET";
    const path = url.replace(/^\/api/, "");
    const body = options.body ? JSON.parse(options.body) : undefined;
    calls.push({ method, path, body, headers: options.headers });
    const key = `${method} ${path.split("?")[0]}`;
    if (!(key in routes)) throw new Error(`Unexpected request: ${key}`);
    const handler = routes[key];
    const result = typeof handler === "function" ? handler(body, path) : handler;
    if (result?.__fail) return { ok: false, status: result.status, json: async () => ({ detail: result.detail }) };
    return { ok: true, status: 200, json: async () => structuredClone(result ?? { ok: true }) };
  });
  vi.stubGlobal("fetch", fetch);
  return {
    calls,
    requests: (method, path) => calls.filter((c) => c.method === method && c.path.split("?")[0] === path),
  };
}

export const lookups = (extra = {}) => ({ "GET /accounts": ACCOUNTS, "GET /categories": CATEGORIES, ...extra });

const modules = import.meta.glob("../js/**/*.js");

export const load = (name) => modules[`../js/${name}.js`]();

export const $ = (selector) => document.querySelector(selector);

export const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

export async function submit(selector) {
  $(selector).dispatchEvent(new Event("submit", { cancelable: true }));
  await settle();
}

export async function click(target) {
  (typeof target === "string" ? $(target) : target).click();
  await settle();
}

export async function change(target, value) {
  const el = typeof target === "string" ? $(target) : target;
  if (el.type === "checkbox" || el.type === "radio") el.checked = value;
  else el.value = value;
  el.dispatchEvent(new Event("change", { bubbles: true }));
  await settle();
}

export const toastText = () => $("#toast").textContent;
