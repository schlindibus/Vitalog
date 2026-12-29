// Erholung: Verlauf von HRV, Ruhepuls, Schlaf und Body Battery (6 Wochen).

import { api, type DailyHealth } from "../api";
import { h, svg } from "../dom";
import { shortDate } from "../format";

interface Series {
  key: keyof DailyHealth;
  label: string;
  unit: string;
  scale?: number;
  digits?: number;
  higherIsBetter: boolean;
}

const SERIES: Series[] = [
  { key: "hrv_ms", label: "HRV", unit: "ms", higherIsBetter: true },
  { key: "resting_hr", label: "Ruhepuls", unit: "bpm", higherIsBetter: false },
  { key: "sleep_s", label: "Schlaf", unit: "h", scale: 3600, digits: 1, higherIsBetter: true },
  { key: "body_battery_max", label: "Body Battery", unit: "", higherIsBetter: true },
];

const W = 320;
const H = 72;

function chart(points: { date: string; value: number }[], label: string) {
  const values = points.map((p) => p.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const x = (i: number) => (points.length === 1 ? W / 2 : (i / (points.length - 1)) * W);
  const y = (v: number) => H - 6 - ((v - min) / span) * (H - 12);
  const d = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
  const last = points[points.length - 1];
  return svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "spark", role: "img",
    "aria-label": `${label}: ${points.length} Tage, zuletzt ${last.value} am ${shortDate(last.date)}` },
    svg("path", { d, fill: "none", class: "spark-line" }),
    svg("circle", { cx: x(points.length - 1), cy: y(last.value), r: 3, class: "spark-dot" }),
  );
}

function avg(values: number[]): number | null {
  return values.length ? values.reduce((a, b) => a + b, 0) / values.length : null;
}

function card(series: Series, days: DailyHealth[]) {
  const points = days
    .filter((d) => typeof d[series.key] === "number")
    .map((d) => ({ date: d.date, value: (d[series.key] as number) / (series.scale ?? 1) }));
  const fmt = (v: number | null) => (v === null ? "–" : `${v.toFixed(series.digits ?? 0)} ${series.unit}`.trim());
  if (!points.length) {
    return h("section", { class: "card" }, h("h2", null, series.label), h("p", { class: "empty" }, "Keine Daten"));
  }
  const recent = avg(points.slice(-7).map((p) => p.value));
  const base = points.length > 14 ? avg(points.slice(0, -7).map((p) => p.value)) : null;
  let trendClass = "";
  if (recent !== null && base !== null) {
    const better = series.higherIsBetter ? recent >= base : recent <= base;
    trendClass = better ? "trend-good" : "trend-bad";
  }
  return h("section", { class: "card" },
    h("div", { class: "card-head" },
      h("h2", null, series.label),
      h("p", { class: `trend ${trendClass}` }, `7 Tage ${fmt(recent)}`),
    ),
    chart(points, series.label),
    base !== null ? h("p", { class: "metric-hint" }, `Basis ${fmt(base)}`) : null,
  );
}

export async function recoveryView(root: HTMLElement): Promise<void> {
  const days = await api.health();
  root.replaceChildren(h("div", { class: "view" },
    h("header", { class: "view-header" }, h("h1", null, "Erholung")),
    days.length ? SERIES.map((s) => card(s, days)) : h("p", { class: "empty" }, "Noch keine Gesundheitsdaten. Starte mit: vitalog sync garmin"),
  ));
}
