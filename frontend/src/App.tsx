import { api } from "./api";
import { AdoptionChart } from "./components/AdoptionChart";
import { ActivityFeed } from "./components/ActivityFeed";
import { CategoryBar } from "./components/CategoryBar";
import { Panel } from "./components/Panel";
import { StatTile } from "./components/StatTile";
import { TasksTable } from "./components/TasksTable";
import { usePoll } from "./hooks/usePoll";

export default function App() {
  const summary = usePoll(() => api.summary(), 5000);
  const events = usePoll(() => api.recentEvents(25), 4000);
  const tasks = usePoll(() => api.tasks(), 8000);

  const online = !summary.error && !summary.loading;
  const t = summary.data?.totals;
  const reduction = summary.data?.triage_reduction_pct ?? 0;

  return (
    <div className="relative z-10 mx-auto max-w-[1180px] px-5 py-7">
      <Header online={online} error={summary.error} />

      <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5">
        <StatTile
          label="Messages Triaged"
          value={t?.messages_triaged ?? 0}
          accent="blue"
          sub={`${t?.distinct_users ?? 0} users · ${t?.distinct_channels ?? 0} channels`}
        />
        <StatTile label="Drafts Generated" value={t?.drafts ?? 0} accent="cyan" />
        <StatTile label="Tasks Created" value={t?.tasks ?? 0} accent="good" />
        <StatTile
          label="Time Saved"
          value={t?.hours_saved ?? 0}
          unit="hrs"
          sub={`${t?.minutes_saved ?? 0} min total`}
        />
        <StatTile
          label="Triage Reduction"
          value={`${reduction}`}
          unit="%"
          accent="good"
          sub="vs. manual baseline"
        />
      </div>

      <div className="mt-3 grid grid-cols-1 gap-3 lg:grid-cols-3">
        <Panel
          title="Adoption — messages & time saved (14d)"
          className="lg:col-span-2"
          right={
            <span className="mono text-[10px] text-muted">
              avg {t?.avg_latency_ms ?? 0}ms / msg
            </span>
          }
        >
          <AdoptionChart data={summary.data?.timeseries ?? []} />
        </Panel>

        <Panel title="Triage breakdown">
          <CategoryBar data={summary.data?.categories ?? []} />
        </Panel>
      </div>

      <div className="mt-3 grid grid-cols-1 gap-3 lg:grid-cols-2">
        <Panel
          title="Live activity"
          right={<LiveDot active={online} />}
        >
          <ActivityFeed events={events.data?.events ?? []} />
        </Panel>

        <Panel title="Tasks & follow-ups">
          <TasksTable tasks={tasks.data?.tasks ?? []} />
        </Panel>
      </div>

      <Footer
        assumptions={summary.data?.assumptions}
      />
    </div>
  );
}

function Header({ online, error }: { online: boolean; error: string | null }) {
  return (
    <header className="flex flex-col gap-3 border-b border-edge pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <div className="mono text-[11px] uppercase tracking-tech text-accent">
          // automated workflow assistant
        </div>
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-ink">
          SlackOps<span className="text-accent"> Agent</span>
        </h1>
      </div>
      <div className="flex items-center gap-2">
        <span
          className={`h-2 w-2 ${online ? "bg-good" : "bg-bad"}`}
          style={{ boxShadow: online ? "0 0 8px #39d98a" : "0 0 8px #ff5d5d" }}
        />
        <span className="mono text-[11px] uppercase tracking-tech text-muted">
          {online ? "api connected" : error ? "api unreachable" : "connecting…"}
        </span>
      </div>
    </header>
  );
}

function LiveDot({ active }: { active: boolean }) {
  return (
    <span className="mono flex items-center gap-1.5 text-[10px] uppercase text-muted">
      <span
        className={`h-1.5 w-1.5 ${active ? "bg-accent2" : "bg-muted"}`}
      />
      live
    </span>
  );
}

function Footer({
  assumptions,
}: {
  assumptions?: {
    minutes_per_draft: number;
    minutes_per_task: number;
    baseline_triage_minutes: number;
  };
}) {
  return (
    <footer className="mono mt-6 border-t border-edge pt-4 text-[10px] leading-relaxed text-muted">
      {assumptions ? (
        <>
          time-saved model: {assumptions.minutes_per_draft}m / draft ·{" "}
          {assumptions.minutes_per_task}m / task · baseline{" "}
          {assumptions.baseline_triage_minutes}m / message — tune in .env
        </>
      ) : (
        <>SlackOps Agent — Slack Bolt · LangGraph · FAISS RAG · Notion</>
      )}
    </footer>
  );
}
