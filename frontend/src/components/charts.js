/** Gráficos sincronizados de energía y condiciones eléctricas. */
import Chart from "chart.js/auto";

const instances = new Map();

export function drawSeries(canvas, rows, title, fields, options = {}) {
  if (!canvas) return;
  const {
    labelKey = "step",
    xTitle = "Paso",
    yTitle = "Valor",
    timeOffsetMinutes = null,
    rightAxisTitle = null,
    ...chartOptions
  } = options;
  const temporal = labelKey === "timestamp";
  const clock = (value, full = false) =>
    new Intl.DateTimeFormat("es-CO", {
      timeZone: "UTC",
      day: "2-digit",
      month: "short",
      ...(full ? { year: "numeric" } : {}),
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    }).format(new Date(Number(value) + (timeOffsetMinutes ?? 0) * 60000));
  const times = temporal ? rows.map((r) => Date.parse(r[labelKey])).filter(Number.isFinite) : [];
  const span = times.length ? Math.max(...times) - Math.min(...times) : 0;
  const tickStep =
    span <= 2 * 3600000
      ? 1800000
      : span <= 6 * 3600000
        ? 3600000
        : span <= 24 * 3600000
          ? 6 * 3600000
          : span <= 72 * 3600000
            ? 12 * 3600000
            : 24 * 3600000;
  const old = instances.get(canvas.id);
  if (old) old.destroy();
  const colors = ["#3cb5e6", "#4bd49d", "#edb65d", "#c89ff6", "#ef7d78"];
  const datasets = fields.map((field, i) => ({
    label: field.label,
    yAxisID: field.yAxisID ?? "y",
    unit: field.unit ?? yTitle.match(/\(([^)]+)\)/)?.[1] ?? "",
    data: rows.map((r) =>
      temporal ? { x: Date.parse(r[labelKey]), y: r[field.key] ?? null } : (r[field.key] ?? null),
    ),
    borderColor: field.color ?? colors[i % colors.length],
    borderDash: field.dashed ? [6, 4] : [],
    hideLegend: field.hideLegend ?? false,
    legendGroup: field.color ?? i,
    pointRadius: 0,
    stepped: field.stepped ?? false,
    tension: field.stepped ? 0 : 0.17,
    borderWidth: 2,
    spanGaps: false,
  }));
  const chart = new Chart(canvas, {
    type: "line",
    data: { labels: rows.map((r) => r[labelKey]), datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: {
        legend: {
          labels: {
            color: "#cbd7e4",
            filter: (item, data) => !data.datasets[item.datasetIndex].hideLegend,
          },
          onClick: (_event, item, legend) => {
            const chart = legend.chart;
            const group = chart.data.datasets[item.datasetIndex].legendGroup;
            const visible = chart.isDatasetVisible(item.datasetIndex);
            chart.data.datasets.forEach((d, i) => {
              if (d.legendGroup === group) chart.setDatasetVisibility(i, !visible);
            });
            chart.update();
          },
        },
        title: { display: true, text: title, color: "#e8f0fb", font: { size: 15 } },
        tooltip: {
          callbacks: {
            title: (items) =>
              temporal && items.length ? clock(items[0].parsed.x, true) : items[0]?.label,
            label: (item) =>
              `${item.dataset.label}: ${item.parsed.y === null ? "Sin dato" : new Intl.NumberFormat("es-CO", { maximumFractionDigits: 4 }).format(item.parsed.y)} ${item.dataset.unit}`,
          },
        },
      },
      interaction: { mode: "index", intersect: false },
      scales: {
        ...(rightAxisTitle ? { price: {
          type: "linear", position: "right", min: 0,
          title: { display: true, text: rightAxisTitle, color: "#c89ff6" },
          ticks: { color: "#c89ff6" }, grid: { drawOnChartArea: false },
        } } : {}),
        x: {
          type: temporal ? "linear" : "category",
          ...(temporal && times.length ? { min: Math.min(...times), max: Math.max(...times) } : {}),
          title: { display: true, text: xTitle, color: "#cbd7e4" },
          ticks: {
            color: "#8997ae",
            maxTicksLimit: 6,
            maxRotation: 0,
            ...(temporal ? { callback: (v) => clock(v), stepSize: tickStep } : {}),
          },
          grid: { color: "#213247" },
        },
        y: {
          title: { display: true, text: yTitle, color: "#cbd7e4" },
          ticks: { color: "#8997ae" },
          grid: { color: "#213247" },
        },
      },
      ...chartOptions,
    },
  });
  instances.set(canvas.id, chart);
}

export function clearSeries(canvas) {
  if (!canvas) return;
  const old = instances.get(canvas.id);
  if (old) old.destroy();
  instances.delete(canvas.id);
}
