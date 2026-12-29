// Einstieg: Hash-Router (#woche, #plan, ...) mit Navigation unten. Neue Ansicht in VIEWS eintragen (Skill frontend).

import { ApiError } from "./api";
import { h } from "./dom";
import { activitiesView } from "./views/activities";
import { planView } from "./views/plan";
import { recoveryView } from "./views/recovery";
import { weekView } from "./views/week";

interface View {
  path: string;
  label: string;
  icon: string;
  render: (root: HTMLElement) => Promise<void>;
}

const VIEWS: View[] = [
  { path: "woche", label: "Woche", icon: "📅", render: weekView },
  { path: "plan", label: "Plan", icon: "📝", render: planView },
  { path: "aktivitaeten", label: "Aktivitäten", icon: "🏃", render: activitiesView },
  { path: "erholung", label: "Erholung", icon: "💤", render: recoveryView },
];

const app = document.getElementById("app")!;
const main = h("main", { id: "content" });
const nav = h("nav", { class: "tabbar", "aria-label": "Bereiche" });
app.append(main, nav);

function current(): View {
  const path = location.hash.replace(/^#\/?/, "");
  return VIEWS.find((v) => v.path === path) ?? VIEWS[0];
}

async function route(): Promise<void> {
  const view = current();
  nav.replaceChildren(...VIEWS.map((v) =>
    h("a", { href: `#${v.path}`, class: "tab", "aria-current": v === view ? "page" : undefined },
      h("span", { class: "tab-icon", "aria-hidden": "true" }, v.icon),
      h("span", null, v.label))));
  main.replaceChildren(h("p", { class: "empty" }, "Lädt …"));
  try {
    await view.render(main);
  } catch (e) {
    const message = e instanceof ApiError ? e.message : "Die API ist nicht erreichbar. Läuft `vitalog serve`?";
    main.replaceChildren(h("div", { class: "view" }, h("p", { class: "error-box" }, message)));
  }
  document.title = `${view.label} · Vitalog`;
}

window.addEventListener("hashchange", () => void route());
void route();
