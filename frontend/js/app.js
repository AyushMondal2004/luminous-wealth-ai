/**
 * Luminous Wealth AI — App Core
 * Global state management, navigation, utilities, and event wiring.
 * Load this BEFORE page-specific scripts.
 *
 * Depends on: api.js
 */

window.LWApp = (() => {

  // ─── State ──────────────────────────────────────────────────────────────
  const state = {
    apiOnline:    false,
    currentPage:  "dashboard",
    user:         null,
    summary:      null,      // Last fetched dashboard summary
    pendingAlerts: 0,
  };

  // ─── DOM shorthand ───────────────────────────────────────────────────────
  const $ = id => document.getElementById(id);

  // ═══════════════════════════════════════════════════════════════════════
  // TOAST
  // ═══════════════════════════════════════════════════════════════════════
  let _toastTimer = null;

  function toast(message, type = "info", duration = 3000) {
    let el = $("lw-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "lw-toast";
      el.className = "toast";
      document.body.appendChild(el);
    }
    el.textContent = message;
    el.className = `toast show ${type}`;
    clearTimeout(_toastTimer);
    _toastTimer = setTimeout(() => el.classList.remove("show"), duration);
  }

  // ═══════════════════════════════════════════════════════════════════════
  // MODAL
  // ═══════════════════════════════════════════════════════════════════════
  function showModal(id)  {
    const el = $(id);
    if (el) { el.style.display = "flex"; el.classList.add("animate-fadeIn"); }
  }
  function hideModal(id)  {
    const el = $(id);
    if (el) el.style.display = "none";
  }
  function closeOnBackdrop(event, modalId) {
    if (event.target.id === modalId) hideModal(modalId);
  }

  // ═══════════════════════════════════════════════════════════════════════
  // API STATUS
  // ═══════════════════════════════════════════════════════════════════════
  async function checkAPI() {
    const dotEl   = $("api-status-dot");
    const labelEl = $("api-status-label");
    try {
      const res = await fetch("http://localhost:8000/health", { signal: AbortSignal.timeout(3000) });
      state.apiOnline = res.ok;
    } catch {
      state.apiOnline = false;
    }

    if (dotEl) {
      dotEl.className = `pulse-dot ${state.apiOnline ? "pulse-dot-success" : "pulse-dot-error"}`;
    }
    if (labelEl) {
      labelEl.textContent = state.apiOnline ? "API Online" : "API Offline";
      labelEl.style.color = state.apiOnline ? "var(--secondary)" : "var(--error)";
    }

    return state.apiOnline;
  }

  // ═══════════════════════════════════════════════════════════════════════
  // USER
  // ═══════════════════════════════════════════════════════════════════════
  async function loadUser() {
    const user = await LW.Auth.me();
    if (user) {
      state.user = user;
      // Update any user-display elements
      document.querySelectorAll("[data-user-name]").forEach(el => {
        el.textContent = user.name || "User";
      });
      document.querySelectorAll("[data-user-email]").forEach(el => {
        el.textContent = user.email || "";
      });
      document.querySelectorAll("[data-user-initial]").forEach(el => {
        el.textContent = (user.name || "U")[0].toUpperCase();
      });
    }
    return user;
  }

  // ═══════════════════════════════════════════════════════════════════════
  // ALERT BADGE
  // ═══════════════════════════════════════════════════════════════════════
  async function refreshAlertBadge() {
    const stats = await LW.Anomaly.stats();
    if (!stats) return;
    state.pendingAlerts = stats.pending || 0;
    const badge = $("alert-nav-badge");
    if (badge) {
      if (state.pendingAlerts > 0) {
        badge.textContent = state.pendingAlerts;
        badge.classList.remove("hidden");
      } else {
        badge.classList.add("hidden");
      }
    }
  }

  // ═══════════════════════════════════════════════════════════════════════
  // NAVIGATION (SPA-style page switching for index.html)
  // ═══════════════════════════════════════════════════════════════════════
  function showPage(name) {
    // Hide all pages
    document.querySelectorAll("[data-page]").forEach(p => {
      p.style.display = "none";
      p.classList.remove("animate-fadeIn");
    });

    // Show target
    const page = $(`page-${name}`);
    if (page) {
      page.style.display = name === "chat" ? "flex" : "block";
      page.classList.add("animate-fadeIn");
    }

    // Update active nav links
    document.querySelectorAll("[data-nav]").forEach(el => {
      el.classList.toggle("active", el.dataset.nav === name);
    });

    state.currentPage = name;

    // Trigger page-specific loaders
    const loaders = {
      dashboard: () => window.loadDashboard?.(),
      analytics: () => window.loadAnalytics?.(),
      goals:     () => window.loadGoals?.(),
      alerts:    () => window.loadAlerts?.(),
      chat:      () => window.initChat?.(),
      profile:   () => window.loadProfile?.(),
    };
    loaders[name]?.();
  }

  // ═══════════════════════════════════════════════════════════════════════
  // FORMAT HELPERS
  // ═══════════════════════════════════════════════════════════════════════
  const fmt = {
    currency(n, decimals = 2) {
      return "$" + (n || 0).toLocaleString("en-US", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      });
    },
    compact(n) {
      if (n >= 1_000_000) return "$" + (n / 1_000_000).toFixed(1) + "M";
      if (n >= 1_000)     return "$" + (n / 1_000).toFixed(1) + "k";
      return "$" + Math.round(n);
    },
    percent(n, decimals = 1) {
      return (n || 0).toFixed(decimals) + "%";
    },
    date(d, options = {}) {
      const defaults = { month: "short", day: "numeric" };
      return new Date(d).toLocaleDateString("en-US", { ...defaults, ...options });
    },
    datetime(d) {
      return new Date(d).toLocaleString("en-US", {
        month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
      });
    },
    timeAgo(d) {
      const diff = Date.now() - new Date(d).getTime();
      const mins  = Math.floor(diff / 60000);
      const hours = Math.floor(diff / 3600000);
      const days  = Math.floor(diff / 86400000);
      if (mins  < 1)  return "just now";
      if (mins  < 60) return `${mins}m ago`;
      if (hours < 24) return `${hours}h ago`;
      return `${days}d ago`;
    },
  };

  // ═══════════════════════════════════════════════════════════════════════
  // CATEGORY HELPERS
  // ═══════════════════════════════════════════════════════════════════════
  const CAT_COLORS = {
    "Food & Dining":  "#00e475",
    "Housing":        "#6e9bff",
    "Transportation": "#c8b1f0",
    "Entertainment":  "#ff716c",
    "Shopping":       "#ffb400",
    "Healthcare":     "#00d46c",
    "Travel":         "#92b2ff",
    "Utilities":      "#e1cfff",
    "Education":      "#2778fe",
    "Income":         "#00e475",
    "Other":          "#8888a0",
  };

  const CAT_ICONS = {
    "Food & Dining":  "restaurant",
    "Housing":        "home",
    "Transportation": "directions_car",
    "Entertainment":  "movie",
    "Shopping":       "shopping_bag",
    "Healthcare":     "health_and_safety",
    "Travel":         "flight",
    "Utilities":      "bolt",
    "Education":      "school",
    "Income":         "payments",
    "Other":          "receipt",
  };

  function catColor(cat) { return CAT_COLORS[cat] || "#8888a0"; }
  function catIcon(cat)  { return CAT_ICONS[cat]  || "receipt"; }

  // ═══════════════════════════════════════════════════════════════════════
  // SEED DEMO DATA
  // ═══════════════════════════════════════════════════════════════════════
  async function seedDemo(silent = false) {
    if (!silent) toast("Seeding demo data...", "info", 5000);
    await LW.seedDemoData();
    if (!silent) toast("✅ Demo data ready!", "success");
    return true;
  }

  // ═══════════════════════════════════════════════════════════════════════
  // LOADING STATES
  // ═══════════════════════════════════════════════════════════════════════
  function setLoading(id, loading = true) {
    const el = $(id);
    if (!el) return;
    if (loading) {
      el.dataset.originalContent = el.innerHTML;
      el.innerHTML = `<div class="spinner spinner-sm" style="display:inline-block"></div>`;
      el.disabled = true;
    } else {
      el.innerHTML = el.dataset.originalContent || el.innerHTML;
      el.disabled = false;
    }
  }

  function showSkeleton(containerId, lines = 3) {
    const el = $(containerId);
    if (!el) return;
    el.innerHTML = Array(lines).fill(0).map((_, i) => `
      <div class="skeleton" style="height:${i === 0 ? 24 : 14}px;width:${60 + Math.random() * 35}%;margin-bottom:10px;border-radius:6px"></div>
    `).join("");
  }

  // ═══════════════════════════════════════════════════════════════════════
  // KEYBOARD SHORTCUTS
  // ═══════════════════════════════════════════════════════════════════════
  function initKeyboard() {
    document.addEventListener("keydown", e => {
      // Escape — close any open modal
      if (e.key === "Escape") {
        document.querySelectorAll("[id$='-modal']").forEach(m => {
          if (m.style.display !== "none") hideModal(m.id);
        });
      }
      // Ctrl/Cmd + K — focus search or chat input
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        const input = $("chat-input") || document.querySelector("input[type='text']");
        input?.focus();
      }
    });
  }

  // ═══════════════════════════════════════════════════════════════════════
  // GLOBAL INIT
  // ═══════════════════════════════════════════════════════════════════════
  async function init() {
    initKeyboard();
    await checkAPI();
    loadUser();
    refreshAlertBadge();

    // Poll API status every 30s
    setInterval(checkAPI, 30_000);
    // Poll alert badge every 60s
    setInterval(refreshAlertBadge, 60_000);
  }

  // ─── Public API ─────────────────────────────────────────────────────────
  return {
    state,
    toast,
    showModal,
    hideModal,
    closeOnBackdrop,
    checkAPI,
    loadUser,
    refreshAlertBadge,
    showPage,
    fmt,
    catColor,
    catIcon,
    seedDemo,
    setLoading,
    showSkeleton,
    init,
    CAT_COLORS,
    CAT_ICONS,
  };
})();

// Auto-init when DOM is ready
document.addEventListener("DOMContentLoaded", () => LWApp.init());