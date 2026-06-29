// Shared color mappings for categories and priorities.

export const CATEGORY_COLOR: Record<string, string> = {
  question: "#43d2ff",
  request: "#2f6bff",
  task: "#39d98a",
  fyi: "#647691",
  noise: "#3a4a63",
  error: "#ff5d5d",
};

export const PRIORITY_COLOR: Record<string, string> = {
  high: "#ff5d5d",
  medium: "#ffb454",
  low: "#647691",
};

export function categoryColor(c: string): string {
  return CATEGORY_COLOR[c] ?? "#647691";
}

export function priorityColor(p: string): string {
  return PRIORITY_COLOR[p] ?? "#647691";
}

export function timeAgo(iso: string | null): string {
  if (!iso) return "—";
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return "—";
  const diff = Math.max(0, Date.now() - then);
  const s = Math.floor(diff / 1000);
  if (s < 60) return `${s}s ago`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  const d = Math.floor(h / 24);
  return `${d}d ago`;
}
