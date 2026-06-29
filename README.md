# SlackOps Agent — Automated Workflow Assistant

A Slack-integrated **agentic assistant** that triages incoming messages,
retrieves context via **RAG**, drafts replies in real time, and turns action
items into **Notion** tasks — with a live dashboard measuring adoption and time
saved.

Built with **Python · LangGraph · Slack Bolt SDK · FAISS RAG · FastAPI** and a
**React + Vite + Tailwind** dashboard.

---

## What it does

- **Triage** — every message is classified (`question / request / task / fyi /
  noise`) with a priority, so noise is ignored and real work surfaces.
- **Retrieve (RAG)** — relevant runbook/FAQ context is pulled from a local FAISS
  index over your knowledge base.
- **Act (tool-calling)** — the agent can create Notion tasks and register
  follow-ups automatically, no manual handoff.
- **Draft** — a grounded, clearly-labeled *suggested reply* is posted into the
  thread for a human to send.
- **Measure** — usage is logged to SQLite and surfaced on a dark, minimal
  dashboard: messages triaged, drafts generated, tasks created, estimated time
  saved, and percent reduction in manual triage time.

```
Slack ─► Triage ─► RAG Retrieve ─► Tool-calling Act ─► Draft ─► Log ─► Dashboard
                                         │
                                         └─► Notion (tasks / follow-ups)
```

## Architecture

A single Python process runs FastAPI (the metrics API) and, in its lifespan,
the Slack **Socket Mode** connection — so no public URL or ngrok is required.
The agent itself is a **LangGraph** state machine: `triage → retrieve → act →
draft → log`. See [AGENTS.md](AGENTS.md) for the full map and gotchas.

## Quick start

> Prerequisites: **Node 18+** and **Python 3.9+**.

```bash
# 1. Install everything (creates the Python venv + installs both apps)
npm install

# 2. Configure credentials
cp .env.example .env
#    ...then fill in OPENAI_API_KEY, the three SLACK_* tokens, and NOTION_*.

# 3. Build the RAG index from backend/app/knowledge/*.md
npm run ingest

# 4. Run the whole stack (API on :8000, dashboard on :5173)
npm run dev
```

Open the dashboard at **http://localhost:5173**.

> There is intentionally **no mock mode**: the backend validates credentials on
> startup and exits with a clear message if anything required is missing. The
> dashboard still runs and shows an empty state until the bot processes traffic.

## Slack app setup (one time)

1. Create an app at <https://api.slack.com/apps> → "From scratch".
2. **Socket Mode** → enable it; generate an **App-Level Token** with
   `connections:write` → this is `SLACK_APP_TOKEN` (`xapp-…`).
3. **OAuth & Permissions** → Bot Token Scopes: `chat:write`, `channels:history`,
   `app_mentions:read`, `users:read`. Install to workspace → copy the Bot User
   OAuth Token → `SLACK_BOT_TOKEN` (`xoxb-…`).
4. **Event Subscriptions** → subscribe to bot events `message.channels` and
   `app_mention`.
5. **Basic Information** → copy the **Signing Secret** → `SLACK_SIGNING_SECRET`.
6. Invite the bot to a channel: `/invite @YourBot`.

## Notion setup (one time)

1. Create an internal integration at
   <https://www.notion.so/my-integrations> → copy the secret → `NOTION_API_KEY`.
2. Create a database with properties: **Name** (title), **Status** (status or
   select), **Priority** (select), **Source** (text/URL). Copy its ID from the
   URL → `NOTION_TASKS_DATABASE_ID`.
3. Share the database with your integration (`•••` → Connections → add it).

## Scripts

| Command | What it does |
| --- | --- |
| `npm run setup` | Create venv, install backend + frontend deps (also runs on `npm install`). |
| `npm run ingest` | Build the FAISS index from the knowledge base. |
| `npm run dev` | Run the API and the dashboard together. |
| `npm run build` | Production build of the dashboard. |

## Project layout

```
backend/          Python service
  app/
    agent/        LangGraph graph, nodes, tools, prompts
    rag/          FAISS ingest + retriever
    integrations/ Notion wrapper
    slack/        Bolt app + Socket Mode listeners
    db/           SQLAlchemy models, session, repository
    services/     metrics aggregation
    api/          FastAPI routes
    knowledge/    seed runbook/FAQ markdown (RAG source)
frontend/         Vite + React + Tailwind dashboard
```

## License

MIT — for portfolio/demo use.
