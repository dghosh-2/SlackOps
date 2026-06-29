interface StatTileProps {
  label: string;
  value: string | number;
  unit?: string;
  sub?: string;
  accent?: "default" | "blue" | "cyan" | "good";
}

const ACCENTS: Record<NonNullable<StatTileProps["accent"]>, string> = {
  default: "text-ink",
  blue: "text-accent",
  cyan: "text-accent2",
  good: "text-good",
};

export function StatTile({
  label,
  value,
  unit,
  sub,
  accent = "default",
}: StatTileProps) {
  return (
    <div className="relative z-10 border border-edge bg-panel/80 px-4 py-4 backdrop-blur-sm">
      <div className="absolute left-0 top-0 h-full w-[2px] bg-accent/60" />
      <div className="mono text-[10px] uppercase tracking-tech text-muted">
        {label}
      </div>
      <div className="mt-2 flex items-baseline gap-1.5">
        <span className={`text-3xl font-semibold leading-none ${ACCENTS[accent]}`}>
          {value}
        </span>
        {unit && <span className="mono text-xs text-muted">{unit}</span>}
      </div>
      {sub && <div className="mono mt-2 text-[10px] text-muted">{sub}</div>}
    </div>
  );
}
