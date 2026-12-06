import { moneyTooltip, renderChart } from "../components/chart.js";
import { $ } from "../core/dom.js";
import { brl, monthLabel } from "../core/format.js";

const INCOME = "#2e9d5b";
const EXPENSES = "#e5484d";
const PROJECTED_ALPHA = "66";

const series = (label, values, color, stack) => ({ label, data: values, backgroundColor: color, borderRadius: 4, stack });

// Projected amounts are stacked on top of the real ones in a lighter shade.
function datasets(history) {
  const real = (field) => history.map((h) => (h[field] - h[`projected_${field}`]) / 100);
  const projected = (field) => history.map((h) => h[`projected_${field}`] / 100);
  const hasProjected = history.some((h) => h.projected_income || h.projected_expenses);
  return [
    series("Receitas", real("income"), INCOME, "income"),
    ...(hasProjected ? [series("Receitas previstas", projected("income"), INCOME + PROJECTED_ALPHA, "income")] : []),
    series("Despesas", real("expenses"), EXPENSES, "expenses"),
    ...(hasProjected ? [series("Despesas previstas", projected("expenses"), EXPENSES + PROJECTED_ALPHA, "expenses")] : []),
  ];
}

export function renderHistoryChart(history) {
  renderChart($("#chart-history"), {
    type: "bar",
    data: { labels: history.map((h) => monthLabel(h.month).replace(" de ", "/")), datasets: datasets(history) },
    options: {
      maintainAspectRatio: false,
      scales: {
        y: { stacked: true, ticks: { callback: (value) => brl.format(value) } },
        x: { stacked: true, grid: { display: false } },
      },
      plugins: { tooltip: moneyTooltip((c) => c.dataset.label) },
    },
  });
}
