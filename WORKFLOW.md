# Lore — Workflow

Companion to `CLAUDE.md` (architecture/contracts) and `PROMPT.md` (current build task). This file shows *how the pieces move*, not just what they are.

## 1. System overview

```mermaid
flowchart TD
    Engineer["Early-career IT engineer\n(no login, Phase 1)"]

    subgraph Frontend["Next.js frontend (localhost:3000)"]
        Troubleshoot["/troubleshoot"]
        Escalate["/escalate"]
        Translate["/translate"]
        Scenarios["/scenarios"]
    end

    subgraph Backend["FastAPI backend (localhost:8000)"]
        QueryRoute["POST /api/query"]
        EscalateRoute["POST /api/escalate"]
        TranslateRoute["POST /api/translate"]
        ScenariosRoute["GET /api/scenarios(/:id)"]
        Pipeline["rag/pipeline.py"]
    end

    Chroma[("ChromaDB\ncollection: lore-kb-windows")]
    Claude["Anthropic Claude API\nHaiku 4.5 (query) / Sonnet 5 (escalate)"]
    KB["backend/kb/articles/*.json\n(25 KA articles)"]

    Engineer --> Troubleshoot & Escalate & Translate & Scenarios
    Troubleshoot --> QueryRoute
    Escalate --> EscalateRoute
    Translate --> TranslateRoute
    Scenarios --> ScenariosRoute

    QueryRoute --> Pipeline
    EscalateRoute -.->|not built yet| Claude
    TranslateRoute -.->|not built yet| Claude
    ScenariosRoute -.->|not built yet| Chroma

    Pipeline --> Chroma
    Pipeline --> Claude
    KB -->|"backend/kb/seed.py"| Chroma
```

`EscalateRoute`, `TranslateRoute`, and `ScenariosRoute` are stubbed by contract in `CLAUDE.md` but not implemented yet — see [§4 Build status](#4-build-status).

## 2. RAG troubleshooting query — the validated Phase 1 loop

```mermaid
sequenceDiagram
    actor Eng as Engineer
    participant API as POST /api/query
    participant Emb as embedder.py\n(all-MiniLM-L6-v2)
    participant DB as ChromaDB\n(lore-kb-windows)
    participant LLM as Claude\n(claude-haiku-4-5-20251001)

    Eng->>API: { query, platform: "windows" }
    API->>Emb: embed_one(query)
    Emb-->>API: 384-dim vector
    API->>DB: query(k=4, filter platform=windows)
    DB-->>API: up to 4 articles (cosine sim >= 0.4)
    API->>API: format_context() — decode JSON-encoded metadata
    API->>LLM: TROUBLESHOOT_PROMPT(context, query)
    LLM-->>API: { answer, steps, escalate_if, confidence, note }
    API->>API: attach sources[] with verification_status
    API->>API: if any source not "verified" -> prepend caution to note
    API-->>Eng: QueryResponse JSON
```

Note: `score_threshold = 0.4` can legitimately return **zero** hits for an out-of-scope query — the pipeline still calls Claude with an empty-context prompt, which is instructed to set `confidence: "low"` in that case (see `TROUBLESHOOT_PROMPT` in `rag/prompts.py`).

## 3. KA article verification lifecycle

Added 2026-09-19 because all 25 articles are being authored without Windows-device access yet — see decision log in `CLAUDE.md`.

```mermaid
stateDiagram-v2
    [*] --> unverified: article written
    unverified --> verified: tested on real Windows/M365,\nsteps confirmed correct
    unverified --> failed: tested, something was wrong\n(bad step, outdated UI, etc.)
    failed --> unverified: article rewritten
    verified --> failed: UI/process changed,\nre-test fails later

    note right of unverified
        seed.py ingests it anyway.
        /api/query still returns it,
        but response.note carries a
        caution + sources[].verification_status
        flags it explicitly.
    end note
```

Flipping status requires re-running `python backend/kb/seed.py` to re-upsert the article's metadata into ChromaDB — the collection isn't watching the filesystem.

## 4. Build status

Tracking against the build order in `CLAUDE.md` and the scope in `PROMPT.md`.

| # | Step | Status |
|---|---|---|
| 1 | Repo scaffold | ✅ Done |
| 2 | FastAPI + `/health` | ✅ Done |
| 3 | ChromaDB client + `lore-kb-windows` collection | ✅ Done |
| 4 | `kb/seed.py` ingestion | ✅ Done |
| 5 | RAG pipeline validated end-to-end (`/api/query`) | ✅ Done — see §2 |
| — | KA articles 1–25 written (`unverified`) | ✅ Done — all 25 written and seeded |
| 6 | `/api/escalate` | ✅ Done — live-verified against Claude Sonnet 5 |
| 7 | `/api/translate` | ✅ Done — live-verified against Claude Haiku 4.5 |
| 8 | `/api/scenarios`, `/api/scenarios/{id}` | ✅ Done — served from ChromaDB metadata, no LLM call |
| 9 | Frontend (Next.js) | 🔄 Built, not visually verified — see note below |

**Frontend status note (2026-09-19):** all pages/components from CLAUDE.md's repo structure are written — home, troubleshoot, escalate, translate, scenarios (list + detail). `npx tsc --noEmit` and `next build` both pass clean. Never confirmed in an actual browser: the session's Chrome ran on a different device (the MacBook Air) than the dev servers (the iMac), and cross-device access failed with `Connection reset by peer` — most likely this machine's Norton/Symantec firewall resetting inbound connections rather than a code issue. Test locally on the iMac itself (`cd frontend && npm run dev`, open `localhost:3000`) before trusting the UI actually renders correctly.

## 5. Known deviations from the original CLAUDE.md spec

These were flagged and resolved during the build — kept here as a quick index, full reasoning lives in `CLAUDE.md` itself:

- **Chunking strategy**: section-level chunking scrapped for Phase 1; one ChromaDB document per article instead.
- **Seed embedding text**: richer than the original spec (adds resolution steps + escalate_if, not just title/symptoms/root_cause).
- **LLM model IDs**: `claude-3-5-haiku-20241022` / `claude-3-5-sonnet-20241022` were retired; swapped to `claude-haiku-4-5-20251001` / `claude-sonnet-5`.
- **Verification status**: new field not in the original schema, added to track sketch-vs-tested KA articles.
- **Claude Sonnet 5 multi-block responses**: unlike Haiku (single text block), Sonnet 5 was observed returning two content blocks, the first with `text=None`. `_call_claude_json` in `rag/pipeline.py` now joins all non-null text blocks instead of assuming `response.content[0]` holds everything — fixed 2026-09-19 after `/api/escalate` failed with `'NoneType' object has no attribute 'strip'`.
