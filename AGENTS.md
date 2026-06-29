# AGENTS.md - context transfer for SlackOps Agent

This document is written for the next engineer (human or AI) who picks up this
project. It captures the architecture, how to run it, and the non-obvious
gotchas/mistakes that are easy to hit. Read it before making changes.

## What this is

SlackOps Agent is a Slack-integrated agentic assistant. When a message lands in
a channel the bot is in, a LangGraph workflow:

1. **triage** - classifies the message (`question | request | task | fyi | noise`)
   with a priority and an `needs_action` flag.
2. **retrieve** - pulls relevant context from a local FAISS knowledge base (RAG).
3. **act** - a tool-calling step that may create a Notion task or register a
   follow-up via internal integrations.
4. **draft** - composes a grounded, clearly-labeled *suggested* reply and posts
   it back to the Slack thread.
5. **log** - records an event (category, latency, minutes saved) to SQLite.

A FastAPI service exposes usage metrics; a Vite/React dashboard visualizes
adoption and estimated time saved.

## Architecture map

```
Slack workspace ──(Socket Mode)──► Bolt AsyncApp (app/slack/listeners.py)
                                          │
                                          ▼
                          LangGraph StateGraph (app/agent/graph.py)
                triage ─► retrieve ─► act ─► draft ─► log
                   │         │         │       │       │
                   │         ▼         ▼       ▼       ▼
                   │      FAISS     Notion   Slack   SQLite
                   └─(noise)──────────────────────────┘ (skip to log)

FastAPI (app/main.py) ── /api/* ──► React dashboard (frontend/)
```

- Single Python process: `uvicorn` runs FastAPI, and FastAPI's lifespan starts
  the Slack `AsyncSocketModeHandler` as a background task. One process, one loop.
- `npm run dev` runs that process plus the Vite dev server via `concurrently`.

## Run it

```bash
npm install              # bootstraps venv + installs backend & frontend deps
cp .env.example .env      # then fill in credentials
npm run ingest            # build the FAISS index from backend/app/knowledge/*.md
npm run dev               # API on :8000, dashboard on :5173
```

## Key files

| Path | Responsibility |
| --- | --- |
| `backend/app/config.py` | All env config + strict validation (fail fast). |
| `backend/app/main.py` | FastAPI app, lifespan starts Slack Socket Mode. |
| `backend/app/slack/app.py` | Builds the Bolt `AsyncApp`. |
| `backend/app/slack/listeners.py` | Slack event handlers -> agent -> reply. |
| `backend/app/agent/graph.py` | LangGraph wiring. |
| `backend/app/agent/nodes.py` | triage/retrieve/act/draft/log node logic. |
| `backend/app/agent/tools.py` | Tools (KB search, Notion task, follow-up). |
| `backend/app/rag/ingest.py` | Builds the FAISS index. |
| `backend/app/rag/retriever.py` | Loads index + similarity search. |
| `backend/app/integrations/notion.py` | Notion REST wrapper. |
| `backend/app/db/` | SQLAlchemy models, session, repository. |
| `backend/app/services/metrics.py` | Aggregations + time-saved math. |
| `backend/app/api/routes.py` | `/api/health`, metrics, events, tasks. |
| `frontend/src/` | Dashboard. |

## Gotchas / mistakes to avoid (learned the hard way)

- **Socket Mode requires an app-level token.** You need `SLACK_APP_TOKEN`
  (`xapp-...`) with the `connections:write` scope AND "Socket Mode" toggled ON in
  the Slack app config. The bot token (`xoxb-...`) alone is not enough.
- **Invite the bot to the channel.** It only receives `message.channels` events
  for channels it is a member of. `/invite @YourBot`.
- **Subscribe to events + scopes.** In the Slack app: Event Subscriptions ->
  bot events `message.channels` and `app_mention`; OAuth scopes
  `chat:write`, `channels:history`, `app_mentions:read`, `users:read`.
- **Don't reply to yourself / bots.** Listeners must ignore messages where
  `bot_id` is set or `subtype` is e.g. `bot_message`/`message_changed`, otherwise
  the bot loops forever responding to its own drafts.
- **OpenAI key is needed for BOTH chat and embeddings.** `npm run ingest` will
  fail without `OPENAI_API_KEY` because it embeds documents.
- **Build the FAISS index before running.** The agent loads the index lazily; if
  `backend/data/faiss/` is missing it logs a warning and runs with empty context.
  Always run `npm run ingest` after editing `knowledge/`.
- **Never block the event loop.** Slack Bolt async handlers run on the asyncio
  loop. FAISS load and OpenAI sync calls must use async clients or
  `asyncio.to_thread`. We use async LangChain (`ainvoke`) throughout.
- **Notion database must be shared with the integration**, and its property names
  must match what `integrations/notion.py` writes (Title `Name`, plus
  `Status`, `Priority`, `Source`). If you renamed columns, update the wrapper.
- **Python 3.9 compatibility.** macOS system Python is 3.9. Every module begins
  with `from __future__ import annotations`; don't use `match` statements.
- **.env lives at the repo root**, not in `backend/`. `config.py` resolves it via
  `Path(__file__).resolve().parents[2] / ".env"`. If you move files, fix that.
- **Frontend proxy.** Vite proxies `/api` to `http://localhost:8000` (see
  `frontend/vite.config.ts`). If you change `API_PORT`, update the proxy.
- **No rounded corners.** Tailwind `borderRadius` is globally `0`. Reviewers will
  reject `rounded-*`.

## Time-saved metric (so the numbers are defensible)

`minutes_saved` per event = `TIME_SAVED_MINUTES_PER_DRAFT` (if a draft was posted)
plus `TIME_SAVED_MINUTES_PER_TASK` (if a task/follow-up was created). The
dashboard's "% triage reduction" = `total_minutes_saved / (events * BASELINE_TRIAGE_MINUTES)`.
These knobs live in `.env`; tune them to your team and cite the assumption.
