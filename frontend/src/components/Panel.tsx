import type { ReactNode } from "react";

interface PanelProps {
  title?: string;
  right?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Panel({ title, right, children, className = "" }: PanelProps) {
  return (
    <section
      className={`relative z-10 border border-edge bg-panel/80 backdrop-blur-sm ${className}`}
    >
      {title && (
        <header className="flex items-center justify-between border-b border-edge px-4 py-2.5">
          <h2 className="mono text-[11px] uppercase tracking-tech text-muted">
            {title}
          </h2>
          {right}
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}
