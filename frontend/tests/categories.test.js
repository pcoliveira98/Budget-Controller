import { beforeEach, expect, it } from "vitest";
import { $, click, fail, load, lookups, mockApi, resetPage, submit, toastText } from "./helpers.js";

let server;
let form;

async function setup(routes = {}) {
  resetPage();
  server = mockApi(lookups(routes));
  const categories = await load("categories");
  categories.initCategories();
  await categories.renderCategories();
  form = $("#category-form").elements;
}

const item = (id) => document.querySelector(`li[data-id="${id}"]`);

beforeEach(() => setup({ "POST /categories": { id: 30 }, "PUT /categories/10": { ok: true }, "DELETE /categories/11": { ok: true } }));

it("splits categories into expense and income lists", () => {
  const names = (selector) => [...document.querySelectorAll(`${selector} li`)].map((li) => li.textContent);
  expect(names("#categories-expense")).toEqual(["Groceries", "Transport"]);
  expect(names("#categories-income")).toEqual(["Salary"]);
});

it("keeps the monthly budget when editing", async () => {
  await click(item(10));
  expect(form.name.value).toBe("Groceries");
  form.name.value = "Supermarket";
  await submit("#category-form");

  expect(server.requests("PUT", "/categories/10")[0].body).toEqual({
    name: "Supermarket", type: "expense", color: "#ff0000", monthly_budget: 50000,
  });
});

it("creates a category without budget", async () => {
  await click("#new-category");
  expect($("#category-delete").hidden).toBe(true);
  form.name.value = "Pets";
  form.type.value = "expense";
  await submit("#category-form");

  expect(server.requests("POST", "/categories")[0].body).toMatchObject({ name: "Pets", monthly_budget: null });
  expect(toastText()).toBe("Categoria salva");
});

it("deletes only after confirmation", async () => {
  await click(item(11));
  confirm.mockReturnValueOnce(false);
  await click("#category-delete");
  expect(server.requests("DELETE", "/categories/11")).toHaveLength(0);

  await click("#category-delete");
  expect(server.requests("DELETE", "/categories/11")).toHaveLength(1);
  expect($("#category-modal").open).toBe(false);
});

it("shows save errors", async () => {
  await setup({ "POST /categories": fail(422, "Tipo inválido") });
  await click("#new-category");
  await submit("#category-form");
  expect(toastText()).toBe("Tipo inválido");
});
