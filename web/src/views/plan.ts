// Plan: Einheiten der Woche bearbeiten, neue Einheit oder neuen Plan anlegen.

import { ApiError, api, type Meta, type NewSession, type Plan, type PlannedSession, type Sport } from "../api";
import { h } from "../dom";
import {
  FOCUS_LABEL, INTENSITY_LABEL, SPORT_ICON, SPORT_LABEL,
  addDays, distance, duration, isoDay, joinParts, parseDay, shortDate, today, weekday,
} from "../format";

function mondayOf(day: string): string {
  const d = parseDay(day);
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  return isoDay(d);
}

function field(label: string, control: HTMLElement) {
  return h("label", { class: "field" }, h("span", { class: "field-label" }, label), control);
}

function select(name: string, options: [string, string][], value = "") {
  return h("select", { name },
    options.map(([v, text]) => h("option", { value: v, selected: v === value }, text)));
}

function planForm(onCreated: () => void) {
  const error = h("p", { class: "form-error", "aria-live": "polite" });
  const start = mondayOf(today());
  const form = h("form", { class: "card form" },
    h("h2", null, "Neuer Plan"),
    field("Name", h("input", { name: "name", required: true, placeholder: "z. B. Basis Januar" })),
    h("div", { class: "form-row" },
      field("Start", h("input", { name: "start_date", type: "date", required: true, value: start })),
      field("Ende", h("input", { name: "end_date", type: "date", required: true, value: addDays(start, 27) })),
    ),
    field("Ziel", h("input", { name: "goal", placeholder: "optional" })),
    error,
    h("button", { class: "btn btn-primary", type: "submit" }, "Plan anlegen"),
  );
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    try {
      await api.createPlan({
        name: String(data.get("name")),
        start_date: String(data.get("start_date")),
        end_date: String(data.get("end_date")),
        goal: String(data.get("goal") || "") || undefined,
      });
      onCreated();
    } catch (e) {
      error.textContent = e instanceof ApiError ? e.message : "Speichern fehlgeschlagen";
    }
  });
  return form;
}

function sessionForm(meta: Meta, plans: Plan[], day: string, onSaved: () => void) {
  const error = h("p", { class: "form-error", "aria-live": "polite" });
  const sport = select("sport", meta.sports.map((s) => [s.id, SPORT_LABEL[s.id]]), "run_road");
  const focusField = field("Gym-Fokus", select("focus",
    [["", "–"], ...meta.gym_focus.map((f): [string, string] => [f, FOCUS_LABEL[f] ?? f])]));
  const toggleFocus = () => { focusField.hidden = sport.value !== "gym"; };
  sport.addEventListener("change", toggleFocus);
  toggleFocus();

  const form = h("form", { class: "card form" },
    h("h2", null, "Einheit hinzufügen"),
    plans.length > 1 ? field("Plan", select("plan", plans.map((p) => [String(p.id), p.name]))) : null,
    h("div", { class: "form-row" },
      field("Datum", h("input", { name: "date", type: "date", required: true, value: day })),
      field("Sportart", sport),
    ),
    h("div", { class: "form-row" },
      field("Dauer (min)", h("input", { name: "duration_min", type: "number", min: 1, step: 1, inputmode: "numeric" })),
      field("Distanz (km)", h("input", { name: "distance_km", type: "number", min: 0, step: 0.1, inputmode: "decimal" })),
    ),
    field("Intensität", select("intensity",
      [["", "–"], ...meta.intensities.map((i): [string, string] => [i, INTENSITY_LABEL[i] ?? i])])),
    focusField,
    field("Notiz", h("input", { name: "notes", placeholder: "z. B. 5 × 4 min" })),
    error,
    h("button", { class: "btn btn-primary", type: "submit" }, "Speichern"),
  );
  form.addEventListener("input", () => { error.textContent = ""; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    const num = (key: string) => (data.get(key) ? Number(data.get(key)) : undefined);
    const session: NewSession = {
      date: String(data.get("date")),
      sport: String(data.get("sport")) as Sport,
      duration_min: num("duration_min"),
      distance_km: num("distance_km"),
      intensity: String(data.get("intensity") || "") || undefined,
      focus: sport.value === "gym" ? String(data.get("focus") || "") || undefined : undefined,
      notes: String(data.get("notes") || "") || undefined,
    };
    if (session.duration_min === undefined && session.distance_km === undefined) {
      error.textContent = "Dauer oder Distanz angeben";
      return;
    }
    const planId = Number(data.get("plan") ?? plans.find((p) => p.start_date <= session.date && session.date <= p.end_date)?.id ?? plans[0].id);
    try {
      await api.addSession(planId, session);
      onSaved();
    } catch (e) {
      error.textContent = e instanceof ApiError ? e.message : "Speichern fehlgeschlagen";
    }
  });
  return form;
}

function sessionRow(s: PlannedSession, onDelete: () => void) {
  return h("li", { class: "row" },
    h("span", { class: "row-icon", "aria-hidden": "true" }, SPORT_ICON[s.sport]),
    h("div", { class: "row-main" },
      h("p", { class: "row-title" }, `${weekday(s.date)} ${shortDate(s.date)} · ${SPORT_LABEL[s.sport]}`),
      h("p", { class: "row-sub" }, joinParts(
        duration(s.duration_s), distance(s.distance_m),
        s.intensity && INTENSITY_LABEL[s.intensity], s.focus && FOCUS_LABEL[s.focus], s.notes)),
    ),
    h("button", { class: "icon-btn", "aria-label": `${SPORT_LABEL[s.sport]} am ${shortDate(s.date)} löschen`, onclick: onDelete }, "✕"),
  );
}

export async function planView(root: HTMLElement): Promise<void> {
  const meta = await api.meta();
  let week = mondayOf(today());

  const draw = async () => {
    const [plans, sessions] = await Promise.all([api.plans(), api.sessions(week, addDays(week, 7))]);
    const header = h("header", { class: "view-header" },
      h("button", { class: "icon-btn", "aria-label": "Vorherige Woche", onclick: () => { week = addDays(week, -7); void draw(); } }, "‹"),
      h("h1", null, `Plan ab ${shortDate(week)}`),
      h("button", { class: "icon-btn", "aria-label": "Nächste Woche", onclick: () => { week = addDays(week, 7); void draw(); } }, "›"),
    );
    if (!plans.length) {
      root.replaceChildren(h("div", { class: "view" }, header,
        h("p", { class: "empty" }, "Noch kein Plan. Lege zuerst einen an."), planForm(() => void draw())));
      return;
    }
    const day = week <= today() && today() < addDays(week, 7) ? today() : week;
    root.replaceChildren(h("div", { class: "view" },
      header,
      sessions.length
        ? h("ul", { class: "list" }, sessions.map((s) => sessionRow(s, async () => { await api.deleteSession(s.id); void draw(); })))
        : h("p", { class: "empty" }, "Keine Einheiten in dieser Woche."),
      sessionForm(meta, plans, day, () => void draw()),
      h("details", { class: "card" }, h("summary", null, "Weiteren Plan anlegen"), planForm(() => void draw())),
    ));
  };
  await draw();
}
