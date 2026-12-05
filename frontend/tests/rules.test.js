import { beforeEach, expect, it } from "vitest";
import { $, click, fail, load, lookups, mockApi, resetPage, submit, toastText } from "./helpers.js";

const RULES = [{ id: 4, pattern: "<uber>", category_id: 11, category_name: "Transport", category_color: "#0f0", category_type: "expense" }];

let server;

async function setup(routes = {}) {
  resetPage();
  server = mockApi(lookups({ "GET /rules": RULES, "POST /rules": { id: 5 }, "DELETE /rules/4": { ok: true }, ...routes }));
  const rules = await load("rules");
  rules.initRules();
  await rules.renderRules();
}

beforeEach(() => setup());

it("groups categories by type in the rule form", () => {
  const groups = [...document.querySelectorAll("#rule-form optgroup")].map((g) => [g.label, [...g.children].map((o) => o.textContent)]);
  expect(groups).toEqual([["Despesas", ["Groceries", "Transport"]], ["Receitas", ["Salary"]]]);
});

it("lists rules escaping the pattern", () => {
  expect($("#rules-list code").innerHTML).toBe("&lt;uber&gt;");
  expect($("#rules-list").textContent).toContain("Transport");
  expect($("#empty-rules").hidden).toBe(true);
});

it("shows the empty state", async () => {
  await setup({ "GET /rules": [] });
  expect($("#empty-rules").hidden).toBe(false);
});

it("creates a rule with a trimmed pattern and clears the field", async () => {
  const form = $("#rule-form").elements;
  form.pattern.value = "  ifood ";
  form.category_id.value = "11";
  await submit("#rule-form");

  expect(server.requests("POST", "/rules")[0].body).toEqual({ pattern: "ifood", category_id: 11 });
  expect(form.pattern.value).toBe("");
  expect(toastText()).toBe("Regra criada");
  expect(server.requests("GET", "/rules")).toHaveLength(2);
});

it("shows rule creation errors", async () => {
  await setup({ "POST /rules": fail(422, "Padrão muito curto") });
  $("#rule-form").elements.pattern.value = "ab";
  await submit("#rule-form");
  expect(toastText()).toBe("Padrão muito curto");
});

it("deletes a rule only from its delete button", async () => {
  await click("#rules-list code");
  expect(server.requests("DELETE", "/rules/4")).toHaveLength(0);

  await click('[data-delete="4"]');
  expect(server.requests("DELETE", "/rules/4")).toHaveLength(1);
});

it("reports how many entries were categorized", async () => {
  await setup({ "POST /rules/apply": { updated: 3 } });
  await click("#rules-apply");
  expect(toastText()).toBe("3 lançamentos categorizados");

  await setup({ "POST /rules/apply": { updated: 0 } });
  await click("#rules-apply");
  expect(toastText()).toBe("Nenhum lançamento sem categoria combinou com as regras");
});
