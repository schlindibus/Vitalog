import type { Sport, State } from "./api";

export const SPORT_LABEL: Record<Sport, string> = {
  swim: "Schwimmen",
  bike: "Rad",
  run_road: "Lauf",
  run_trail: "Trail",
  brick: "Koppel",
  gym: "Gym",
  other: "Andere",
};

export const SPORT_ICON: Record<Sport, string> = {
  swim: "🏊",
  bike: "🚴",
  run_road: "🏃",
  run_trail: "⛰️",
  brick: "🔁",
  gym: "🏋️",
  other: "•",
};

export const STATE_LABEL: Record<State, string> = {
  done: "erledigt",
  partial: "teilweise",
  missed: "verpasst",
  open: "offen",
};

export const INTENSITY_LABEL: Record<string, string> = {
  recovery: "Erholung",
  easy: "locker",
  moderate: "moderat",
  threshold: "Schwelle",
  interval: "Intervalle",
  race: "Wettkampf",
};

export const FOCUS_LABEL: Record<string, string> = {
  mobility: "Mobilität",
  strength: "Kraft",
  prevention: "Prävention",
  core: "Rumpf",
};

const WEEKDAYS = ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"];

export function parseDay(day: string): Date {
  const [y, m, d] = day.split("-").map(Number);
  return new Date(y, m - 1, d);
}

export function isoDay(date: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${p(date.getMonth() + 1)}-${p(date.getDate())}`;
}

export function addDays(day: string, days: number): string {
  const d = parseDay(day);
  d.setDate(d.getDate() + days);
  return isoDay(d);
}

export const today = (): string => isoDay(new Date());

export function weekday(day: string): string {
  return WEEKDAYS[parseDay(day).getDay()];
}

export function shortDate(day: string): string {
  const d = parseDay(day);
  return `${d.getDate()}.${d.getMonth() + 1}.`;
}

export function duration(seconds: number | null | undefined): string {
  if (!seconds) return "";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min`;
  return `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, "0")} h`;
}

export function distance(meters: number | null | undefined): string {
  if (!meters) return "";
  return meters < 1000 ? `${Math.round(meters)} m` : `${(meters / 1000).toFixed(1)} km`;
}

export function joinParts(...parts: (string | null | undefined | false)[]): string {
  return parts.filter(Boolean).join(" · ");
}
