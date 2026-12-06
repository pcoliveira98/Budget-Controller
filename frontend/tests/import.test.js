import { beforeEach, describe, expect, it, vi } from "vitest";
import { $, change, click, fail, load, lookups, mockApi, resetPage, toastText } from "./helpers.js";

const OFX_PREVIEW = {
  format: "ofx", columns: [], mapping: null, skipped: 0,
  entries: [
    { date: "2026-03-01", amount: 1500, type: "expense", description: "UBER TRIP", external_id: "ofx:1", category_id: 11, duplicate: false, possible_duplicate: false },
    { date: "2026-03-02", amount: 9000, type: "expense", description: "Market", external_id: "ofx:2", category_id: null, duplicate: true, possible_duplicate: false },
    { date: "2026-03-03", amount: 500000, type: "income", description: "Salary", external_id: "ofx:3", category_id: null, duplicate: false, possible_duplicate: true },
  ],
};

const CSV_PREVIEW = {
  format: "csv", columns: ["Data", "Histórico", "Valor", ""], skipped: 2,
  mapping: { header_row: 3, date_column: 0, description_column: 1, amount_column: 2, date_format: "auto", invert: false },
  entries: [
    { date: "2026-03-04", amount: 2590, type: "expense", description: "Bakery", external_id: "h:abc", category_id: null, duplicate: false, possible_duplicate: false },
  ],
};

let server;
let importPage;

async function setup(routes = {}) {
  resetPage();
  server = mockApi(lookups({ "POST /import/preview": OFX_PREVIEW, "POST /import/commit": { inserted: 1, ignored: 0 }, ...routes }));
  importPage = await load("import/page");
  importPage.init();
  await importPage.render();
}

async function chooseFile(text = "<OFX>fake</OFX>", name = "statement.ofx") {
  const input = $("#import-file");
  Object.defineProperty(input, "files", { value: text === null ? [] : [new File([text], name)], configurable: true });
  input.dispatchEvent(new Event("change"));
  await vi.waitFor(() => expect(server.requests("POST", "/import/preview").length + (text === null ? 1 : 0)).toBeGreaterThan(0));
  await new Promise((resolve) => setTimeout(resolve, 0));
}

const rows = () => [...document.querySelectorAll("#import-table tr")];
const checked = () => rows().map((r) => r.querySelector(".import-check").checked);

beforeEach(() => setup());

describe("account selection", () => {
  it("offers only active accounts and keeps the choice when re-rendered", async () => {
    expect([...$("#import-account").options].map((o) => o.value)).toEqual(["1", "3"]);
    $("#import-account").value = "3";
    await importPage.render();
    expect($("#import-account").value).toBe("3");
  });

  it("does not request a preview before a file is chosen", async () => {
    await change("#import-account", "3");
    expect(server.requests("POST", "/import/preview")).toHaveLength(0);
  });
});

describe("preview", () => {
  beforeEach(() => chooseFile());

  it("sends the file as base64 with the selected account", () => {
    expect(server.requests("POST", "/import/preview")[0].body).toEqual({
      account_id: 1, filename: "statement.ofx", content: btoa("<OFX>fake</OFX>"), mapping: null,
    });
  });

  it("hides the CSV mapping for OFX files", () => {
    expect($("#import-mapping").hidden).toBe(true);
    expect($("#import-preview").hidden).toBe(false);
  });

  it("leaves duplicates and possible duplicates unchecked with a badge", () => {
    expect(checked()).toEqual([true, false, false]);
    expect(rows().map((r) => r.querySelector(".badge")?.textContent ?? "")).toEqual(["", "Já importado", "Possível duplicado"]);
    expect(rows()[1].classList.contains("muted")).toBe(true);
  });

  it("preselects categories suggested by rules, filtered by entry type", () => {
    const [uber, , salary] = rows().map((r) => r.querySelector(".import-category"));
    expect(uber.value).toBe("11");
    expect([...salary.options].map((o) => o.textContent)).toEqual(["Sem categoria", "Salary"]);
  });

  it("summarizes the file and the selection", async () => {
    expect($("#import-summary").textContent).toBe("3 lançamentos no arquivo · 1 já importados");
    expect($("#import-commit").textContent).toBe("Importar 1 selecionados");

    await change(rows()[2].querySelector(".import-check"), true);
    expect($("#import-commit").textContent).toBe("Importar 2 selecionados");
  });

  it("disables import when nothing is selected", async () => {
    await change("#import-check-all", false);
    expect(checked()).toEqual([false, false, false]);
    expect($("#import-commit").disabled).toBe(true);

    await click("#import-commit");
    expect(server.requests("POST", "/import/commit")).toHaveLength(0);
  });

  it("reloads the preview when the account changes", async () => {
    await change("#import-account", "3");
    expect(server.requests("POST", "/import/preview").at(-1).body.account_id).toBe(3);
  });

  it("imports only the selected entries with the chosen categories", async () => {
    await change(rows()[0].querySelector(".import-category"), "10");
    await click("#import-commit");

    expect(server.requests("POST", "/import/commit")[0].body).toEqual({
      account_id: 1, mapping: null,
      entries: [{ date: "2026-03-01", amount: 1500, type: "expense", description: "UBER TRIP", external_id: "ofx:1", category_id: 10 }],
    });
    expect(toastText()).toBe("1 lançamentos importados");
    expect($("#import-preview").hidden).toBe(true);
    expect($("#import-file").value).toBe("");
  });
});

describe("recurring entries", () => {
  const BILL = { date: "2026-03-12", amount: 183050, type: "expense", description: "PAGTO FATURA", external_id: "ofx:9",
                 category_id: 10, duplicate: false, possible_duplicate: false,
                 replaces: { id: 42, date: "2026-03-10", description: "<b>Card</b>", amount: 150000 } };

  beforeEach(async () => {
    await setup({ "POST /import/preview": { ...OFX_PREVIEW, entries: [BILL] },
                  "POST /import/commit": { inserted: 0, updated: 1, ignored: 0 } });
    await chooseFile();
  });

  it("shows which recurring entry a line will update, checked by default", () => {
    const label = rows()[0].querySelector(".replace");
    expect(label.textContent.replace(/\s+/g, " ").trim()).toBe("Atualiza “<b>Card</b>” de 10/03");
    expect(label.title).toMatch(/^Previsto: R\$\s1\.500,00\./);
    expect(rows()[0].querySelector(".import-replace").checked).toBe(true);
    expect(checked()).toEqual([true]);
  });

  it("sends the recurring entry to update and reports it", async () => {
    await click("#import-commit");
    expect(server.requests("POST", "/import/commit")[0].body.entries[0].replaces_id).toBe(42);
    expect(toastText()).toBe("0 lançamentos importados · 1 recorrentes atualizados");
  });

  it("imports the line as a new entry when unchecked", async () => {
    rows()[0].querySelector(".import-replace").checked = false;
    await click("#import-commit");
    expect(server.requests("POST", "/import/commit")[0].body.entries[0]).not.toHaveProperty("replaces_id");
  });
});

describe("import results", () => {
  it("reports entries ignored by the server", async () => {
    await setup({ "POST /import/commit": { inserted: 0, ignored: 1 } });
    await chooseFile();
    await click("#import-commit");
    expect(toastText()).toBe("0 lançamentos importados · 1 ignorados");
  });

  it("keeps the preview when the import fails", async () => {
    await setup({ "POST /import/commit": fail(500, "Falha ao importar") });
    await chooseFile();
    await click("#import-commit");
    expect(toastText()).toBe("Falha ao importar");
    expect($("#import-preview").hidden).toBe(false);
  });

  it("shows parse errors and hides stale panels", async () => {
    await setup({ "POST /import/preview": fail(422, "Arquivo CSV vazio.") });
    await chooseFile("", "empty.csv");
    expect(toastText()).toBe("Arquivo CSV vazio.");
    expect($("#import-preview").hidden).toBe(true);
    expect($("#import-mapping").hidden).toBe(true);
  });

  it("hides the panels when the file is cleared", async () => {
    await chooseFile();
    await chooseFile(null);
    expect($("#import-preview").hidden).toBe(true);
  });
});

describe("CSV mapping", () => {
  beforeEach(async () => {
    await setup({ "POST /import/preview": CSV_PREVIEW });
    await chooseFile("Data;Valor", "statement.csv");
  });

  it("shows the detected columns and options", () => {
    const select = $('[data-map="description_column"]');
    expect($("#import-mapping").hidden).toBe(false);
    expect([...select.options].map((o) => o.textContent)).toEqual(["—", "Data", "Histórico", "Valor", "Coluna 4"]);
    expect(select.value).toBe("1");
    expect($('[data-map="debit_column"]').value).toBe("");
    expect($("#import-summary").textContent).toBe("1 lançamentos no arquivo · 2 linhas ignoradas");
  });

  it("sends the edited mapping when refreshing the preview", async () => {
    $('[data-map="amount_column"]').value = "";
    $('[data-map="debit_column"]').value = "2";
    $('[data-map="credit_column"]').value = "3";
    $("#map-date-format").value = "%d/%m/%Y";
    $("#map-invert").checked = true;
    await click("#map-apply");

    expect(server.requests("POST", "/import/preview").at(-1).body.mapping).toEqual({
      header_row: 3, date_column: 0, description_column: 1, debit_column: 2, credit_column: 3, date_format: "%d/%m/%Y", invert: true,
    });
  });

  it("saves the mapping together with the import", async () => {
    await click("#import-commit");
    expect(server.requests("POST", "/import/commit")[0].body.mapping).toMatchObject({ amount_column: 2, header_row: 3 });
  });
});
