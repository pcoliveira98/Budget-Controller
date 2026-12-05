import { moneyTooltip, renderChart } from "../components/chart.js";
import { $ } from "../core/dom.js";
import { brl, monthLabel } from "../core/format.js";

const series = (label, values, color) => ({ label, data: values, backgroundColor: color, borderRadius: 4 });

export function renderHistoryChart(history) {
  renderChart($("#chart-history"), {
    type: "bar",
    data: {
      labels: history.map((h) => monthLabel(h.month).replace(" de ", "/")),
      datasets: [
        series("Receitas", history.map((h) => h.income / 100), "#2e9d5b"),
        series("Despesas", history.map((h) => h.expenses / 100), "#e5484d"),
      ],
    },
    options: {
      maintainAspectRatio: false,
      scales: { y: { ticks: { callback: (value) => brl.format(value) } }, x: { grid: { display: false } } },
      plugins: { tooltip: moneyTooltip((c) => c.dataset.label) },
    },
  });
}
