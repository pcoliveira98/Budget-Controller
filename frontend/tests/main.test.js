import { beforeEach, expect, it, vi } from "vitest";
import { $, click, fail, load, lookups, mockApi, settle, submit } from "./helpers.js";

const SUMMARY = { income: 0, expenses: 0, projected_income: 0, projected_expenses: 0, month_balance: 0, net_worth: 0,
                  projected_net_worth: 0, by_category: [], history: [], top_expenses: [] };
const USER = { id: 1, email: "me@example.com" };
const SIGNED_IN = { access_token: "access-1", user: USER };
const EXPIRED = fail(401, "Sessão expirada. Entre novamente.");

const reloadPage = vi.fn();

beforeEach(() => {
  reloadPage.mockClear();
  vi.doMock("../js/core/browser.js", () => ({ reloadPage }));
});

async function boot(routes) {
  const server = mockApi(lookups({ "GET /summary": SUMMARY, "POST /recurring/generate": { created: 0 }, ...routes }));
  await (await load("main")).ready;
  return server;
}

it("creates the recurring entries due before showing any data", async () => {
  const server = await boot({ "POST /auth/refresh": SIGNED_IN });

  const paths = server.calls.map((c) => `${c.method} ${c.path.split("?")[0]}`);
  expect(paths.indexOf("POST /recurring/generate")).toBeLessThan(paths.indexOf("GET /summary"));
  expect(server.requests("POST", "/recurring/generate")[0].body.today).toMatch(/^\d{4}-\d{2}-\d{2}$/);
});

it("still opens the app when creating recurring entries fails", async () => {
  await boot({ "POST /auth/refresh": SIGNED_IN, "POST /recurring/generate": fail(500, "Falha no servidor") });

  expect($("#app").hidden).toBe(false);
  expect($("#toast").textContent).toBe("Falha no servidor");
});

it("boots on the dashboard when a session exists and wires every tab", async () => {
  const server = await boot({ "POST /auth/refresh": SIGNED_IN, "GET /transactions": [], "GET /rules": [] });

  expect($("#app").hidden).toBe(false);
  expect($("#login-screen").hidden).toBe(true);
  expect($("#user-email").textContent).toBe("me@example.com");
  expect(server.requests("GET", "/summary")[0].headers.Authorization).toBe("Bearer access-1");
  expect($("#month-label").textContent).not.toBe("");

  await click('nav button[data-tab="transactions"]');
  expect($("#filter-account").options).toHaveLength(4);

  await click("#fab");
  expect($("#transaction-modal").open).toBe(true);

  await click('nav button[data-tab="rules"]');
  expect(server.requests("GET", "/rules")).toHaveLength(1);
});

it("shows only the login screen without a session and enters after signing in", async () => {
  const server = await boot({ "POST /auth/refresh": EXPIRED, "POST /auth/login": SIGNED_IN });

  expect($("#login-screen").hidden).toBe(false);
  expect($("#app").hidden).toBe(true);
  expect(document.activeElement).toBe($("#login-form").elements.email);
  expect(server.requests("GET", "/accounts")).toHaveLength(0);

  const form = $("#login-form").elements;
  form.email.value = "me@example.com";
  form.password.value = "secret-password";
  await submit("#login-form");
  await settle();

  expect($("#app").hidden).toBe(false);
  expect($("#login-screen").hidden).toBe(true);
  expect(server.requests("GET", "/summary")).toHaveLength(1);
});

it("returns to the login screen when the session ends while in use", async () => {
  let refreshes = 0;
  await boot({ "POST /auth/refresh": () => (++refreshes === 1 ? SIGNED_IN : EXPIRED), "GET /rules": EXPIRED });

  const { api } = await load("core/api");
  await expect(api("/rules")).rejects.toThrow("Sessão expirada");
  expect($("#login-screen").hidden).toBe(false);
  expect($("#app").hidden).toBe(true);
});

it("logs out on the server and reloads to drop the previous user's data", async () => {
  const server = await boot({ "POST /auth/refresh": SIGNED_IN, "POST /auth/logout": { ok: true } });

  await click("#logout");
  expect(server.requests("POST", "/auth/logout")).toHaveLength(1);
  expect(reloadPage).toHaveBeenCalledOnce();
});
