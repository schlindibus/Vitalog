// Aktivitaeten der letzten 4 Wochen, nach Tag gruppiert.

import { api, type Activity } from "../api";
import { h } from "../dom";
import { SPORT_ICON, SPORT_LABEL, distance, duration, joinParts, shortDate, weekday } from "../format";

function row(a: Activity) {
  return h("li", { class: "row" },
    h("span", { class: "row-icon", "aria-hidden": "true" }, SPORT_ICON[a.sport]),
    h("div", { class: "row-main" },
      h("p", { class: "row-title" }, a.name || SPORT_LABEL[a.sport]),
      h("p", { class: "row-sub" }, joinParts(
        SPORT_LABEL[a.sport], duration(a.duration_s), distance(a.distance_m),
        a.elevation_m ? `${Math.round(a.elevation_m)} hm` : null,
        a.avg_hr ? `Ø ${Math.round(a.avg_hr)} bpm` : null)),
    ),
    h("span", { class: "source" }, a.source),
  );
}

export async function activitiesView(root: HTMLElement): Promise<void> {
  const items = await api.activities();
  const days = [...new Set(items.map((a) => a.day))];
  root.replaceChildren(h("div", { class: "view" },
    h("header", { class: "view-header" }, h("h1", null, "Aktivitäten")),
    items.length
      ? days.map((d) => h("section", null,
        h("h2", null, `${weekday(d)} ${shortDate(d)}`),
        h("ul", { class: "list" }, items.filter((a) => a.day === d).map(row))))
      : h("p", { class: "empty" }, "Noch keine Aktivitäten. Starte mit: vitalog sync all"),
  ));
}
