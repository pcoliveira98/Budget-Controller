import { beforeEach, describe, expect, it } from "vitest";
import { $, ACCOUNTS, click, fail, load, lookups, mockApi, resetPage, submit, toastText } from "./helpers.js";

let server;
let form;

async function setup(routes = {}) {
  resetPage();
  server = mockApi(lookups(routes));
  const accounts = await load("accounts");
  accounts.initAccounts();
  await accounts.renderAccounts();
  form = $("#account-form").elements;
}

const card = (id) => document.querySelector(`.account[data-id="${id}"]`);

beforeEach(() => setup({ "POST /accounts": { id: 9 }, "PUT /accounts/2": { ok: true }, "DELETE /accounts/3": { ok: true } }));

describe("accounts list", () => {
  it("shows type, balance sign and inactive state", () => {
    expect(card(1).textContent).toContain("Main bank · Conta corrente");
    expect(card(1).querySelector("strong").textContent).toMatch(/250,50/);
    expect(card(2).classList.contains("inactive")).toBe(true);
    expect(card(2).textContent).toContain("(inativa)");
    expect(card(2).querySelector("strong").className).toBe("neg");
  });

  it("escapes names and unknown account types", async () => {
    await setup({ "GET /accounts": [{ ...ACCOUNTS[0], name: "<i>x</i>", type: "<b>other</b>" }] });
    expect(card(1).innerHTML).toContain("&lt;i&gt;x&lt;/i&gt;");
    expect(card(1).innerHTML).toContain("&lt;b&gt;other&lt;/b&gt;");
  });
});

describe("account form", () => {
  it("creates an account with the initial balance in cents", async () => {
    await click("#new-account");
    expect($("#account-delete").hidden).toBe(true);
    expect(form.active.checked).toBe(true);

    form.name.value = " Savings ";
    form.type.value = "savings";
    form.initial_balance.value = "1.500,25";
    await submit("#account-form");

    expect(server.requests("POST", "/accounts")[0].body).toEqual({
      name: "Savings", type: "savings", initial_balance: 150025, color: "#4f7cff", active: true,
    });
    expect($("#account-modal").open).toBe(false);
    expect(toastText()).toBe("Conta salva");
  });

  it("edits an inactive account keeping it inactive", async () => {
    await click(card(2));
    expect(form.name.value).toBe("Old card");
    expect(form.type.value).toBe("credit_card");
    expect(form.active.checked).toBe(false);
    expect($("#account-delete").hidden).toBe(false);

    await submit("#account-form");
    expect(server.requests("PUT", "/accounts/2")[0].body).toMatchObject({ active: false, initial_balance: 0 });
  });

  it("explains why an account with entries cannot be deleted", async () => {
    await setup({ "DELETE /accounts/1": fail(409, "Conta possui lançamentos. Desative-a em vez de excluir.") });
    await click(card(1));
    await click("#account-delete");

    expect(toastText()).toBe("Conta possui lançamentos. Desative-a em vez de excluir.");
    expect($("#account-modal").open).toBe(true);
  });

  it("deletes only after confirmation", async () => {
    await click(card(3));
    confirm.mockReturnValueOnce(false);
    await click("#account-delete");
    expect(server.requests("DELETE", "/accounts/3")).toHaveLength(0);

    await click("#account-delete");
    expect(server.requests("DELETE", "/accounts/3")).toHaveLength(1);
    expect(toastText()).toBe("Conta excluída");
  });

  it("shows save errors", async () => {
    await setup({ "POST /accounts": fail(422, "Nome obrigatório") });
    await click("#new-account");
    await submit("#account-form");
    expect(toastText()).toBe("Nome obrigatório");
  });
});
