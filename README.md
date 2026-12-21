# Lore-IT

[![CI](https://github.com/Pinkish-Warrior/lore-it/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Pinkish-Warrior/lore-it/actions/workflows/ci.yml)

A RAG-powered IT support companion for early-career engineers. It helps a 1st-line engineer handle a Windows / Microsoft 365 ticket while they're working it, and understand what they did afterwards.

> A cache empties. Lore accumulates.

- **Live app:** https://lore-it.netlify.app
- **Live API:** https://lore-it-production.up.railway.app (`/health`)

**Who it's for:** brand-new 1st-line support engineers (0–6 months in role) and bootcamp students or career switchers learning the most common real scenarios. It isn't aimed at 2nd/3rd-line engineers or enterprise IT teams.

---

## Features (Phase 1)

Phase 1 is Windows + M365 only, with no login.

| Page | What it does | API |
|---|---|---|
| **Troubleshoot** | Describe the problem in plain English. Lore searches the knowledge base and returns a summary, specific steps, escalation triggers and the source articles. | `POST /api/query` |
| **Escalate** | Describe a ticket and what you've tried. Lore returns a complexity score, a resolve/escalate recommendation, a copy-paste escalation note and what to capture first. The ticket text carries over from Troubleshoot. | `POST /api/escalate` |
| **Translate** | Paste a technical explanation. Lore rewrites it for the end user in a `patient`, `firm` or `brief` tone. | `POST /api/translate` |
| **Scenarios** | 25 structured Windows/M365 walkthroughs with triage steps and escalation triggers. Served straight from the knowledge base with no LLM call. | `GET /api/scenarios`, `GET /api/scenarios/{id}` |

**Knowledge base caveat:** all 25 articles are currently `unverified`, meaning they haven't been tested on a real Windows device yet. Answers built from them carry a caution note until an article is marked `verified`.

---

## How it works

```
Next.js frontend ──► FastAPI backend ──► ChromaDB (lore-kb-windows)
                                    └──► Anthropic Claude API
backend/kb/articles/*.json ──(kb/seed.py)──► ChromaDB
```

1. The query is embedded with `all-MiniLM-L6-v2` (sentence-transformers, 384 dimensions, runs locally without a GPU).
2. ChromaDB returns up to 4 articles, filtered to `platform=windows`. Each must score at least 0.35 and be within 0.15 of the top hit.
3. The retrieved articles are passed to Claude with the prompts in `backend/rag/prompts.py`. Troubleshoot and Translate use `claude-haiku-4-5-20251001`. Escalate uses `claude-sonnet-5`.
4. The structured JSON response is rendered in the UI.

Low-confidence queries and queries with no match are logged as `kb_gap` lines. Filter Railway logs on `kb_gap` to see which articles to write next.

| Layer | Stack |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, Uvicorn |
| RAG | ChromaDB 0.5, LangChain, sentence-transformers |
| LLM | Anthropic Claude API |
| Frontend | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS |
| Hosting | Railway (backend, Nixpacks), Netlify (frontend) |

---

## Setup (local)

**Prerequisites:** Python 3.12, Node 18+, and an Anthropic API key.

### 1. Backend

```bash
cd backend
python3.12 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then set ANTHROPIC_API_KEY
python kb/seed.py                 # embed the 25 articles into ChromaDB
uvicorn main:app --reload --port 8000
```

Check it's running: `curl http://localhost:8000/health` should return `{"status":"ok"}`.

Run every backend command from inside `backend/`. `CHROMA_PATH=./chroma_data` is a relative path, so running from elsewhere creates or reads the wrong database.

The first seed downloads the embedding model from Hugging Face, which takes about a minute.

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env.local        # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                       # http://localhost:3000
```

### Environment variables

**`backend/.env`**

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | (required) | Claude API key |
| `CHROMA_PATH` | `./chroma_data` | Where ChromaDB stores its data (gitignored) |
| `CHROMA_COLLECTION` | `lore-kb-windows` | Collection name |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | Comma-separated CORS origins |
| `PORT` | `8000` | Port the backend listens on |
| `RATE_LIMIT_PER_IP` | `20` | Claude-backed requests (Troubleshoot, Escalate, Translate combined) per client IP per hour |
| `RATE_LIMIT_GLOBAL_PER_DAY` | `300` | Claude-backed requests per day for everyone combined, a hard ceiling on API spend |

**`frontend/.env.local`**

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_API_URL` | Backend base URL |

---

## Usage

### Through the UI

Open http://localhost:3000 and pick a feature. For example, on **Troubleshoot** you could enter:

> User says they can't log in to Microsoft 365, password not working

If the problem needs escalating, click through to **Escalate**. The ticket text comes with you.

### Through the API

```bash
curl -X POST http://localhost:8000/api/query \
  -H 'Content-Type: application/json' \
  -d '{"query": "User locked out of Azure AD after password reset", "platform": "windows"}'

curl -X POST http://localhost:8000/api/escalate \
  -H 'Content-Type: application/json' \
  -d '{"description": "Account re-locks every few minutes", "steps_tried": ["Unlocked in Entra", "Reset password"], "platform": "windows"}'

curl -X POST http://localhost:8000/api/translate \
  -H 'Content-Type: application/json' \
  -d '{"technical_text": "KDC returned KRB5KDC_ERR_PREAUTH_FAILED, event ID 4771.", "tone": "patient"}'

curl http://localhost:8000/api/scenarios
curl http://localhost:8000/api/scenarios/KA-WIN-001
```

Errors always come back as `{"error": "message", "code": "ERROR_CODE"}`. The full request and response contracts are in [`CLAUDE.md`](CLAUDE.md#api-contracts).

### Tests

```bash
cd backend && source venv/bin/activate
pytest
```

20 tests, none of which call Claude:

| File | Tests | What it checks |
|---|---|---|
| `test_pipeline.py` | 5 | The Claude calls, against a fake API: structured outputs, the token budget, cut-off replies |
| `test_rate_limit.py` | 10 | Per-IP and daily limits on the real app, including spoofed `X-Forwarded-For` |
| `test_errors.py` | 3 | A failed Claude call returns a generic message; the details only go to the logs |
| `test_retrieval.py` | 2 | Retrieval quality: each article's own symptoms as a query, 100% recall, and a cap on wrong articles returned alongside the right one. Needs a seeded ChromaDB |

[CI](.github/workflows/ci.yml) runs them on every pull request (Python 3.12, CPU-only torch, ChromaDB seeded with all 25 articles), plus the frontend's lint, type-check and build. `main` only accepts changes that pass.

---

## Knowledge base

The articles are JSON files in `backend/kb/articles/`, one per scenario (`KA-WIN-001` to `KA-WIN-025`).

**To add or edit an article:**

1. Follow the schema in [`CLAUDE.md`](CLAUDE.md#knowledge-base--ka-article-format) and the quality checklist in [`docs/ka-template.html`](docs/ka-template.html).
2. Set `verification_status` to `unverified`. Only change it to `verified` after actually following the steps on a real Windows/M365 setup. Use `failed` if the article turned out to be wrong.
3. Re-seed with `python kb/seed.py`, then run `pytest` to check retrieval hasn't regressed.

---

## Deployment

- **Backend (Railway, project `lore-it`):** the root directory is `/backend`, built by Nixpacks from `requirements.txt`. There's no Dockerfile. `backend/Procfile` re-seeds ChromaDB on every startup, then starts Uvicorn, so each deploy or restart takes a few minutes. Set the same env vars as `.env` in the Railway dashboard, with `ALLOWED_ORIGINS` including `https://lore-it.netlify.app`.
- **Frontend (Netlify, site `lore-it`):** configured in `frontend/netlify.toml` and deployed with `netlify deploy --prod` from `frontend/`. `NEXT_PUBLIC_API_URL` is set in Netlify, not in the repo.
- **Deploy auth:** the Netlify CLI's browser login crashes on Node 24. Use token auth (`NETLIFY_AUTH_TOKEN`, `RAILWAY_TOKEN`) instead.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `TypeError: __webpack_modules__[moduleId] is not a function` on every route | You ran `npm run build` while `npm run dev` was running. Stop the dev server, run `rm -rf .next`, then run `npm run dev` again. |
| ChromaDB crashes on start with a `posthog.capture()` error | Keep `posthog==3.7.4` pinned in `requirements.txt`. |
| Claude returns 401 even though `.env` has the right key | A shell-level `ANTHROPIC_API_KEY` could be overriding `.env`, but `config.py` already guards against this with `load_dotenv(override=True)`. Check that `backend/.env` itself holds the right key. |
| Browser shows a CORS error | Add the frontend's origin to `ALLOWED_ORIGINS` and restart the backend. |
| Scenarios are empty or queries return nothing | ChromaDB hasn't been seeded. Run `python kb/seed.py` from `backend/`. |

---

## Repository map

| Path | What's there |
|---|---|
| `backend/` | FastAPI app: `api/routes/`, `rag/` (pipeline, embedder, Chroma client, prompts), `kb/` (articles and seed script), `tests/` |
| `frontend/` | Next.js app: `src/app/` (pages), `src/components/`, `src/lib/` (API client, types, storage) |
| `CLAUDE.md` | **Source of truth** for architecture, scope, API contracts, prompts and the article schema |
| `WORKFLOW.md` | How the pieces interact, with diagrams and build status |
| `STRATEGY.md` | Git workflow (trunk-based, short-lived `feature/*` branches) |
| `RAPPORT.md` | Session handoff notes: where work stopped and why |
| `docs/lore-mvp-v2.html` | Product blueprint v2: users, the 25 scenarios, the Phase 1–3 roadmap |
| `docs/ka-template.html` | Knowledge article template and quality checklist (aligned with ITIL and KCS) |
| `docs/TechDesk AI — MVP Blueprint (standalone).mhtml` | Original blueprint from when the project was called TechDesk AI. Superseded by v2. |

If this README and `CLAUDE.md` disagree, `CLAUDE.md` wins. Update both.

## Roadmap

- **Phase 1 (now):** Windows + M365, the 4 features above, no auth. All 25 articles are written but unverified. They're waiting on access to a real Windows/M365 setup to test them.
- **Phase 2:** turning closed tickets into draft articles, and content-gap detection.
- **Phase 3:** macOS and Linux content, and more experienced users.
