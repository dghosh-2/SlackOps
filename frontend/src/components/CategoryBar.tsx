import type { CategoryCount } from "../types";
import { categoryColor } from "./tags";

const ORDER = ["question", "request", "task", "fyi", "noise", "error"];

export function CategoryBar({ data }: { data: CategoryCount[] }) {
  const map = new Map(data.map((d) => [d.category, d.count]));
  const total = data.reduce((acc, d) => acc + d.count, 0);
  const rows = ORDER.filter((c) => map.has(c)).map((c) => ({
    category: c,
    count: map.get(c) ?? 0,
  }));

  if (total === 0) {
    return <Empty />;
  }

  const max = Math.max(...rows.map((r) => r.count), 1);

  return (
    <div className="flex flex-col gap-2.5">
      {rows.map((r) => (
        <div key={r.category} className="flex items-center gap-3">
          <span
            className="mono w-16 shrink-0 text-[11px] uppercase"
            style={{ color: categoryColor(r.category) }}
          >
            {r.category}
          </span>
          <div className="h-3 flex-1 border border-edge bg-panel2">
            <div
              className="h-full"
              style={{
                width: `${(r.count / max) * 100}%`,
                backgroundColor: categoryColor(r.category),
                opacity: 0.85,
              }}
            />
          </div>
          <span className="mono w-8 shrink-0 text-right text-[11px] text-ink">
            {r.count}
          </span>
        </div>
      ))}
    </div>
  );
}

function Empty() {
  return (
    <div className="mono py-6 text-center text-[11px] text-muted">
      no classified messages yet
    </div>
  );
}
