import type { EventRow, Summary, TaskRow } from "./types";

async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(path, { headers: { Accept: "application/json" } });
  if (!res.ok) {
    throw new Error(`${res.status} ${res.statusText}`);
  }
  return (await res.json()) as T;
}

export const api = {
  summary: () => getJSON<Summary>("/api/metrics/summary"),
  recentEvents: (limit = 25) =>
    getJSON<{ events: EventRow[] }>(`/api/events/recent?limit=${limit}`),
  tasks: (status?: string) =>
    getJSON<{ tasks: TaskRow[] }>(
      `/api/tasks${status ? `?status=${encodeURIComponent(status)}` : ""}`
    ),
};
