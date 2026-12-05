import { brl } from "../core/format.js";

const instances = new Map();

export function destroyChart(canvas) {
  instances.get(canvas.id)?.destroy();
  instances.delete(canvas.id);
}

export function renderChart(canvas, config) {
  destroyChart(canvas);
  Chart.defaults.color = getComputedStyle(document.body).color;
  instances.set(canvas.id, new Chart(canvas, config));
}

export const moneyTooltip = (labelOf) => ({
  callbacks: { label: (context) => ` ${labelOf(context)}: ${brl.format(context.raw)}` },
});
