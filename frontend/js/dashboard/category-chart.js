import { destroyChart, moneyTooltip, renderChart } from "../components/chart.js";
import { $ } from "../core/dom.js";

export function renderCategoryChart(byCategory) {
  const canvas = $("#chart-categories");
  const empty = byCategory.length === 0;
  $("#empty-categories").hidden = !empty;
  canvas.parentElement.hidden = empty;
  if (empty) return destroyChart(canvas);
  renderChart(canvas, {
    type: "doughnut",
    data: {
      labels: byCategory.map((c) => c.name),
      datasets: [{ data: byCategory.map((c) => c.total / 100), backgroundColor: byCategory.map((c) => c.color), borderWidth: 0 }],
    },
    options: {
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: { legend: { position: "right" }, tooltip: moneyTooltip((c) => c.label) },
    },
  });
}
