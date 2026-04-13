/**
 * Luminous Wealth AI — API Client
 * Connects frontend to FastAPI backend
 */

const API_BASE = "http://localhost:8000";

async function apiFetch(path, options = {}) {
  const token = localStorage.getItem("lw_token");
  const headers = {
    "Content-Type": "application/json",
    ...(token && { Authorization: `Bearer ${token}` }),
    ...options.headers,
  };

  try {
    const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  } catch (e) {
    console.warn(`API call failed: ${path}`, e.message);
    return null;
  }
}

// ─── Auth ──────────────────────────────────────────────────────────────────
const Auth = {
  async register(data) {
    return apiFetch("/auth/register", { method: "POST", body: JSON.stringify(data) });
  },
  async login(email, password) {
    const r = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    if (r?.access_token) localStorage.setItem("lw_token", r.access_token);
    return r;
  },
  async me() {
    return apiFetch("/auth/me");
  },
};

// ─── Transactions ─────────────────────────────────────────────────────────
const Transactions = {
  list(limit = 50, category = null) {
    let url = `/transactions/?limit=${limit}`;
    if (category) url += `&category=${encodeURIComponent(category)}`;
    return apiFetch(url);
  },
  create(data) {
    return apiFetch("/transactions/", { method: "POST", body: JSON.stringify(data) });
  },
  categories(days = 30) {
    return apiFetch(`/transactions/categories?days=${days}`);
  },
  monthlySummary(months = 6) {
    return apiFetch(`/transactions/monthly-summary?months=${months}`);
  },
  delete(id) {
    return apiFetch(`/transactions/${id}`, { method: "DELETE" });
  },
};

// ─── Analytics ────────────────────────────────────────────────────────────
const Analytics = {
  trend(days = 30) {
    return apiFetch(`/analytics/spending-trend?days=${days}`);
  },
  heatmap() {
    return apiFetch("/analytics/heatmap");
  },
  categoryBreakdown(days = 30) {
    return apiFetch(`/analytics/category-breakdown?days=${days}`);
  },
  summary() {
    return apiFetch("/analytics/dashboard-summary");
  },
};

// ─── AI Advisor ───────────────────────────────────────────────────────────
const AIAdvisor = {
  chat(message, includeContext = true) {
    return apiFetch("/ai/chat", {
      method: "POST",
      body: JSON.stringify({ message, include_financial_context: includeContext }),
    });
  },
  analyze(periodDays = 30) {
    return apiFetch("/ai/analyze", {
      method: "POST",
      body: JSON.stringify({ period_days: periodDays }),
    });
  },
  quickInsights() {
    return apiFetch("/ai/quick-insights");
  },
  predict() {
    return apiFetch("/ai/predict");
  },
};

// ─── Anomaly ──────────────────────────────────────────────────────────────
const Anomaly = {
  alerts(status = null) {
    let url = "/anomaly/alerts";
    if (status) url += `?status=${status}`;
    return apiFetch(url);
  },
  check(data) {
    return apiFetch("/anomaly/check", { method: "POST", body: JSON.stringify(data) });
  },
  resolve(id) {
    return apiFetch(`/anomaly/${id}/resolve`, { method: "PUT" });
  },
  block(id) {
    return apiFetch(`/anomaly/${id}/block`, { method: "PUT" });
  },
  stats() {
    return apiFetch("/anomaly/stats");
  },
};

// ─── Goals ────────────────────────────────────────────────────────────────
const Goals = {
  list() {
    return apiFetch("/goals/");
  },
  create(data) {
    return apiFetch("/goals/", { method: "POST", body: JSON.stringify(data) });
  },
  update(id, data) {
    return apiFetch(`/goals/${id}`, { method: "PUT", body: JSON.stringify(data) });
  },
  deposit(id, amount) {
    return apiFetch(`/goals/${id}/deposit?amount=${amount}`, { method: "PATCH" });
  },
  delete(id) {
    return apiFetch(`/goals/${id}`, { method: "DELETE" });
  },
};

// ─── Demo data seeder ─────────────────────────────────────────────────────
async function seedDemoData() {
  const demoTransactions = [
    { amount: 8000, type: "income",  merchant: "Employer Salary",  category: "Income",       date: new Date(Date.now() - 1 * 86400000).toISOString() },
    { amount: 1800, type: "expense", merchant: "Apartment Rent",   category: "Housing",      date: new Date(Date.now() - 2 * 86400000).toISOString() },
    { amount: 299,  type: "expense", merchant: "Apple Store",      category: "Shopping",     date: new Date(Date.now() - 1 * 86400000).toISOString() },
    { amount: 84,   type: "expense", merchant: "L'Artisan Paris",  category: "Food & Dining",date: new Date(Date.now() - 2 * 86400000).toISOString() },
    { amount: 112,  type: "expense", merchant: "ConEd Electric",   category: "Utilities",    date: new Date(Date.now() - 3 * 86400000).toISOString() },
    { amount: 45,   type: "expense", merchant: "Starbucks",        category: "Food & Dining",date: new Date(Date.now() - 4 * 86400000).toISOString() },
    { amount: 200,  type: "expense", merchant: "Netflix+Spotify",  category: "Entertainment",date: new Date(Date.now() - 5 * 86400000).toISOString() },
    { amount: 350,  type: "expense", merchant: "Amazon Shopping",  category: "Shopping",     date: new Date(Date.now() - 6 * 86400000).toISOString() },
    { amount: 120,  type: "expense", merchant: "Uber",             category: "Transportation",date: new Date(Date.now() - 7 * 86400000).toISOString() },
    { amount: 2400, type: "income",  merchant: "Freelance Project",category: "Income",       date: new Date(Date.now() - 10 * 86400000).toISOString() },
    { amount: 500,  type: "expense", merchant: "Gym + Health",     category: "Healthcare",   date: new Date(Date.now() - 12 * 86400000).toISOString() },
    { amount: 800,  type: "expense", merchant: "Zomato + Swiggy",  category: "Food & Dining",date: new Date(Date.now() - 14 * 86400000).toISOString() },
  ];

  for (const txn of demoTransactions) {
    await Transactions.create(txn);
  }

  const demoGoals = [
    { name: "Emergency Fund", target_amount: 25000, saved_amount: 18450, icon: "verified_user", color: "primary" },
    { name: "New Car",        target_amount: 45000, saved_amount: 12000, icon: "directions_car", color: "secondary" },
    { name: "Vacation",       target_amount: 5000,  saved_amount: 4200,  icon: "beach_access", color: "tertiary" },
  ];

  for (const goal of demoGoals) {
    await Goals.create(goal);
  }

  console.log("✅ Demo data seeded!");
}

// Export for use in other scripts
window.LW = { Auth, Transactions, Analytics, AIAdvisor, Anomaly, Goals, seedDemoData };