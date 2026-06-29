export interface Totals {
  messages_triaged: number;
  drafts: number;
  tasks: number;
  actionable: number;
  minutes_saved: number;
  hours_saved: number;
  avg_latency_ms: number;
  distinct_users: number;
  distinct_channels: number;
}

export interface CategoryCount {
  category: string;
  count: number;
}

export interface DayPoint {
  day: string;
  count: number;
  minutes_saved: number;
}

export interface Summary {
  totals: Totals;
  triage_reduction_pct: number;
  assumptions: {
    minutes_per_draft: number;
    minutes_per_task: number;
    baseline_triage_minutes: number;
  };
  categories: CategoryCount[];
  timeseries: DayPoint[];
}

export interface EventRow {
  id: number;
  created_at: string | null;
  channel: string;
  user: string | null;
  ts: string | null;
  category: string;
  priority: string;
  needs_action: boolean;
  drafted: boolean;
  task_created: boolean;
  retrieved_count: number;
  latency_ms: number;
  minutes_saved: number;
  summary: string | null;
  error: string | null;
}

export interface TaskRow {
  id: number;
  created_at: string | null;
  title: string;
  category: string;
  priority: string;
  status: string;
  source_channel: string | null;
  source_user: string | null;
  notion_page_id: string | null;
  notion_url: string | null;
}
