import { brl, escapeHtml, formatDate, formatMoney, monthLabel } from "./format.js";
import { state } from "./state.js";
import { $, api } from "./ui.js";

const charts = {};

function renderCategoryChart(byCategory) {
  const empty = byCategory.length === 0;
  $("#empty-categories").hidden = !empty;
  $("#chart-categories").parentElement.hidden = empty;
  charts.categories?.destroy();
  charts.categories = empty ? null : new Chart($("#chart-categories"), {
    type: "doughnut",
    data: {
      labels: byCategory.map((c) => c.name),
      datasets: [{ data: byCategory.map((c) => c.total / 100), backgroundColor: byCategory.map((c) => c.color), borderWidth: 0 }],
    },
    options: {
      maintainAspectRatio: false, cutout: "62%",
      plugins: { legend: { position: "right" }, tooltip: { callbacks: { label: (c) => ` ${c.label}: ${brl.format(c.raw)}` } } },
    },
  });
}

function renderHistoryChart(history) {
  charts.history?.destroy();
  charts.history = new Chart($("#chart-history"), {
    type: "bar",
    data: {
      labels: history.map((h) => monthLabel(h.month).replace(" de ", "/")),
      datasets: [
        { label: "Receitas", data: history.map((h) => h.income / 100), backgroundColor: "#2e9d5b", borderRadius: 4 },
        { label: "Despesas", data: history.map((h) => h.expenses / 100), backgroundColor: "#e5484d", borderRadius: 4 },
      ],
    },
    options: {
      maintainAspectRatio: false,
      scales: { y: { ticks: { callback: (v) => brl.format(v) } }, x: { grid: { display: false } } },
      plugins: { tooltip: { callbacks: { label: (c) => ` ${c.dataset.label}: ${brl.format(c.raw)}` } } },
    },
  });
}

export async function renderDashboard() {
  const s = await api(`/summary?month=${state.month}`);
  $("#kpi-income").textContent = formatMoney(s.income);
  $("#kpi-expenses").textContent = formatMoney(s.expenses);
  const monthBalance = $("#kpi-month-balance");
  monthBalance.textContent = formatMoney(s.month_balance);
  monthBalance.className = s.month_balance >= 0 ? "pos" : "neg";
  const netWorth = $("#kpi-net-worth");
  netWorth.textContent = formatMoney(s.net_worth);
  netWorth.className = s.net_worth >= 0 ? "" : "neg";

  Chart.defaults.color = getComputedStyle(document.body).color;
  renderCategoryChart(s.by_category);
  renderHistoryChart(s.history);

  const total = s.expenses || 1;
  $("#category-bars").innerHTML = s.by_category.map((c) => `
    <li><div class="row"><span>${escapeHtml(c.name)}</span><span>${formatMoney(c.total)} · ${Math.round((c.total / total) * 100)}%</span></div>
    <div class="track"><div class="fill" style="width:${(c.total / total) * 100}%;background:${c.color}"></div></div></li>`).join("")
    || `<p class="empty">Sem despesas.</p>`;
  $("#top-expenses").innerHTML = s.top_expenses.map((e) => `
    <li><div><div>${escapeHtml(e.description || "(sem descrição)")}</div><small>${formatDate(e.date)} · ${escapeHtml(e.category_name || "Sem categoria")}</small></div>
    <span class="amount neg">${formatMoney(e.amount)}</span></li>`).join("") || `<p class="empty">Sem despesas.</p>`;
}
