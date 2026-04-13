/**
 * Luminous Wealth AI — Charts Module
 * Centralised Chart.js factory functions used across all pages.
 * Import this AFTER Chart.js: <script src="js/charts.js"></script>
 *
 * Usage:
 *   const chart = LWCharts.spendingLine("canvasId", labels, data);
 *   const chart = LWCharts.categoryDonut("canvasId", categories);
 *   const chart = LWCharts.monthlyBar("canvasId", monthlyData);
 *   const chart = LWCharts.predictionBar("canvasId", predictions);
 *   LWCharts.destroy(chart);
 */

window.LWCharts = (() => {

  // ─── Design tokens (must match design-system.css) ─────────────────────
  const COLORS = {
    primary:   "#6e9bff",
    secondary: "#00e475",
    tertiary:  "#c8b1f0",
    error:     "#ff716c",
    warning:   "#ffb400",
    muted:     "#8888a0",
    border:    "rgba(37,37,48,0.5)",
    gridLine:  "rgba(37,37,48,0.45)",
    tooltipBg: "#18181e",
  };

  const CATEGORY_COLORS = {
    "Food & Dining":  "#00e475",
    "Housing":        "#6e9bff",
    "Transportation": "#c8b1f0",
    "Entertainment":  "#ff716c",
    "Shopping":       "#ffb400",
    "Healthcare":     "#00d46c",
    "Travel":         "#92b2ff",
    "Utilities":      "#e1cfff",
    "Education":      "#2778fe",
    "Investments":    "#a0c4ff",
    "Income":         "#00e475",
    "Other":          "#8888a0",
  };

  // ─── Shared Chart.js defaults ─────────────────────────────────────────
  const TOOLTIP_DEFAULTS = {
    backgroundColor: COLORS.tooltipBg,
    titleColor:      COLORS.muted,
    bodyColor:       "#e2e2f0",
    borderColor:     COLORS.border,
    borderWidth:     1,
    padding:         12,
    cornerRadius:    10,
    displayColors:   false,
  };

  const X_AXIS_DEFAULTS = {
    grid:  { display: false },
    ticks: { color: COLORS.muted, font: { size: 10, family: "Space Grotesk" }, maxTicksLimit: 10 },
    border: { color: "transparent" },
  };

  const Y_AXIS_DEFAULTS = {
    grid:  { color: COLORS.gridLine, drawBorder: false },
    ticks: { color: COLORS.muted, font: { size: 10, family: "Space Grotesk" } },
    border: { color: "transparent" },
  };

  // ─── Utility ──────────────────────────────────────────────────────────
  function getCatColor(cat) {
    return CATEGORY_COLORS[cat] || COLORS.muted;
  }

  function fmtCurrency(n) {
    if (n >= 1000) return "$" + (n / 1000).toFixed(1) + "k";
    return "$" + n.toLocaleString("en-US", { maximumFractionDigits: 0 });
  }

  function fmtFull(n) {
    return "$" + (n || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function destroy(chart) {
    if (chart && typeof chart.destroy === "function") {
      chart.destroy();
    }
  }

  // ─── Create linear gradient fill ─────────────────────────────────────
  function makeGradient(ctx, color, height = 280) {
    const grad = ctx.createLinearGradient(0, 0, 0, height);
    const hex  = color.startsWith("#") ? color : COLORS.primary;
    const r    = parseInt(hex.slice(1, 3), 16);
    const g    = parseInt(hex.slice(3, 5), 16);
    const b    = parseInt(hex.slice(5, 7), 16);
    grad.addColorStop(0,   `rgba(${r},${g},${b},0.30)`);
    grad.addColorStop(0.6, `rgba(${r},${g},${b},0.06)`);
    grad.addColorStop(1,   `rgba(${r},${g},${b},0.00)`);
    return grad;
  }

  // ═══════════════════════════════════════════════════════════════════════
  // 1. Spending Line Chart (Dashboard + Analytics trend)
  // ═══════════════════════════════════════════════════════════════════════
  /**
   * @param {string} canvasId
   * @param {string[]} labels     — date strings
   * @param {number[]} data       — daily amounts
   * @param {string}  [color]     — hex color, defaults to primary
   */
  function spendingLine(canvasId, labels, data, color = COLORS.primary) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    const ctx  = canvas.getContext("2d");
    const grad = makeGradient(ctx, color);

    return new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [{
          label:           "Spending",
          data,
          borderColor:     color,
          backgroundColor: grad,
          borderWidth:     2,
          fill:            true,
          tension:         0.4,
          pointRadius:     data.length > 60 ? 0 : 3,
          pointHoverRadius: 5,
          pointBackgroundColor: color,
          pointBorderColor:     "transparent",
        }],
      },
      options: {
        responsive:          true,
        maintainAspectRatio: false,
        animation:           { duration: 600, easing: "easeOutCubic" },
        plugins: {
          legend:  { display: false },
          tooltip: {
            ...TOOLTIP_DEFAULTS,
            callbacks: {
              title:  items => items[0].label,
              label:  item  => ` ${fmtFull(item.parsed.y)}`,
            },
          },
        },
        scales: {
          x: X_AXIS_DEFAULTS,
          y: {
            ...Y_AXIS_DEFAULTS,
            ticks: {
              ...Y_AXIS_DEFAULTS.ticks,
              callback: v => fmtCurrency(v),
            },
          },
        },
        interaction: { mode: "index", intersect: false },
      },
    });
  }

  // ═══════════════════════════════════════════════════════════════════════
  // 2. Category Donut Chart
  // ═══════════════════════════════════════════════════════════════════════
  /**
   * @param {string} canvasId
   * @param {Array<{category, amount, percentage}>} categories
   */
  function categoryDonut(canvasId, categories) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    const top5   = categories.slice(0, 5);

    return new Chart(canvas.getContext("2d"), {
      type: "doughnut",
      data: {
        labels: top5.map(c => c.category),
        datasets: [{
          data:            top5.map(c => c.amount),
          backgroundColor: top5.map(c => getCatColor(c.category)),
          borderWidth:     2,
          borderColor:     "#111115",
          hoverBorderColor: "transparent",
          hoverOffset:     6,
        }],
      },
      options: {
        responsive:          true,
        maintainAspectRatio: false,
        cutout:              "72%",
        animation:           { duration: 700, easing: "easeOutCubic" },
        plugins: {
          legend:  { display: false },
          tooltip: {
            ...TOOLTIP_DEFAULTS,
            displayColors: true,
            callbacks: {
              label: ctx => {
                const item = top5[ctx.dataIndex];
                return ` ${fmtFull(ctx.parsed)} — ${item?.percentage ?? 0}%`;
              },
            },
          },
        },
      },
    });
  }

  // ═══════════════════════════════════════════════════════════════════════
  // 3. Monthly Bar Chart (Income vs Expense)
  // ═══════════════════════════════════════════════════════════════════════
  /**
   * @param {string} canvasId
   * @param {Array<{month, total_income, total_expense}>} monthly
   */
  function monthlyBar(canvasId, monthly) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;

    return new Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: monthly.map(m => m.month),
        datasets: [
          {
            label:           "Income",
            data:            monthly.map(m => m.total_income),
            backgroundColor: "rgba(0,228,117,0.55)",
            borderRadius:    { topLeft: 6, topRight: 6 },
            borderSkipped:   false,
          },
          {
            label:           "Expenses",
            data:            monthly.map(m => m.total_expense),
            backgroundColor: "rgba(110,155,255,0.55)",
            borderRadius:    { topLeft: 6, topRight: 6 },
            borderSkipped:   false,
          },
        ],
      },
      options: {
        responsive:          true,
        maintainAspectRatio: false,
        animation:           { duration: 600 },
        plugins: {
          legend: {
            display: true,
            position: "top",
            align:    "end",
            labels:   { color: COLORS.muted, font: { size: 10, family: "Space Grotesk" }, boxWidth: 10, boxHeight: 10, borderRadius: 4, useBorderRadius: true },
          },
          tooltip: {
            ...TOOLTIP_DEFAULTS,
            displayColors: true,
            callbacks: { label: ctx => ` ${ctx.dataset.label}: ${fmtFull(ctx.parsed.y)}` },
          },
        },
        scales: {
          x: X_AXIS_DEFAULTS,
          y: {
            ...Y_AXIS_DEFAULTS,
            ticks: { ...Y_AXIS_DEFAULTS.ticks, callback: v => fmtCurrency(v) },
          },
        },
      },
    });
  }

  // ═══════════════════════════════════════════════════════════════════════
  // 4. Prediction Horizontal Bar
  // ═══════════════════════════════════════════════════════════════════════
  /**
   * @param {string} canvasId
   * @param {Array<{category, predicted_amount, trend}>} predictions
   */
  function predictionBar(canvasId, predictions) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    const sorted = [...predictions]
      .filter(p => p.predicted_amount > 0)
      .sort((a, b) => b.predicted_amount - a.predicted_amount)
      .slice(0, 8);

    const trendColor = t => t === "up" ? COLORS.error : t === "down" ? COLORS.secondary : COLORS.muted;

    return new Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: sorted.map(p => p.category),
        datasets: [{
          label:           "Predicted Spend",
          data:            sorted.map(p => p.predicted_amount),
          backgroundColor: sorted.map(p => trendColor(p.trend) + "70"),
          borderColor:     sorted.map(p => trendColor(p.trend)),
          borderWidth:     1,
          borderRadius:    6,
          borderSkipped:   false,
        }],
      },
      options: {
        indexAxis:           "y",
        responsive:          true,
        maintainAspectRatio: false,
        animation:           { duration: 600, easing: "easeOutCubic" },
        plugins: {
          legend:  { display: false },
          tooltip: {
            ...TOOLTIP_DEFAULTS,
            callbacks: { label: ctx => ` Predicted: ${fmtFull(ctx.parsed.x)}` },
          },
        },
        scales: {
          x: {
            ...X_AXIS_DEFAULTS,
            grid: { color: COLORS.gridLine, drawBorder: false },
            ticks: { ...X_AXIS_DEFAULTS.ticks, callback: v => fmtCurrency(v) },
          },
          y: {
            grid:   { display: false },
            ticks:  { color: COLORS.muted, font: { size: 10, family: "Space Grotesk" } },
            border: { color: "transparent" },
          },
        },
      },
    });
  }

  // ═══════════════════════════════════════════════════════════════════════
  // 5. Savings Rate Gauge (semicircle doughnut)
  // ═══════════════════════════════════════════════════════════════════════
  /**
   * @param {string} canvasId
   * @param {number} rate  — 0 to 100
   */
  function savingsGauge(canvasId, rate) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    const clamped = Math.min(100, Math.max(0, rate));
    const color = clamped >= 20 ? COLORS.secondary : clamped >= 10 ? COLORS.warning : COLORS.error;

    return new Chart(canvas.getContext("2d"), {
      type: "doughnut",
      data: {
        datasets: [{
          data:            [clamped, 100 - clamped],
          backgroundColor: [color, "rgba(37,37,48,0.5)"],
          borderWidth:     0,
          circumference:   180,
          rotation:        -90,
        }],
      },
      options: {
        responsive:          true,
        maintainAspectRatio: false,
        cutout:              "75%",
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
        animation:           { duration: 800, easing: "easeOutCubic" },
      },
    });
  }

  // ═══════════════════════════════════════════════════════════════════════
  // 6. Mini Sparkline (small inline line chart, no axes)
  // ═══════════════════════════════════════════════════════════════════════
  /**
   * @param {string} canvasId
   * @param {number[]} data
   * @param {string}  [color]
   */
  function sparkline(canvasId, data, color = COLORS.primary) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    const ctx  = canvas.getContext("2d");
    const grad = makeGradient(ctx, color, 40);

    return new Chart(ctx, {
      type: "line",
      data: {
        labels: data.map((_, i) => i),
        datasets: [{
          data,
          borderColor:     color,
          backgroundColor: grad,
          borderWidth:     1.5,
          fill:            true,
          tension:         0.4,
          pointRadius:     0,
        }],
      },
      options: {
        responsive:          true,
        maintainAspectRatio: false,
        animation:           { duration: 400 },
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
        scales:  {
          x: { display: false },
          y: { display: false },
        },
      },
    });
  }

  // ─── Public API ───────────────────────────────────────────────────────
  return {
    COLORS,
    CATEGORY_COLORS,
    getCatColor,
    fmtCurrency,
    fmtFull,
    destroy,
    spendingLine,
    categoryDonut,
    monthlyBar,
    predictionBar,
    savingsGauge,
    sparkline,
    makeGradient,
  };
})();