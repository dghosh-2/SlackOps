import type { TaskRow } from "../types";
import { priorityColor, timeAgo } from "./tags";

export function TasksTable({ tasks }: { tasks: TaskRow[] }) {
  if (!tasks || tasks.length === 0) {
    return (
      <div className="mono py-10 text-center text-[11px] text-muted">
        no tasks created yet — the agent files these in Notion automatically
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left">
        <thead>
          <tr className="mono text-[10px] uppercase tracking-tech text-muted">
            <th className="border-b border-edge py-2 pr-3 font-normal">Title</th>
            <th className="border-b border-edge px-3 py-2 font-normal">Type</th>
            <th className="border-b border-edge px-3 py-2 font-normal">Priority</th>
            <th className="border-b border-edge px-3 py-2 font-normal">Status</th>
            <th className="border-b border-edge px-3 py-2 font-normal">Created</th>
            <th className="border-b border-edge px-3 py-2 font-normal">Notion</th>
          </tr>
        </thead>
        <tbody>
          {tasks.map((t) => (
            <tr key={t.id} className="align-top text-[12px]">
              <td className="border-b border-edge/60 py-2.5 pr-3 text-ink">
                {t.title}
              </td>
              <td className="mono border-b border-edge/60 px-3 py-2.5 text-[11px] text-muted">
                {t.category}
              </td>
              <td
                className="mono border-b border-edge/60 px-3 py-2.5 text-[11px] uppercase"
                style={{ color: priorityColor(t.priority) }}
              >
                {t.priority}
              </td>
              <td className="border-b border-edge/60 px-3 py-2.5">
                <span className="mono border border-edge px-1.5 py-0.5 text-[10px] uppercase text-ink/80">
                  {t.status}
                </span>
              </td>
              <td className="mono border-b border-edge/60 px-3 py-2.5 text-[11px] text-muted">
                {timeAgo(t.created_at)}
              </td>
              <td className="border-b border-edge/60 px-3 py-2.5">
                {t.notion_url ? (
                  <a
                    href={t.notion_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mono text-[11px] text-accent hover:text-accent2"
                  >
                    open ↗
                  </a>
                ) : (
                  <span className="mono text-[11px] text-muted">—</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
