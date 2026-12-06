import { beforeEach, describe, expect, it, vi } from "vitest";
import { $, change, click, fail, load, lookups, mockApi, resetPage, settle, submit, toastText } from "./helpers.js";

const TRANSACTIONS = [
  { id: 5, date: "2026-03-10", amount: 123456, type: "expense", description: "<b>Market</b>", account_id: 1,
    account_name: "Main bank", category_id: 10, category_name: "Groceries", category_color: "#f00", recurring_id: 7 },
  { id: 6, date: "2026-03-05", amount: 500000, type: "income", description: "", account_id: 3,
    account_name: "Wallet", category_id: null, category_name: null, category_color: null },
];

let server;
let state;
let form;

async function setup(routes = {}) {
  resetPage();
  server = mockApi(lookups({ "GET /transactions": TRANSACTIONS, "POST /transactions": { id: 9 }, ...routes }));
  ({ state } = await load("core/state"));
  state.month = "2026-03";
  state.tab = "transactions";
  const page = await load("transactions/page");
  (await load("core/navigation")).registerPages({ transactions: page });
  page.init();
  await page.render();
  form = $("#transaction-form").elements;
}

const categoryOptions = () => [...form.category_id.options].map((o) => o.textContent);

beforeEach(() => setup());

describe("list", () => {
  it("renders signed amounts, fallbacks and escaped descriptions", () => {
    const rows = document.querySelectorAll("#transactions-table tr");
    expect(rows).toHaveLength(2);
    expect(rows[0].innerHTML).toContain("&lt;b&gt;Market&lt;/b&gt;");
    expect(rows[0].querySelector(".right").className).toContain("neg");
    expect(rows[0].querySelector(".right").textContent).toMatch(/−\s+R\$\s1\.234,56/);
    expect(rows[1].querySelector(".right").textContent).toMatch(/^\+/);
    expect(rows[1].textContent).toContain("Sem categoria");
    expect($("#empty-transactions").hidden).toBe(true);
    expect(rows[0].querySelector(".recurring-mark")).not.toBeNull();
    expect(rows[1].querySelector(".recurring-mark")).toBeNull();
  });

  it("sends the selected filters to the API", async () => {
    $("#filter-search").value = "  uber ";
    await change("#filter-account", "1");

    const query = new URLSearchParams(server.calls.at(-1).path.split("?")[1]);
    expect(Object.fromEntries(query)).toEqual({ month: "2026-03", account_id: "1", search: "uber" });

    await change("#filter-category", "10");
    expect(server.calls.at(-1).path).toContain("category_id=10");
  });

  it("debounces the search box", async () => {
    vi.useFakeTimers();
    const before = server.requests("GET", "/transactions").length;
    for (const text of ["u", "ub", "uber"]) {
      $("#filter-search").value = text;
      $("#filter-search").dispatchEvent(new Event("input"));
    }
    vi.advanceTimersByTime(249);
    expect(server.requests("GET", "/transactions")).toHaveLength(before);
    vi.advanceTimersByTime(1);
    expect(server.requests("GET", "/transactions")).toHaveLength(before + 1);
  });

  it("shows the empty state when the month has no entries", async () => {
    await setup({ "GET /transactions": [] });
    expect($("#empty-transactions").hidden).toBe(false);
  });
});

describe("projected entries", () => {
  const PROJECTED = { id: null, projected: true, recurring_id: 7, date: "2026-03-25", amount: 150000, type: "expense",
                      description: "Rent", account_id: 1, account_name: "Main bank", category_id: null,
                      category_name: null, category_color: null };
  const RENT = { id: 7, description: "Rent", amount: 150000, type: "expense", frequency: "monthly",
                 start_date: "2026-01-25", end_date: null, next_date: "2026-03-25", last_entry_date: null,
                 account_id: 1, category_id: null };

  beforeEach(() => setup({ "GET /transactions": [PROJECTED, ...TRANSACTIONS], "GET /recurring": [RENT] }));

  it("are marked as projected and are not editable as entries", () => {
    const row = document.querySelector("#transactions-table tr.projected");
    expect(row.dataset.id).toBeUndefined();
    expect(row.querySelector(".projected-tag").textContent).toBe("previsto");
    expect(row.querySelector(".recurring-mark")).not.toBeNull();
  });

  it("open their recurrence in the Recorrentes tab when clicked", async () => {
    (await load("core/navigation")).registerPages({ recurring: await load("recurring/page") });
    (await load("recurring/page")).init();

    await click(document.querySelector("#transactions-table tr.projected td"));
    await settle();

    expect($("#transaction-modal").open).toBe(false);
    expect($("#tab-recurring").hidden).toBe(false);
    expect($("#recurring-modal").open).toBe(true);
    expect($("#recurring-form").elements.start_date.value).toBe("2026-01-25");
  });
});

describe("new transaction", () => {
  it("defaults to today in the current month and to the first day otherwise", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 2, 20, 10));
    await click("#new-transaction");
    expect(form.date.value).toBe("2026-03-20");

    state.month = "2025-11";
    await click("#fab");
    expect(form.date.value).toBe("2025-11-01");
  });

  it("offers only categories of the selected type", async () => {
    await click("#new-transaction");
    expect(categoryOptions()).toEqual(["Sem categoria", "Groceries", "Transport"]);
    expect($("#transaction-delete").hidden).toBe(true);

    await change('#transaction-form input[value="income"]', true);
    expect(categoryOptions()).toEqual(["Sem categoria", "Salary"]);
  });

  it("only lists active accounts", async () => {
    await click("#new-transaction");
    expect([...form.account_id.options].map((o) => o.value)).toEqual(["1", "3"]);
  });

  it("closes without saving from the cancel button", async () => {
    await click("#new-transaction");
    await click("#transaction-form .cancel");
    expect($("#transaction-modal").open).toBe(false);
    expect(server.requests("POST", "/transactions")).toHaveLength(0);
  });

  it("saves amounts in cents and refreshes the list", async () => {
    await click("#new-transaction");
    form.amount.value = "1.234,56";
    form.description.value = "  Market  ";
    form.account_id.value = "3";
    await submit("#transaction-form");

    expect(server.requests("POST", "/transactions")[0].body).toEqual({
      type: "expense", amount: 123456, description: "Market", date: form.date.value, account_id: 3, category_id: null,
    });
    expect($("#transaction-modal").open).toBe(false);
    expect(toastText()).toBe("Lançamento salvo");
    expect(server.requests("GET", "/transactions")).toHaveLength(2);
  });

  it("rejects a zero amount without calling the API", async () => {
    await click("#new-transaction");
    form.amount.value = "0,00";
    await submit("#transaction-form");

    expect(server.requests("POST", "/transactions")).toHaveLength(0);
    expect(toastText()).toBe("Informe um valor maior que zero");
  });

  it("asks for an account when none exists", async () => {
    await setup({ "GET /accounts": [] });
    await click("#new-transaction");
    form.amount.value = "10";
    await submit("#transaction-form");

    expect(server.requests("POST", "/transactions")).toHaveLength(0);
    expect(toastText()).toBe("Cadastre uma conta primeiro");
  });

  it("keeps the modal open and shows the server error", async () => {
    await setup({ "POST /transactions": fail(422, "Conta inválida") });
    await click("#new-transaction");
    form.amount.value = "10";
    await submit("#transaction-form");

    expect($("#transaction-modal").open).toBe(true);
    expect(toastText()).toBe("Conta inválida");
  });
});

describe("existing transaction", () => {
  beforeEach(() => setup({ "PUT /transactions/5": { ok: true }, "DELETE /transactions/5": { ok: true } }));

  it("opens filled in from a row click and saves without changing the amount", async () => {
    await click(document.querySelector('#transactions-table tr[data-id="5"] td'));

    expect($("#transaction-title").textContent).toBe("Editar lançamento");
    expect($("#transaction-delete").hidden).toBe(false);
    expect(form.amount.value).toBe("1234,56");
    expect(form.category_id.value).toBe("10");
    expect(form.date.value).toBe("2026-03-10");

    await submit("#transaction-form");
    expect(server.requests("PUT", "/transactions/5")[0].body).toMatchObject({ amount: 123456, category_id: 10, account_id: 1 });
  });

  it("deletes only after confirmation", async () => {
    await click('#transactions-table tr[data-id="5"]');
    confirm.mockReturnValueOnce(false);
    await click("#transaction-delete");
    expect(server.requests("DELETE", "/transactions/5")).toHaveLength(0);

    await click("#transaction-delete");
    await settle();
    expect(server.requests("DELETE", "/transactions/5")).toHaveLength(1);
    expect($("#transaction-modal").open).toBe(false);
    expect(toastText()).toBe("Lançamento excluído");
  });

  it("keeps an inactive account selectable when editing its entries", async () => {
    await setup({ "GET /transactions": [{ ...TRANSACTIONS[0], id: 7, account_id: 2, account_name: "Old card" }] });
    await click('#transactions-table tr[data-id="7"]');

    expect([...form.account_id.options].map((o) => o.value)).toEqual(["1", "2", "3"]);
    expect(form.account_id.value).toBe("2");
  });

  it("ignores clicks outside rows", async () => {
    await click("#transactions-table");
    expect($("#transaction-modal").open).toBe(false);
  });
});
