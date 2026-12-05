import { expect, it } from "vitest";
import { $, click, load, lookups, mockApi } from "./helpers.js";

const SUMMARY = { income: 0, expenses: 0, month_balance: 0, net_worth: 0, by_category: [], history: [], top_expenses: [] };

it("boots on the dashboard and wires every tab", async () => {
  const server = mockApi(lookups({ "GET /summary": SUMMARY, "GET /transactions": [], "GET /rules": [] }));
  const { ready } = await load("main");
  await ready;

  expect(server.requests("GET", "/summary")).toHaveLength(1);
  expect($("#month-label").textContent).not.toBe("");

  await click('nav button[data-tab="transactions"]');
  expect($("#filter-account").options).toHaveLength(4);

  await click("#fab");
  expect($("#transaction-modal").open).toBe(true);

  await click('nav button[data-tab="rules"]');
  expect(server.requests("GET", "/rules")).toHaveLength(1);
});
