import { api } from "../core/api.js";
import { state } from "../core/state.js";
import { renderCategoryBars } from "./category-bars.js";
import { renderCategoryChart } from "./category-chart.js";
import { renderHistoryChart } from "./history-chart.js";
import { renderKpis } from "./kpis.js";
import { renderTopExpenses } from "./top-expenses.js";

export async function render() {
  const summary = await api(`/summary?month=${state.month}`);
  renderKpis(summary);
  renderCategoryChart(summary.by_category);
  renderHistoryChart(summary.history);
  renderCategoryBars(summary.by_category, summary.expenses);
  renderTopExpenses(summary.top_expenses);
}
