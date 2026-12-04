const $ = (selector) => document.querySelector(selector);
const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const formatMoney = (cents) => brl.format((cents || 0) / 100);
const toCents = (text) => {
  if (!text) return 0;
  const clean = String(text).replace(/[^\d,.-]/g, "").replace(/\./g, "").replace(",", ".");
  return Math.round(parseFloat(clean) * 100) || 0;
};
const centsToInput = (cents) => (cents / 100).toFixed(2).replace(".", ",");
const escapeHtml = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pad = (n) => String(n).padStart(2, "0");
const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
};
const formatDate = (iso) => iso.split("-").reverse().join("/");

async function api(path, options = {}) {
  const response = await fetch("/api" + path, {
    headers: { "Content-Type": "application/json" }, ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : "Erro ao salvar");
  }
  return response.json();
}

function toast(message) {
  const el = $("#toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.remove("show"), 2500);
}

const state = { month: today().slice(0, 7), tab: "dashboard", accounts: [], categories: [] };
const charts = {};

function monthLabel(month) {
  const [year, m] = month.split("-").map(Number);
  const label = new Date(year, m - 1, 1).toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
  return label.charAt(0).toUpperCase() + label.slice(1);
}

function shiftMonth(delta) {
  const [year, m] = state.month.split("-").map(Number);
  const d = new Date(year, m - 1 + delta, 1);
  state.month = `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
  refresh();
}

const option = (value, label) => `<option value="${value}">${escapeHtml(label)}</option>`;

async function loadLookups() {
  [state.accounts, state.categories] = await Promise.all([api("/accounts"), api("/categories")]);
  $("#filter-account").innerHTML = option("", "Todas as contas") + state.accounts.map((a) => option(a.id, a.name)).join("");
  $("#filter-category").innerHTML = option("", "Todas as categorias") + state.categories.map((c) => option(c.id, c.name)).join("");
  $("#transaction-form").account_id.innerHTML = state.accounts.filter((a) => a.active).map((a) => option(a.id, a.name)).join("");
}

function fillCategorySelect(type, selectedId) {
  const select = $("#transaction-form").category_id;
  select.innerHTML = option("", "Sem categoria") + state.categories
    .filter((c) => c.type === type).map((c) => option(c.id, c.name)).join("");
  select.value = selectedId ?? "";
}

document.querySelectorAll("nav button").forEach((button) => button.addEventListener("click", () => {
  state.tab = button.dataset.tab;
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b === button));
  document.querySelectorAll(".tab").forEach((s) => (s.hidden = s.id !== "tab-" + state.tab));
  refresh();
}));
$("#month-prev").onclick = () => shiftMonth(-1);
$("#month-next").onclick = () => shiftMonth(1);

function refresh() {
  $("#month-label").textContent = monthLabel(state.month);
  $(".month-picker").style.visibility = ["dashboard", "transactions"].includes(state.tab) ? "visible" : "hidden";
  const renderers = { dashboard: renderDashboard, transactions: renderTransactions, accounts: renderAccounts, categories: renderCategories };
  return renderers[state.tab]();
}

async function renderDashboard() {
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
  const noExpenses = s.by_category.length === 0;
  $("#empty-categories").hidden = !noExpenses;
  $("#chart-categories").parentElement.hidden = noExpenses;
  charts.categories?.destroy();
  if (!noExpenses) {
    charts.categories = new Chart($("#chart-categories"), {
      type: "doughnut",
      data: {
        labels: s.by_category.map((c) => c.name),
        datasets: [{ data: s.by_category.map((c) => c.total / 100), backgroundColor: s.by_category.map((c) => c.color), borderWidth: 0 }],
      },
      options: {
        maintainAspectRatio: false, cutout: "62%",
        plugins: { legend: { position: "right" }, tooltip: { callbacks: { label: (c) => ` ${c.label}: ${brl.format(c.raw)}` } } },
      },
    });
  }

  charts.history?.destroy();
  charts.history = new Chart($("#chart-history"), {
    type: "bar",
    data: {
      labels: s.history.map((h) => monthLabel(h.month).replace(" de ", "/")),
      datasets: [
        { label: "Receitas", data: s.history.map((h) => h.income / 100), backgroundColor: "#2e9d5b", borderRadius: 4 },
        { label: "Despesas", data: s.history.map((h) => h.expenses / 100), backgroundColor: "#e5484d", borderRadius: 4 },
      ],
    },
    options: {
      maintainAspectRatio: false,
      scales: { y: { ticks: { callback: (v) => brl.format(v) } }, x: { grid: { display: false } } },
      plugins: { tooltip: { callbacks: { label: (c) => ` ${c.dataset.label}: ${brl.format(c.raw)}` } } },
    },
  });

  const total = s.expenses || 1;
  $("#category-bars").innerHTML = s.by_category.map((c) => `
    <li><div class="row"><span>${escapeHtml(c.name)}</span><span>${formatMoney(c.total)} · ${Math.round((c.total / total) * 100)}%</span></div>
    <div class="track"><div class="fill" style="width:${(c.total / total) * 100}%;background:${c.color}"></div></div></li>`).join("")
    || `<p class="empty">Sem despesas.</p>`;
  $("#top-expenses").innerHTML = s.top_expenses.map((e) => `
    <li><div><div>${escapeHtml(e.description || "(sem descrição)")}</div><small>${formatDate(e.date)} · ${escapeHtml(e.category_name || "Sem categoria")}</small></div>
    <span class="amount neg">${formatMoney(e.amount)}</span></li>`).join("") || `<p class="empty">Sem despesas.</p>`;
}

let transactions = [];
async function renderTransactions() {
  const params = new URLSearchParams({ month: state.month });
  if ($("#filter-account").value) params.set("account_id", $("#filter-account").value);
  if ($("#filter-category").value) params.set("category_id", $("#filter-category").value);
  if ($("#filter-search").value.trim()) params.set("search", $("#filter-search").value.trim());
  transactions = await api(`/transactions?${params}`);
  $("#empty-transactions").hidden = transactions.length > 0;
  $("#transactions-table").innerHTML = transactions.map((t) => `
    <tr data-id="${t.id}">
      <td>${formatDate(t.date)}</td>
      <td class="description">${escapeHtml(t.description || "—")}</td>
      <td><span class="tag"><span class="dot" style="background:${t.category_color || "#a1a1aa"}"></span>${escapeHtml(t.category_name || "Sem categoria")}</span></td>
      <td>${escapeHtml(t.account_name)}</td>
      <td class="right ${t.type === "income" ? "pos" : "neg"}">${t.type === "income" ? "+" : "−"} ${formatMoney(t.amount)}</td>
    </tr>`).join("");
}
$("#transactions-table").addEventListener("click", (e) => {
  const row = e.target.closest("tr");
  if (row) openTransaction(transactions.find((t) => t.id == row.dataset.id));
});
let searchTimer;
$("#filter-search").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(renderTransactions, 250);
});
$("#filter-account").onchange = renderTransactions;
$("#filter-category").onchange = renderTransactions;

let editingTransaction = null;
function openTransaction(t = null) {
  editingTransaction = t;
  const form = $("#transaction-form");
  $("#transaction-title").textContent = t ? "Editar lançamento" : "Novo lançamento";
  $("#transaction-delete").hidden = !t;
  const type = t?.type || "expense";
  form.type.value = type;
  form.amount.value = t ? centsToInput(t.amount) : "";
  form.description.value = t?.description || "";
  form.date.value = t?.date || (today().startsWith(state.month) ? today() : state.month + "-01");
  fillCategorySelect(type, t?.category_id);
  if (t) form.account_id.value = t.account_id;
  $("#transaction-modal").showModal();
  form.amount.focus();
}
$("#new-transaction").onclick = () => openTransaction();
$("#fab").onclick = () => openTransaction();
$("#transaction-form").querySelectorAll("input[name=type]").forEach((radio) =>
  radio.addEventListener("change", (e) => fillCategorySelect(e.target.value)));
$("#transaction-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const body = {
    type: form.type.value,
    amount: toCents(form.amount.value),
    description: form.description.value.trim(),
    date: form.date.value,
    account_id: Number(form.account_id.value),
    category_id: form.category_id.value ? Number(form.category_id.value) : null,
  };
  if (body.amount <= 0) return toast("Informe um valor maior que zero");
  if (!body.account_id) return toast("Cadastre uma conta primeiro");
  try {
    if (editingTransaction) await api(`/transactions/${editingTransaction.id}`, { method: "PUT", body });
    else await api("/transactions", { method: "POST", body });
    $("#transaction-modal").close();
    toast("Lançamento salvo");
    refresh();
  } catch (err) { toast(err.message); }
});
$("#transaction-delete").onclick = async () => {
  if (!confirm("Excluir este lançamento?")) return;
  await api(`/transactions/${editingTransaction.id}`, { method: "DELETE" });
  $("#transaction-modal").close();
  toast("Lançamento excluído");
  refresh();
};

const ACCOUNT_TYPES = { checking: "Conta corrente", savings: "Poupança", credit_card: "Cartão de crédito", cash: "Dinheiro", investment: "Investimento", crypto: "Cripto" };
async function renderAccounts() {
  await loadLookups();
  $("#accounts-list").innerHTML = state.accounts.map((a) => `
    <div class="card account ${a.active ? "" : "inactive"}" data-id="${a.id}" style="--color:${a.color}">
      <span>${escapeHtml(a.name)} · ${ACCOUNT_TYPES[a.type] || a.type}${a.active ? "" : " (inativa)"}</span>
      <strong class="${a.balance < 0 ? "neg" : ""}">${formatMoney(a.balance)}</strong>
    </div>`).join("");
}
let editingAccount = null;
function openAccount(a = null) {
  editingAccount = a;
  const form = $("#account-form");
  form.name.value = a?.name || "";
  form.type.value = a?.type || "checking";
  form.initial_balance.value = a ? centsToInput(a.initial_balance) : "";
  form.color.value = a?.color || "#4f7cff";
  form.active.checked = a ? !!a.active : true;
  $("#account-delete").hidden = !a;
  $("#account-modal").showModal();
}
$("#new-account").onclick = () => openAccount();
$("#accounts-list").addEventListener("click", (e) => {
  const card = e.target.closest(".account");
  if (card) openAccount(state.accounts.find((a) => a.id == card.dataset.id));
});
$("#account-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const body = {
    name: form.name.value.trim(), type: form.type.value, initial_balance: toCents(form.initial_balance.value),
    color: form.color.value, active: form.active.checked,
  };
  try {
    if (editingAccount) await api(`/accounts/${editingAccount.id}`, { method: "PUT", body });
    else await api("/accounts", { method: "POST", body });
    $("#account-modal").close();
    toast("Conta salva");
    renderAccounts();
  } catch (err) { toast(err.message); }
});
$("#account-delete").onclick = async () => {
  if (!confirm("Excluir esta conta?")) return;
  try {
    await api(`/accounts/${editingAccount.id}`, { method: "DELETE" });
    $("#account-modal").close();
    toast("Conta excluída");
    renderAccounts();
  } catch (err) { toast(err.message); }
};

async function renderCategories() {
  await loadLookups();
  const item = (c) => `<li class="clickable" data-id="${c.id}"><span class="dot" style="background:${c.color}"></span>${escapeHtml(c.name)}</li>`;
  $("#categories-expense").innerHTML = state.categories.filter((c) => c.type === "expense").map(item).join("");
  $("#categories-income").innerHTML = state.categories.filter((c) => c.type === "income").map(item).join("");
}
let editingCategory = null;
function openCategory(c = null) {
  editingCategory = c;
  const form = $("#category-form");
  form.name.value = c?.name || "";
  form.type.value = c?.type || "expense";
  form.color.value = c?.color || "#888888";
  $("#category-delete").hidden = !c;
  $("#category-modal").showModal();
}
$("#new-category").onclick = () => openCategory();
["#categories-expense", "#categories-income"].forEach((selector) => $(selector).addEventListener("click", (e) => {
  const li = e.target.closest("li");
  if (li) openCategory(state.categories.find((c) => c.id == li.dataset.id));
}));
$("#category-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const body = {
    name: form.name.value.trim(), type: form.type.value, color: form.color.value,
    monthly_budget: editingCategory?.monthly_budget ?? null,
  };
  try {
    if (editingCategory) await api(`/categories/${editingCategory.id}`, { method: "PUT", body });
    else await api("/categories", { method: "POST", body });
    $("#category-modal").close();
    toast("Categoria salva");
    renderCategories();
  } catch (err) { toast(err.message); }
});
$("#category-delete").onclick = async () => {
  if (!confirm("Excluir esta categoria? Os lançamentos dela ficarão 'Sem categoria'.")) return;
  await api(`/categories/${editingCategory.id}`, { method: "DELETE" });
  $("#category-modal").close();
  toast("Categoria excluída");
  renderCategories();
};

document.querySelectorAll("dialog .cancel").forEach((button) => (button.onclick = () => button.closest("dialog").close()));

loadLookups().then(refresh);
