// Startseite: Wochenstreifen, Kennzahlen, Hinweise, Einheiten (Varianten A + B).

import { api, type Report, type SessionStatus, type State } from "../api";
import { h } from "../dom";
import {
  FOCUS_LABEL, INTENSITY_LABEL, SPORT_ICON, SPORT_LABEL, STATE_LABEL,
  addDays, distance, duration, joinParts, shortDate, today, weekday,
} from "../format";

const STATE_ORDER: State[] = ["missed", "partial", "open", "done"];

function dayState(sessions: SessionStatus[]): State | "rest" {
  if (!sessions.length) return "rest";
  return STATE_ORDER.find((s) => sessions.some((x) => x.state === s)) ?? "done";
}

function metric(label: string, value: string, hint?: string) {
  return h("div", { class: "metric" },
    h("p", { class: "metric-label" }, label),
    h("p", { class: "metric-value" }, value || "–"),
    hint ? h("p", { class: "metric-hint" }, hint) : null,
  );
}

function sessionRow(s: SessionStatus) {
  const p = s.planned;
  const detail = joinParts(
    duration(p.duration_s) || distance(p.distance_m),
    p.intensity && INTENSITY_LABEL[p.intensity],
    p.focus && FOCUS_LABEL[p.focus],
  );
  const actual = s.activities.length
    ? joinParts(`Ist ${duration(s.actual_duration_s) || distance(s.actual_distance_m)}`,
      s.ratio !== null && `${Math.round(s.ratio * 100)} %`)
    : null;
  return h("li", { class: "row" },
    h("span", { class: "row-icon", "aria-hidden": "true" }, SPORT_ICON[p.sport]),
    h("div", { class: "row-main" },
      h("p", { class: "row-title" }, `${weekday(p.date)} · ${SPORT_LABEL[p.sport]}`),
      h("p", { class: "row-sub" }, joinParts(detail, p.notes)),
      actual ? h("p", { class: "row-sub" }, actual) : null,
    ),
    h("span", { class: `pill pill-${s.state}` }, STATE_LABEL[s.state]),
  );
}

function render(report: Report, selected: string | null, onSelect: (day: string | null) => void, onWeek: (delta: number) => void) {
  const start = report.week_start;
  const days = Array.from({ length: 7 }, (_, i) => addDays(start, i));
  const byDay = new Map(days.map((d) => [d, report.plan.sessions.filter((s) => s.planned.date === d)]));
  const now = today();

  const strip = h("div", { class: "strip", role: "group", "aria-label": "Tage der Woche" },
    days.map((d) => {
      const state = dayState(byDay.get(d) ?? []);
      return h("button", {
        class: `strip-day${d === now ? " is-today" : ""}${d === selected ? " is-selected" : ""}`,
        "aria-pressed": d === selected ? "true" : "false",
        "aria-label": `${weekday(d)} ${shortDate(d)}: ${state === "rest" ? "frei" : STATE_LABEL[state]}`,
        onclick: () => onSelect(d === selected ? null : d),
      },
        h("span", { class: "strip-label" }, weekday(d)),
        h("span", { class: `strip-bar bar-${state}` }),
      );
    }),
  );

  const p = report.plan;
  const share = p.planned_duration_s ? Math.round((p.matched_duration_s / p.planned_duration_s) * 100) : null;
  const rec = report.recovery;

  const metrics = h("div", { class: "metrics" },
    metric("Plan erfüllt", share === null ? "" : `${share} %`,
      p.planned_duration_s ? `${duration(p.matched_duration_s) || "0 min"} von ${duration(p.planned_duration_s)}` : "kein Plan"),
    metric("Belastung", report.load.ratio === null ? "" : report.load.ratio.toFixed(2), "7 Tage zu 28 Tagen"),
    metric("HRV", rec.hrv_ms.recent === null ? "" : `${Math.round(rec.hrv_ms.recent)} ms`,
      rec.hrv_ms.baseline === null ? undefined : `Basis ${Math.round(rec.hrv_ms.baseline)} ms`),
    metric("Schlaf", rec.sleep_s.recent === null ? "" : `${(rec.sleep_s.recent / 3600).toFixed(1)} h`,
      rec.resting_hr.recent === null ? undefined : `Ruhepuls ${Math.round(rec.resting_hr.recent)}`),
  );

  const warnings = report.warnings.length
    ? h("ul", { class: "warnings", "aria-label": "Hinweise" },
      report.warnings.map((w) => h("li", { class: "warning" }, w)))
    : null;

  const shown = selected ? byDay.get(selected) ?? [] : p.sessions;
  const list = shown.length
    ? h("ul", { class: "list" }, shown.map(sessionRow))
    : h("p", { class: "empty" }, selected ? "Keine Einheit geplant." : "Für diese Woche ist nichts geplant.");

  const volume = Object.entries(report.volume);
  const volumeBlock = volume.length
    ? h("section", null,
      h("h2", null, "Umfang"),
      h("ul", { class: "list" }, volume.map(([sport, v]) =>
        h("li", { class: "row" },
          h("span", { class: "row-icon", "aria-hidden": "true" }, SPORT_ICON[sport as keyof typeof SPORT_ICON]),
          h("div", { class: "row-main" },
            h("p", { class: "row-title" }, SPORT_LABEL[sport as keyof typeof SPORT_LABEL]),
            h("p", { class: "row-sub" }, joinParts(`${v!.count}×`, duration(v!.duration_s), distance(v!.distance_m))),
          ),
        ))))
    : null;

  return h("div", { class: "view" },
    h("header", { class: "view-header" },
      h("button", { class: "icon-btn", "aria-label": "Vorherige Woche", onclick: () => onWeek(-7) }, "‹"),
      h("h1", null, `Woche ab ${shortDate(start)}`),
      h("button", { class: "icon-btn", "aria-label": "Nächste Woche", onclick: () => onWeek(7) }, "›"),
    ),
    strip,
    metrics,
    warnings,
    h("section", null,
      h("h2", null, selected ? `${weekday(selected)} ${shortDate(selected)}` : "Einheiten"),
      list,
    ),
    volumeBlock,
  );
}

export async function weekView(root: HTMLElement): Promise<void> {
  let day = today();
  let selected: string | null = null;
  let report: Report;

  const draw = () => root.replaceChildren(render(report, selected, (d) => { selected = d; draw(); }, async (delta) => {
    day = addDays(day, delta);
    selected = null;
    await load();
  }));

  const load = async () => {
    report = await api.report(day);
    draw();
  };
  await load();
}
