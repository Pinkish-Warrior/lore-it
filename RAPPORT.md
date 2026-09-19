# Lore — Session Report

**Read this first when picking the project back up — especially the first time on the iMac.** `CLAUDE.md` is the source of truth for architecture/contracts; this file is the handoff note for exactly where things were left and why.

Written: 2026-09-19, end of session (backend fully built and verified; frontend scaffolded but never visually tested).

---

## 1. Where things actually stand

| Piece | Status |
|---|---|
| Backend — all 4 routes (`query`, `escalate`, `translate`, `scenarios`) | ✅ Built and live-verified against the real Anthropic API |
| 25 KA articles | ✅ Written, seeded into ChromaDB (all `unverified` — none tested on a real Windows device yet) |
| Frontend — home, troubleshoot, escalate, translate, scenarios (list + detail) | 🔄 Fully written. `tsc --noEmit` and `next build` both pass clean. **Never confirmed in an actual browser.** |

See `WORKFLOW.md` §4 for the full build-order checklist.

## 2. The one thing to do first: verify the frontend actually works

This session's browser (claude-in-chrome) ran on the MacBook Air, not the iMac where the dev servers run. Cross-device access failed with `Connection reset by peer` — most likely this Mac's Norton/Symantec firewall resetting inbound connections, not a code issue (macOS's own Application Firewall was confirmed working after allow-listing Python and Node; Norton sits on top of that and wasn't touched).

**If you're reading this on the iMac itself**, this problem doesn't apply — just run both servers and open `localhost:3000` directly:

```bash
cd backend && source venv/bin/activate && uvicorn main:app --port 8000
cd frontend && npm run dev
```

Then click through the golden path for real: home → troubleshoot a query → escalate a ticket → translate some jargon → browse scenarios → open one scenario detail. Nothing about the actual UI rendering, layout, or interactivity has been confirmed — only that it compiles.

**Do not run `npm run build` while `npm run dev` is also running against the same `.next` folder** — it corrupts the dev server's webpack module cache and throws `TypeError: __webpack_modules__[moduleId] is not a function` on every route until you `rm -rf .next` and restart `npm run dev`. Hit this once already this session.

## 3. Gotchas fixed this session — don't rediscover these

- **ChromaDB telemetry crash**: `chromadb==0.5.23` calls `posthog.capture()` positionally; an unpinned `posthog` resolves to a version with a different signature and throws on every client start. Fixed by pinning `posthog==3.7.4` in `requirements.txt` and setting `anonymized_telemetry=False` in `rag/chroma_client.py`.
- **Shell env var shadowing `.env`**: a stale `ANTHROPIC_API_KEY` exported somewhere in this session's shell ancestry (likely Claude Code's own auth) was silently overriding the correct value in `backend/.env`, because `pydantic-settings` gives real OS env vars priority over `.env` by default. Fixed permanently in `config.py` with `load_dotenv(override=True)` — this only mutates that one process's environment, never the shell or Claude Code's own auth.
- **Sonnet 5 multi-block responses**: unlike Haiku's single text block, Claude Sonnet 5 was observed returning two content blocks with the first's `text=None`. `_call_claude_json` in `rag/pipeline.py` now joins all non-null text blocks instead of trusting `response.content[0]`.
- **FastAPI error shape**: default `HTTPException`/validation errors return `{"detail": ...}`, but CLAUDE.md's "Key conventions" locks in `{"error": ..., "code": ...}`. Added global exception handlers in `main.py` so every route actually matches the documented contract — the frontend's `lib/api.ts` parses errors against this shape.
- **macOS Application Firewall**: had an explicit *block* rule for the exact Python binary running uvicorn (`/opt/homebrew/Cellar/python@3.12/.../Python.app`), and no rule for Node — both silently rejected inbound connections. Allow-listed via `socketfilterfw --unblockapp` for both. If dev servers ever become unreachable again even on `localhost`, check `socketfilterfw --listapps` first.

## 4. Git state

6 local commits ahead of `origin/main`, **nothing pushed**. Run `git log --oneline -8` to see them; nothing destructive was done, just ordinary feature commits plus the fixes above.

One long-standing untracked file, never touched or asked about: `docs/TechDesk AI — MVP Blueprint (standalone).mhtml`. Leave it alone unless the user says otherwise.

## 5. What's next after the frontend is confirmed working

Per CLAUDE.md's build order, everything through step 9 (frontend) is done once the browser check above passes. From there it's polish/scope work, not architecture — nothing else is blocked. Good candidates:

- Actually verifying a few KA articles on a real Windows/M365 environment and flipping their `verification_status` to `"verified"` (then re-run `python backend/kb/seed.py`) — right now all 25 are `unverified` and every `/api/query` response carries a caution note because of it.
- Deploying: Railway (backend) + Netlify (frontend) configs already exist (`Dockerfile`, `netlify.toml`) but have never been used.
