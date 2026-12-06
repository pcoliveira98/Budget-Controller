import { beforeEach, describe, expect, it } from "vitest";
import { $, load, mockApi } from "./helpers.js";

const SUMMARY = {
  income: 500000, expenses: 200000, projected_income: 0, projected_expenses: 0, month_balance: 300000,
  net_worth: -150000, projected_net_worth: -150000,
  by_category: [
    { name: "Groceries", color: "#f00", total: 150000 },
    { name: "Sem categoria", color: "#a1a1aa", total: 50000 },
  ],
  history: [
    { month: "2026-02", income: 400000, expenses: 100000, projected_income: 0, projected_expenses: 0 },
    { month: "2026-03", income: 500000, expenses: 200000, projected_income: 0, projected_expenses: 0 },
  ],
  top_expenses: [
    { date: "2026-03-10", description: "<script>x</script>", amount: 150000, category_name: "Groceries" },
    { date: "2026-03-11", description: "", amount: 50000, category_name: null },
  ],
};

let server;
let renderDashboard;

async function render(summary = SUMMARY) {
  server = mockApi({ "GET /summary": summary });
  await renderDashboard();
}

const chartOfType = (type) => Chart.mock.instances.find((c) => c.config.type === type);

beforeEach(async () => {
  const { state } = await load("core/state");
  state.month = "2026-03";
  ({ render: renderDashboard } = await load("dashboard/page"));
});

describe("dashboard", () => {
  it("asks for the selected month and fills the KPIs with sign-aware colors", async () => {
    await render({ ...SUMMARY, month_balance: -1000 });

    expect(server.calls[0].path).toBe("/summary?month=2026-03");
    expect($("#kpi-income").textContent).toMatch(/5\.000,00/);
    expect($("#kpi-month-balance").className).toBe("neg");
    expect($("#kpi-net-worth").className).toBe("neg");

    await render({ ...SUMMARY, net_worth: 0 });
    expect($("#kpi-month-balance").className).toBe("pos");
    expect($("#kpi-net-worth").className).toBe("");
  });

  it("tells how much of the month is projected and the net worth expected at its end", async () => {
    await render();
    expect($("#kpi-income-note").hidden).toBe(true);
    expect($("#kpi-expenses-note").hidden).toBe(true);
    expect($("#kpi-net-worth-note").hidden).toBe(true);

    await render({ ...SUMMARY, projected_income: 0, projected_expenses: 150000, projected_net_worth: -300000 });
    expect($("#kpi-income-note").hidden).toBe(true);
    expect($("#kpi-expenses-note").hidden).toBe(false);
    expect($("#kpi-expenses-note").textContent).toMatch(/^inclui R\$\s1\.500,00 previsto$/);
    expect($("#kpi-net-worth-note").textContent).toMatch(/^Previsto no fim do mês: -R\$\s3\.000,00$/);

    await render({ ...SUMMARY, projected_income: 2000 });
    expect($("#kpi-income-note").textContent).toMatch(/^inclui R\$\s20,00 previsto$/);
  });

  it("stacks projected amounts over the real ones in the history", async () => {
    await render({ ...SUMMARY, history: [
      { month: "2026-03", income: 500000, expenses: 200000, projected_income: 500000, projected_expenses: 50000 },
    ] });

    const bars = chartOfType("bar");
    expect(bars.config.data.datasets.map((d) => [d.label, d.stack, d.data])).toEqual([
      ["Receitas", "income", [0]], ["Receitas previstas", "income", [5000]],
      ["Despesas", "expenses", [1500]], ["Despesas previstas", "expenses", [500]],
    ]);
    expect(bars.config.options.scales.x.stacked).toBe(true);
    expect(bars.config.options.scales.y.stacked).toBe(true);
  });

  it("marks projected top expenses", async () => {
    await render({ ...SUMMARY, top_expenses: [{ ...SUMMARY.top_expenses[1], description: "Rent", projected: true }] });
    expect($("#top-expenses .projected-tag").textContent).toBe("previsto");
  });

  it("plots category totals in reais with their colors and BRL tooltips", async () => {
    await render();

    const doughnut = chartOfType("doughnut");
    expect(doughnut.config.data.labels).toEqual(["Groceries", "Sem categoria"]);
    expect(doughnut.config.data.datasets[0].data).toEqual([1500, 500]);
    expect(doughnut.config.data.datasets[0].backgroundColor).toEqual(["#f00", "#a1a1aa"]);
    expect(doughnut.config.options.plugins.tooltip.callbacks.label({ label: "Groceries", raw: 1500 })).toMatch(/Groceries: R\$\s1\.500,00/);
  });

  it("plots income and expenses history per month", async () => {
    await render();

    const bars = chartOfType("bar");
    expect(bars.config.data.labels).toEqual(["Fevereiro/2026", "Março/2026"]);
    expect(bars.config.data.datasets.map((d) => d.data)).toEqual([[4000, 5000], [1000, 2000]]);
    expect(bars.config.options.scales.y.ticks.callback(1000)).toMatch(/1\.000,00/);
    expect(bars.config.options.plugins.tooltip.callbacks.label({ dataset: { label: "Receitas" }, raw: 10 })).toMatch(/Receitas: R\$\s10,00/);
  });

  it("shows each category share of the month expenses", async () => {
    await render();

    const rows = [...document.querySelectorAll("#category-bars li")].map((li) => li.textContent.replace(/\s+/g, " ").trim());
    expect(rows[0]).toMatch(/Groceries.*1\.500,00 · 75%/);
    expect(rows[1]).toMatch(/500,00 · 25%/);
    expect($("#category-bars .fill").style.width).toBe("75%");
  });

  it("lists top expenses escaping bank descriptions", async () => {
    await render();

    const items = document.querySelectorAll("#top-expenses li");
    expect(items[0].innerHTML).toContain("&lt;script&gt;");
    expect(items[0].textContent).toContain("10/03/2026 · Groceries");
    expect(items[1].textContent).toContain("(sem descrição)");
    expect(items[1].textContent).toContain("Sem categoria");
  });

  it("shows empty states instead of a blank chart when there are no expenses", async () => {
    await render({ ...SUMMARY, expenses: 0, by_category: [], top_expenses: [] });

    expect($("#empty-categories").hidden).toBe(false);
    expect($("#chart-categories").parentElement.hidden).toBe(true);
    expect(chartOfType("doughnut")).toBeUndefined();
    expect($("#category-bars").textContent).toContain("Sem despesas.");
    expect($("#top-expenses").textContent).toContain("Sem despesas.");
  });

  it("destroys previous charts before drawing new ones", async () => {
    await render();
    const [first, second] = Chart.mock.instances;

    await render();
    expect(first.destroy).toHaveBeenCalledOnce();
    expect(second.destroy).toHaveBeenCalledOnce();
    expect(Chart.mock.instances).toHaveLength(4);
  });
});
