import { beforeEach, describe, expect, it, vi } from "vitest";
import { $, change, click, fail, load, lookups, mockApi, settle, submit, toastText } from "./helpers.js";

const RENT = { id: 7, description: "<b>Rent</b>", amount: 150000, type: "expense", frequency: "monthly",
               start_date: "2026-01-05", end_date: null, next_date: "2026-04-05", last_entry_date: "2026-03-05", account_id: 1,
               account_name: "Main bank", category_id: 10, category_name: "Groceries", category_color: "#f00" };
const SALARY = { id: 8, description: "Salary", amount: 500000, type: "income", frequency: "weekly",
                 start_date: "2026-03-06", end_date: "2026-03-20", next_date: null, last_entry_date: "2026-03-20", account_id: 2,
                 account_name: "Old card", category_id: 20, category_name: "Salary", category_color: "#00f" };

let server;
let form;

async function setup(routes = {}) {
  server = mockApi(lookups({
    "GET /recurring": [RENT, SALARY], "POST /recurring": { id: 9 }, "PUT /recurring/7": { ok: true },
    "DELETE /recurring/7": { ok: true }, "POST /recurring/generate": { created: 0 }, ...routes,
  }));
  const page = await load("recurring/page");
  page.init();
  await page.render();
  form = $("#recurring-form").elements;
  return page;
}

const rows = () => [...document.querySelectorAll("#recurring-table tr")];

function fillForm(fields) {
  for (const [name, value] of Object.entries(fields)) form[name].value = value;
}

describe("list", () => {
  beforeEach(() => setup());

  it("shows each recurring entry with its schedule, next date and escaped text", () => {
    expect(rows()).toHaveLength(2);
    expect(rows()[0].innerHTML).toContain("&lt;b&gt;Rent&lt;/b&gt;");
    expect(rows()[0].textContent).toContain("Mensal, dia 5");
    expect(rows()[0].textContent).toContain("05/04/2026");
    expect(rows()[0].querySelector(".right").className).toContain("neg");
    expect(rows()[1].textContent).toContain("Semanal, sexta");
    expect(rows()[1].textContent).toContain("Encerrada");
    expect($("#empty-recurring").hidden).toBe(true);
  });

  it("labels yearly entries with day and month", async () => {
    const { frequencyLabel } = await load("recurring/table");
    expect(frequencyLabel({ frequency: "yearly", start_date: "2026-02-03" })).toBe("Anual, 03/02");
  });

  it("shows the empty state", async () => {
    await setup({ "GET /recurring": [] });
    expect(rows()).toHaveLength(0);
    expect($("#empty-recurring").hidden).toBe(false);
  });
});

describe("dialog", () => {
  it("creates an entry with defaults, then creates what is due and tells how many", async () => {
    vi.useFakeTimers({ toFake: ["Date"], now: new Date(2026, 2, 20, 10) });
    await setup({ "POST /recurring/generate": { created: 3 } });

    await click("#new-recurring");
    expect($("#recurring-modal").open).toBe(true);
    expect($("#recurring-title").textContent).toBe("Nova recorrência");
    expect($("#recurring-edit-hint").hidden).toBe(true);
    expect(form.start_date.value).toBe("2026-03-20");
    expect(form.frequency.value).toBe("monthly");
    expect([...form.account_id.options].map((o) => o.textContent)).toEqual(["Main bank", "Wallet"]);

    fillForm({ amount: "1.500,00", description: " Rent ", start_date: "2026-01-05" });
    await submit("#recurring-form");
    await settle();

    expect(server.requests("POST", "/recurring")[0].body).toEqual({
      type: "expense", amount: 150000, description: "Rent", frequency: "monthly", start_date: "2026-01-05",
      end_date: null, account_id: 1, category_id: null,
    });
    expect(server.requests("POST", "/recurring/generate")[0].body).toEqual({ today: "2026-03-20" });
    expect(toastText()).toBe("3 lançamentos criados");
    expect(server.requests("GET", "/recurring")).toHaveLength(2);
  });

  it("uses the singular when one entry is created and stays quiet when none are", async () => {
    await setup({ "POST /recurring/generate": { created: 1 } });
    await click("#new-recurring");
    fillForm({ amount: "10", description: "Gym" });
    await submit("#recurring-form");
    await settle();
    expect(toastText()).toBe("1 lançamento criado");

    await setup();
    await click("#new-recurring");
    fillForm({ amount: "10", description: "Gym" });
    await submit("#recurring-form");
    await settle();
    expect(toastText()).toBe("Recorrência salva");
  });

  it("edits an entry, explaining that past entries stay, and lists income categories for income", async () => {
    await setup();
    await click(rows()[1]);

    expect($("#recurring-title").textContent).toBe("Editar recorrência");
    expect($("#recurring-edit-hint").hidden).toBe(false);
    expect(form.description.value).toBe("Salary");
    expect(form.frequency.value).toBe("weekly");
    expect(form.end_date.value).toBe("2026-03-20");
    expect(form.amount.value).toBe("5000,00");
    expect([...form.account_id.options].map((o) => o.value)).toContain("2");
    expect([...form.category_id.options].map((o) => o.textContent)).toEqual(["Sem categoria", "Salary"]);
    expect($("#recurring-delete").hidden).toBe(false);
  });

  it("saves changes without asking when nothing was created this month", async () => {
    vi.useFakeTimers({ toFake: ["Date"], now: new Date(2026, 3, 2, 10) });
    await setup();
    await click(rows()[0]);
    fillForm({ amount: "1.700,00", end_date: "2026-12-05" });
    await submit("#recurring-form");
    await settle();

    expect($("#question-modal").open).toBeFalsy();
    const { body } = server.requests("PUT", "/recurring/7")[0];
    expect(body).toMatchObject({ amount: 170000, end_date: "2026-12-05" });
    expect(body).not.toHaveProperty("update_entries_from");
  });

  describe("when an entry was already created this month", () => {
    beforeEach(async () => {
      vi.useFakeTimers({ toFake: ["Date"], now: new Date(2026, 2, 20, 10) });
      await setup();
      await click(rows()[0]);
      fillForm({ amount: "1.700,00" });
      await submit("#recurring-form");
    });

    it("asks whether to update it too and does so on yes", async () => {
      expect($("#question-modal").open).toBe(true);
      expect($("#question-text").textContent).toBe("Atualizar também o lançamento de 05/03/2026, que já foi criado?");
      expect(server.requests("PUT", "/recurring/7")).toHaveLength(0);

      await click("#question-yes");
      await settle();

      expect($("#question-modal").open).toBe(false);
      expect(server.requests("PUT", "/recurring/7")[0].body).toMatchObject({ amount: 170000, update_entries_from: "2026-03-01" });
      expect($("#recurring-modal").open).toBe(false);
    });

    it("changes only the next entries on no", async () => {
      await click("#question-no");
      await settle();

      const { body } = server.requests("PUT", "/recurring/7")[0];
      expect(body.amount).toBe(170000);
      expect(body).not.toHaveProperty("update_entries_from");
    });

    it("saves nothing when the question is dismissed", async () => {
      $("#question-modal").dispatchEvent(new Event("cancel"));
      await settle();

      expect(server.requests("PUT", "/recurring/7")).toHaveLength(0);
      expect($("#recurring-modal").open).toBe(true);
    });
  });

  it("asks about this month's entries of a weekly one", async () => {
    vi.useFakeTimers({ toFake: ["Date"], now: new Date(2026, 2, 21, 10) });
    await setup();
    await click(rows()[1]);
    await submit("#recurring-form");
    expect($("#question-text").textContent).toBe("Atualizar também os lançamentos deste mês que já foram criados?");
  });

  it("switches the category list with the type", async () => {
    await setup();
    await click("#new-recurring");
    await change($("#recurring-form").querySelector("input[value=income]"), true);
    expect([...form.category_id.options].map((o) => o.textContent)).toEqual(["Sem categoria", "Salary"]);
  });

  it.each([
    [{ amount: "0", description: "Rent" }, "Informe um valor maior que zero"],
    [{ amount: "10", description: "  " }, "Informe uma descrição"],
    [{ amount: "10", description: "Rent", start_date: "2026-03-10", end_date: "2026-03-09" },
     "O último lançamento deve ser depois do primeiro"],
  ])("validates %o before sending", async (fields, message) => {
    await setup();
    await click("#new-recurring");
    fillForm(fields);
    await submit("#recurring-form");
    expect(toastText()).toBe(message);
    expect(server.requests("POST", "/recurring")).toHaveLength(0);
  });

  it("asks for an account when there is none", async () => {
    server = mockApi({ "GET /accounts": [], "GET /categories": [], "GET /recurring": [] });
    const page = await load("recurring/page");
    page.init();
    await page.render();
    form = $("#recurring-form").elements;
    await click("#new-recurring");
    fillForm({ amount: "10", description: "Rent" });
    await submit("#recurring-form");
    expect(toastText()).toBe("Cadastre uma conta primeiro");
  });

  it("deletes after confirming that past entries stay", async () => {
    await setup();
    await click(rows()[0]);
    await click("#recurring-delete");
    await settle();

    expect(confirm).toHaveBeenCalledWith("Excluir esta recorrência? Os lançamentos já criados continuam.");
    expect(server.requests("DELETE", "/recurring/7")).toHaveLength(1);
    expect(toastText()).toBe("Recorrência excluída");
  });

  it("shows server errors", async () => {
    await setup({ "POST /recurring": fail(400, "Referência inválida") });
    await click("#new-recurring");
    fillForm({ amount: "10", description: "Rent" });
    await submit("#recurring-form");
    expect(toastText()).toBe("Referência inválida");
  });
});
