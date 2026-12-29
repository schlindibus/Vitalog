// Typen und Aufrufe der Vitalog-API (Skill api). Bei neuen Endpunkten hier ergaenzen.

export type Sport = "swim" | "bike" | "run_road" | "run_trail" | "brick" | "gym" | "other";
export type State = "done" | "partial" | "missed" | "open";

export interface PlannedSession {
  id: number;
  plan_id: number;
  date: string;
  sport: Sport;
  duration_s: number | null;
  distance_m: number | null;
  intensity: string | null;
  focus: string | null;
  notes: string | null;
}

export interface Activity {
  id: number;
  source: string;
  sport: Sport;
  name: string | null;
  start_time: string;
  day: string;
  duration_s: number | null;
  distance_m: number | null;
  elevation_m: number | null;
  avg_hr: number | null;
  max_hr: number | null;
}

export interface SessionStatus {
  planned: PlannedSession;
  activities: Activity[];
  state: State;
  ratio: number | null;
  actual_duration_s: number | null;
  actual_distance_m: number | null;
}

export interface Volume {
  count: number;
  duration_s: number;
  distance_m: number;
}

export interface Trend {
  recent: number | null;
  baseline: number | null;
}

export interface Report {
  week_start: string;
  volume: Partial<Record<Sport, Volume>>;
  volume_last_week: Partial<Record<Sport, Volume>>;
  load: { acute: number; chronic: number; ratio: number | null };
  recovery: Record<"hrv_ms" | "resting_hr" | "sleep_s" | "sleep_score" | "body_battery_max", Trend>;
  plan: {
    sessions: SessionStatus[];
    planned_duration_s: number;
    matched_duration_s: number;
    states: Record<State, number>;
  };
  warnings: string[];
}

export interface Plan {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
  goal: string | null;
}

export interface Meta {
  sports: { id: Sport; label: string }[];
  intensities: string[];
  gym_focus: string[];
}

export interface DailyHealth {
  date: string;
  resting_hr: number | null;
  hrv_ms: number | null;
  sleep_s: number | null;
  sleep_score: number | null;
  body_battery_max: number | null;
  body_battery_min: number | null;
  steps: number | null;
}

export interface NewSession {
  date: string;
  sport: Sport;
  duration_min?: number;
  distance_km?: number;
  intensity?: string;
  focus?: string;
  notes?: string;
}

export class ApiError extends Error {}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError((data as { error?: string }).error ?? `Fehler ${res.status}`);
  return data as T;
}

const qs = (params: Record<string, string | undefined>) => {
  const entries = Object.entries(params).filter((e): e is [string, string] => e[1] !== undefined);
  return entries.length ? `?${new URLSearchParams(entries)}` : "";
};

export const api = {
  meta: () => request<Meta>("GET", "/api/meta"),
  report: (date?: string) => request<Report>("GET", `/api/report${qs({ date })}`),
  plans: () => request<Plan[]>("GET", "/api/plans"),
  createPlan: (plan: { name: string; start_date: string; end_date: string; goal?: string }) =>
    request<{ id: number }>("POST", "/api/plans", plan),
  sessions: (start: string, end: string) => request<PlannedSession[]>("GET", `/api/sessions${qs({ start, end })}`),
  addSession: (planId: number, session: NewSession) =>
    request<{ id: number }>("POST", `/api/plans/${planId}/sessions`, session),
  deleteSession: (id: number) => request<{ ok: boolean }>("DELETE", `/api/sessions/${id}`),
  activities: (start?: string, end?: string) => request<Activity[]>("GET", `/api/activities${qs({ start, end })}`),
  health: (start?: string, end?: string) => request<DailyHealth[]>("GET", `/api/health${qs({ start, end })}`),
};
