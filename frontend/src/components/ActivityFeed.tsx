import type { EventRow } from "../types";
import { categoryColor, priorityColor, timeAgo } from "./tags";

export function ActivityFeed({ events }: { events: EventRow[] }) {
  if (!events || events.length === 0) {
    return (
      <div className="mono py-10 text-center text-[11px] text-muted">
        waiting for Slack messages…
      </div>
    );
  }

  return (
    <div className="flex max-h-[420px] flex-col divide-y divide-edge overflow-y-auto">
      {events.map((e) => (
        <div key={e.id} className="flex items-start gap-3 py-2.5">
          <span
            className="mt-1 h-2 w-2 shrink-0"
            style={{ backgroundColor: categoryColor(e.category) }}
          />
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <span
                className="mono text-[11px] uppercase"
                style={{ color: categoryColor(e.category) }}
              >
                {e.category}
              </span>
              <span
                className="mono text-[10px] uppercase"
                style={{ color: priorityColor(e.priority) }}
              >
                {e.priority}
              </span>
              <span className="mono truncate text-[10px] text-muted">
                #{e.channel}
              </span>
            </div>
            {e.summary && (
              <div className="mt-0.5 truncate text-[12px] text-ink/90">
                {e.summary}
              </div>
            )}
            <div className="mono mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[10px] text-muted">
              <span>{timeAgo(e.created_at)}</span>
              <span>{e.latency_ms}ms</span>
              {e.retrieved_count > 0 && <span>rag×{e.retrieved_count}</span>}
              {e.drafted && <span className="text-accent2">drafted</span>}
              {e.task_created && <span className="text-good">task</span>}
              {e.error && <span className="text-bad">error</span>}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
