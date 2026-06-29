import type { DayPoint } from "../types";

/**
 * Minimal hand-rolled bar chart (no chart dependency, keeps the sharp/technical
 * aesthetic). Bars = messages triaged per day; the faint line = minutes saved.
 */
export function AdoptionChart({ data }: { data: DayPoint[] }) {
  if (!data || data.length === 0) {
    return (
      <div className="mono flex h-44 items-center justify-center text-[11px] text-muted">
        no activity yet — the chart fills in as the bot processes messages
      </div>
    );
  }

  const W = 720;
  const H = 176;
  const pad = { top: 14, right: 8, bottom: 22, left: 8 };
  const innerW = W - pad.left - pad.right;
  const innerH = H - pad.top - pad.bottom;

  const maxCount = Math.max(...data.map((d) => d.count), 1);
  const maxMinutes = Math.max(...data.map((d) => d.minutes_saved), 1);
  const slot = innerW / data.length;
  const barW = Math.min(28, slot * 0.6);

  const linePoints = data
    .map((d, i) => {
      const x = pad.left + slot * i + slot / 2;
      const y = pad.top + innerH - (d.minutes_saved / maxMinutes) * innerH;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className="h-44 w-full"
      preserveAspectRatio="none"
    >
      {[0.25, 0.5, 0.75, 1].map((g) => (
        <line
          key={g}
          x1={pad.left}
          x2={W - pad.right}
          y1={pad.top + innerH - g * innerH}
          y2={pad.top + innerH - g * innerH}
          stroke="#172339"
          strokeWidth={1}
        />
      ))}

      {data.map((d, i) => {
        const x = pad.left + slot * i + (slot - barW) / 2;
        const h = (d.count / maxCount) * innerH;
        const y = pad.top + innerH - h;
        return (
          <g key={d.day}>
            <rect
              x={x}
              y={y}
              width={barW}
              height={Math.max(h, d.count > 0 ? 2 : 0)}
              fill="#2f6bff"
              opacity={0.85}
            >
              <title>{`${d.day}: ${d.count} msgs · ${d.minutes_saved}m saved`}</title>
            </rect>
          </g>
        );
      })}

      <polyline
        points={linePoints}
        fill="none"
        stroke="#43d2ff"
        strokeWidth={1.5}
        opacity={0.9}
      />
      {data.map((d, i) => {
        const x = pad.left + slot * i + slot / 2;
        const y = pad.top + innerH - (d.minutes_saved / maxMinutes) * innerH;
        return <circle key={d.day} cx={x} cy={y} r={2} fill="#43d2ff" />;
      })}
    </svg>
  );
}
