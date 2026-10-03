# Lore — Session Report

**Read this first when picking the project back up — especially the first time on the iMac.** `CLAUDE.md` is the source of truth for architecture/contracts; this file is the handoff note for exactly where things were left and why.

Written: 2026-09-19, end of session (backend fully built and verified; frontend scaffolded but never visually tested).

**Latest session: 2026-10-03, see §14a** (Q&A placeholders filled; the re-export, PDF fallback and sharing are still open). Start there.

---

## 1. Where things actually stand

| Piece | Status |
|---|---|
| Backend — all 4 routes (`query`, `escalate`, `translate`, `scenarios`) | ✅ Built and live-verified against the real Anthropic API |
| 25 KA articles | ✅ Written, seeded into ChromaDB (all `unverified` — none tested on a real Windows device yet) |
| Frontend — home, troubleshoot, escalate, translate, scenarios (list + detail) | 🔄 Confirmed in-browser on the iMac (2026-09-20): all 4 pages navigate and render correctly in both light and dark mode. **Functional submission not yet confirmed** — no one has actually typed a query/ticket/text into a form and watched the real response render in the UI (only that the underlying `/api/*` endpoints return correct data — see §2). |

See `WORKFLOW.md` §4 for the full build-order checklist.

## 2. Frontend browser verification — status as of 2026-09-20

The MacBook Air / iMac cross-device networking problem from 2026-09-19 (claude-in-chrome on the Air couldn't reach the iMac's dev servers, `Connection reset by peer`) is moot once you're working directly on the iMac — confirmed this session: both servers reachable and working fine from `localhost` on the iMac itself.

```bash
cd backend && source venv/bin/activate && uvicorn main:app --port 8000
cd frontend && npm run dev
```

**Confirmed this session:** all 4 pages (home, troubleshoot, escalate, translate, scenarios) navigate correctly; light mode and dark mode both checked and look fine (no in-app toggle in Phase 1 — override via Chrome DevTools' Rendering panel → "Emulate CSS media feature prefers-color-scheme", or macOS System Settings → Appearance, to check one without the other). All 4 `/api/*` endpoints independently verified via curl to return correct, well-formed data matching CLAUDE.md's documented contracts (including the `{error, code}` shape on a 404).

**Still not confirmed — the actual remaining gap:** functional submission through the UI itself. No one has typed a real query/ticket/text into a form on this iMac and watched the live response render — only that the API layer behind it is correct. Client-side concerns (response parsing, loading states, error display, `AnswerBlock`/`EscalationNote` rendering) are unverified. This is the next thing to do before calling the frontend fully validated.

**Do not run `npm run build` while `npm run dev` is also running against the same `.next` folder** — it corrupts the dev server's webpack module cache and throws `TypeError: __webpack_modules__[moduleId] is not a function` on every route until you `rm -rf .next` and restart `npm run dev`. Hit this again this session too — a corrupted dev server was found still running on port 3000 from an earlier, unrelated session; killed it and did a clean `rm -rf .next` + restart before continuing.

## 3. Gotchas fixed this session — don't rediscover these

- **ChromaDB telemetry crash**: `chromadb==0.5.23` calls `posthog.capture()` positionally; an unpinned `posthog` resolves to a version with a different signature and throws on every client start. Fixed by pinning `posthog==3.7.4` in `requirements.txt` and setting `anonymized_telemetry=False` in `rag/chroma_client.py`.
- **Shell env var shadowing `.env`**: a stale `ANTHROPIC_API_KEY` exported somewhere in this session's shell ancestry (likely Claude Code's own auth) was silently overriding the correct value in `backend/.env`, because `pydantic-settings` gives real OS env vars priority over `.env` by default. Fixed permanently in `config.py` with `load_dotenv(override=True)` — this only mutates that one process's environment, never the shell or Claude Code's own auth.
- **Sonnet 5 multi-block responses**: unlike Haiku's single text block, Claude Sonnet 5 was observed returning two content blocks with the first's `text=None`. `_call_claude_json` in `rag/pipeline.py` now joins all non-null text blocks instead of trusting `response.content[0]`.
- **FastAPI error shape**: default `HTTPException`/validation errors return `{"detail": ...}`, but CLAUDE.md's "Key conventions" locks in `{"error": ..., "code": ...}`. Added global exception handlers in `main.py` so every route actually matches the documented contract — the frontend's `lib/api.ts` parses errors against this shape.
- **macOS Application Firewall**: had an explicit *block* rule for the exact Python binary running uvicorn (`/opt/homebrew/Cellar/python@3.12/.../Python.app`), and no rule for Node — both silently rejected inbound connections. Allow-listed via `socketfilterfw --unblockapp` for both. If dev servers ever become unreachable again even on `localhost`, check `socketfilterfw --listapps` first.

## 4. Git state

All commits through this session are pushed to `origin/main` — working tree clean as of 2026-09-20. Run `git log --oneline -15` for the full recent history.

One long-standing untracked file, never touched or asked about: `docs/TechDesk AI — MVP Blueprint (standalone).mhtml`. Leave it alone unless the user says otherwise.

## 5. What's next after the frontend is confirmed working

Per CLAUDE.md's build order, everything through step 9 (frontend) is done once the browser check above passes. From there it's polish/scope work, not architecture — nothing else is blocked. Good candidates:

- Actually verifying a few KA articles on a real Windows/M365 environment and flipping their `verification_status` to `"verified"` (then re-run `python backend/kb/seed.py`) — right now all 25 are `unverified` and every `/api/query` response carries a caution note because of it.
- Deploying: Netlify (frontend) config exists (`netlify.toml`), never used. Backend deployment is **in progress** — see §7 below for exactly where it was left off.

## 6. Known limitation — RAG retrieval threshold tuning debt

Written: 2026-09-20, after the first real browser-tested query ("black screen troubleshooting") came back low-confidence/no-match despite a genuinely relevant article existing in the KB.

**What happened:** `SCORE_THRESHOLD` in `backend/rag/pipeline.py` was `0.4`. KA-WIN-023 ("Laptop won't turn on / power issue") has "The screen stays black even though the power light is on" as a listed symptom, but scored cosine similarity 0.3772 against that query — just under the cutoff, so it got filtered and the user got a generic escalate-elsewhere fallback instead of a real answer.

**Fix applied this session:** lowered `SCORE_THRESHOLD` to `0.35` (also updated in `CLAUDE.md`'s Retrieval config section). Verified against the black-screen query, then stress-tested against all 25 articles by querying each article's own `symptoms` list (100 queries total, `K=4` matching production):

| Metric | at 0.4 (old) | at 0.35 (new) |
|---|---|---|
| Queries where correct article sat in top-4 but got filtered out entirely | 7/100 | 3/100 |
| Queries where a *wrong* article also got admitted alongside the correct one | 31/100 | 49/100 |

The correct article never lost its top rank to a wrong one in any test — the tradeoff is real but bounded: fewer false "no match" responses, at the cost of more queries (mostly in the Identity & Access cluster — password reset, lockout, MFA, conditional access all share vocabulary) carrying an extra, weaker secondary source into the LLM's context. Net judged worth it, but 0.35 is still a hand-picked number, not a properly tuned one.

**Was broken at 0.35, fixed same session:** `KA-WIN-008` (slow PC) and `KA-WIN-020` (Wi-Fi/DNS) each had one symptom bullet too short/generic to retrieve reliably (0.25–0.34 cosine, below threshold; one case didn't even make the top-4). Reworded both to reuse each article's own `root_cause` vocabulary (commit `a0c7313`) — full 25-article KB self-test now retrieves **101/101** listed symptoms correctly (was 97/100). `seed.py` re-run, no backend restart needed (persistent Chroma client, not cached).

### 6a. The bigger finding: query register, not just wording

Written: 2026-09-20, same session, after the KB rewording only partially closed the gap on *paraphrased* (non-verbatim) versions of the same complaints.

Testing kept using raw end-user colloquial phrasing ("the laptop fan is loud and it's lagging") as a stand-in for real `/api/query` input — but that's the wrong persona. Lore's actual user is the support engineer summarizing a ticket, not the end user typing directly (per CLAUDE.md's own two Phase 1 personas, and its `/api/query` example: `"User says they can't log in to Microsoft 365 — password not working"` — a ticket-style gloss, not verbatim speech). The KB's `symptoms` field is deliberately end-user verbatim (that's its documented job per `docs/ka-template.html` — helping the engineer recognize what the user said), so it was never a good proxy for what should be typed into the search box.

Rephrasing the same three complaints as an engineer actually would:

| Query | Raw colloquial | Engineer ticket-style |
|---|---|---|
| slow PC / freeze-then-catch-up | 0.32 (filtered, wrong top match) | 0.52 (admitted, correct) |
| slow PC / fan noise | 0.25–0.30 (filtered) | 0.47 (admitted, correct) |
| intermittent site loading | 0.25 (filtered) | 0.58 (admitted, correct) |

Register affects retrieval score more than the threshold or KB wording ever could. **Fix applied (commit `a0c7313`):** nudged `frontend/src/app/troubleshoot/page.tsx` copy toward ticket-summary framing — label changed `"Query"` → `"Ticket summary"`, subtitle changed to *"Summarize the ticket as you would for a colleague — not just what the user said."* Deliberately the simplest option (two lines of copy, no backend change) over the alternative considered (an LLM query-normalization/rewrite step before embedding) — that remains the natural next step if the UI nudge proves insufficient in practice, since engineers under time pressure may still type tersely regardless of labeling.

**Next steps when picking this back up:**
1. ~~Turn the 100+-query sweep into a real regression test~~ — done: `backend/tests/test_retrieval.py` (commit `5105abe`).
2. If terse queries still show up in real usage despite the UI nudge, add a query-normalization step (cheap Haiku call rewriting input to ticket-style phrasing before embedding) — the more complete fix, deliberately deferred for now to keep Phase 1 simple.
3. Consider a lightweight reranker or a per-category threshold for the Identity & Access cluster specifically, since that's where nearly all the cross-contamination concentrates. `CLAUDE.md`'s retrieval config already has `rerank = False` flagged as a Phase 1 simplification, not a permanent decision.
4. Real tuning eventually wants actual engineer query logs rather than synthetic benchmark text (KB symptoms *or* my own hand-written ticket-style examples) — consistent with CLAUDE.md's Phase 2 plan to build from real usage data.

## 7. Backend deployment — done

Written: 2026-09-20 (setup), completed 2026-09-21.

**What's done:**
- `backend/Procfile` added: `web: python kb/seed.py && uvicorn main:app --host 0.0.0.0 --port $PORT` — re-seeds ChromaDB on every startup since `chroma_data/` is gitignored/ephemeral (no persistent volume — deliberate simplicity call for a time-boxed deploy, see `CLAUDE.md`'s Deployment section for the full reasoning and upgrade path).
- Decided: **Railway Nixpacks auto-build, no Dockerfile** — one was never actually written despite older docs implying it existed; corrected in `CLAUDE.md`.
- Both documented in `CLAUDE.md`'s Deployment section (commit `318cd23`), pushed.
- Railway project **`lore-it`**: Root Directory set to `/backend`; env vars set (`ANTHROPIC_API_KEY`, `CHROMA_PATH=./chroma_data`, `CHROMA_COLLECTION=lore-kb-windows`, `ALLOWED_ORIGINS=http://localhost:3000,https://lore.netlify.app`); build succeeded via Nixpacks; public domain generated (target port 8080, matches `$PORT`).
- **Live at `https://lore-it-production.up.railway.app`** — `/health` verified returning `{"status":"ok"}` (2026-09-21).
- Watch Paths fixed to glob syntax `backend/**` (was a plain `backend` pattern) — confirmed 2026-09-21.

## 8. Next session — pick up here

Written: 2026-09-21, end of session. **Item 1 done 2026-09-22 — see §10.**

Two things left, both real chunks of work (not quick):

1. ~~**Deploy frontend to Netlify.**~~ Done 2026-09-22 — see §10.
2. **Confirm functional UI submission** (still the real remaining gap per §2 above) — type a real query/ticket/text into each of the 4 pages **on the iMac itself**, not from the Air. See §9 below for why.

No architecture decisions pending, nothing blocked — just this one.

## 10. Frontend deployed to Netlify — done

Written: 2026-09-22.

- Netlify CLI's browser OAuth login (`netlify login`) crashed with `TypeError: Cannot set property name of [Object] which has only a getter` — a known incompatibility with Node 24 (no version manager installed on this Air to fall back to an older Node). Worked around by authenticating with a Netlify Personal Access Token (`NETLIFY_AUTH_TOKEN` env var) instead of the interactive flow. Same class of issue would likely hit `railway login` too, so used a Railway project token (`RAILWAY_TOKEN`) there as well — worth defaulting to token auth over browser login for both CLIs on this machine going forward.
- New Netlify site created: **`lore-it`**, account slug `pinkish-warrior` (display name "01Founders" in the dashboard — the slug and display name differ, worth remembering if scripting against the API again). Live at **`https://lore-it.netlify.app`**.
- `NEXT_PUBLIC_API_URL=https://lore-it-production.up.railway.app` set as a Netlify env var (dashboard/CLI, not a repo file) — confirmed via `netlify env:set`.
- Production build deployed via `netlify deploy --prod` — build succeeded (`next build`, 9 static/dynamic routes, ~48s total). Live and serving.
- Railway's `ALLOWED_ORIGINS` updated from the `https://lore.netlify.app` placeholder to the real domain `https://lore-it.netlify.app` (kept `http://localhost:3000` for local dev). This triggered an automatic redeploy (re-seeds ChromaDB per the Procfile, took ~7 minutes this time — longer than the ~1 minute noted in CLAUDE.md, possibly a cold Nixpacks/model-download cache; not investigated further since it completed fine). Verified live: `curl -H "Origin: https://lore-it.netlify.app" .../health` now returns `access-control-allow-origin: https://lore-it.netlify.app`.
- Netlify and Railway CLI auth tokens were used from a gitignored scratchpad file for this session only, then deleted — nothing persisted to the repo or to `~/.netlify`/Railway config beyond the CLI's own session state.

**Not done yet:** actually opening `https://lore-it.netlify.app` in a browser and clicking through the 4 pages — this session only confirmed the build succeeded and the API is reachable (CORS-wise), not that the deployed frontend renders/functions correctly. That's still folded into §9's "functional UI submission" check, now doable on the live Netlify URL from any device (not iMac-only, since it's no longer local dev servers).

**Update, same day:** the functional UI check above was actually run against the live site (`https://lore-it.netlify.app/troubleshoot`) — a real query submitted and a correct structured response rendered. Frontend confirmed working end-to-end in production. Found one real gap while doing this — see §11.

## 11. ~~Backlog~~ Fixed — Troubleshoot → Escalate doesn't carry the ticket text over

Written: 2026-09-22, found while doing the live functional UI check. **Fixed same day** — see "Resolution" at the end of this section.

**What happens:** type a ticket description into Troubleshoot, get a response, then click through to Escalate to get a complexity/escalation assessment on the same ticket — the Escalate page's `description` field is empty. You have to retype the same text.

**Why:** `frontend/src/app/troubleshoot/page.tsx` and `frontend/src/app/escalate/page.tsx` each hold their own `query`/`description` in local `useState` (`troubleshoot/page.tsx:11`, `escalate/page.tsx:11`). Next.js unmounts a page's component tree on route change, so that state is simply gone — there's no shared store between routes. This is consistent with CLAUDE.md's explicit Phase 1 scope (**no state management library**, **no ticket history saved per user**) — the 4 features were built as independent tools, not a connected workflow, so this isn't a regression, just a gap nobody had hit yet.

**Fix plan for next session (agreed with user, not yet implemented):**
1. On Troubleshoot's `handleSubmit` success, write the submitted `query` to `sessionStorage` (e.g. key `lore:lastTicketText`) — `troubleshoot/page.tsx:18-28`.
2. On Escalate page mount (`useEffect`), read that key and use it to initialize `description`'s `useState` if present — `escalate/page.tsx:11`. Clear the key after reading, or leave it — TBD, lean toward clearing so it doesn't stick around stale on a later unrelated visit.
3. `sessionStorage` (not `localStorage`) is the right choice — ticket-scoped, cleared when the tab closes, no risk of a stale ticket silently reappearing days later.
4. Deliberately **not** a shared React context or state library — a few lines in two files, consistent with "React `useState`/`useEffect` are sufficient for Phase 1."
5. Worth a quick UX call at the same time: should Escalate show something like "Pre-filled from your last Troubleshoot query" so it's not surprising, or just silently pre-fill? Lean toward a small inline note.
6. Same gap likely doesn't apply to Translate or Scenarios — they're not part of the same "diagnose → escalate" flow, so out of scope for this fix unless the user wants it more broadly.

**Resolution (2026-09-22):** implemented as planned above.
- Troubleshoot writes the submitted query to `sessionStorage["lore:lastTicketText"]` on success only (a failed query doesn't overwrite it).
- Escalate reads it once on mount, pre-fills `description`, then **clears** the key (answers item 2's TBD) — reloading Escalate gives an empty form.
- Inline note "Pre-filled from your last Troubleshoot query." shown under the field (item 5); hides as soon as the user edits the text.
- Key lives in `frontend/src/lib/storage.ts`, not exported from a page file — Next.js App Router rejects non-page exports from `page.tsx` at build time.
- All storage access wrapped in try/catch — storage blocked/private mode just means no pre-fill.
- Verified: `tsc`, `next lint`, `next build` clean; headless-Chrome end-to-end run against local servers on the iMac (7/7 checks: response renders, key saved, pre-fill via nav link, note shown, key cleared, note hides on edit, reload empty); then confirmed manually by the user.
- Translate/Scenarios left alone (item 6).

## 12. Rename to Lore-IT + production deploy — done

Written: 2026-09-22.

- User-facing brand changed `Lore` → **`Lore-IT`** (commit `73a3844`): browser tab title (`layout.tsx`), header logo link (`Header.tsx`), home heading (`page.tsx`). Tagline "A cache empties. Lore accumulates." deliberately left as-is — it's wordplay on the word, not the brand. Repo folder, package name, Netlify/Railway project names, and `lore:` storage key prefix unchanged.
- §11 fix (`bcc0770`) + rename deployed to Netlify via `netlify deploy --prod`, run by the user with `NETLIFY_AUTH_TOKEN` inline (Netlify CLI isn't logged in on the iMac either — token auth remains the way). Verified live: `<title>Lore-IT</title>` served, and `lore:lastTicketText` present in the deployed `escalate` page chunk. Railway not redeployed — frontend-only changes.
- Small leftover: `backend/venv/bin/activate` line 75 prints `command not found: past` on activation — harmless, likely a stray accidental edit. Not investigated.

## 13. Answer-quality fixes from live test tickets — done (2026-09-22)

Triggered by three test tickets run against production: Outlook (KB match), Salesforce (no KB coverage), OneDrive (Troubleshoot → Escalate progression), plus a Polycom borderline case.

**Done:**
1. **Relative retrieval margin** — `RELATIVE_MARGIN = 0.15` in `backend/rag/pipeline.py`: a secondary hit must score within 0.15 of the top hit, on top of the existing absolute `SCORE_THRESHOLD = 0.35`. Weak ride-along articles were getting admitted beside strong matches (Outlook 0.70 dragged in VPN at 0.36; OneDrive 0.80 dragged in mapped-drive at 0.43). Sweep over all 101 KB symptoms:

   | Margin | Recall | Noise |
   |---|---|---|
   | none (before) | 100% | 51.5% |
   | 0.25 | 100% | 41.6% |
   | 0.20 | 100% | 35.6% |
   | **0.15 (chosen)** | **100%** | **25.7%** |
   | 0.10 | 100% | 12.9% |

   Chose 0.15 over 0.10 deliberately — the "noise" metric counts *any* second article as wrong, but in the Identity & Access cluster (password/lockout/MFA) a close second article is often genuinely relevant. `tests/test_retrieval.py` `MAX_NOISE_RATE` tightened 0.65 → 0.35 to lock in the gain. `CLAUDE.md` retrieval config updated.
2. **No-match answers no longer look like matches:**
   - Frontend `AnswerBlock.tsx`: when `confidence === "low"` and there are no steps, the Sources card is titled **"Closest article — not a match"**; the Steps card is hidden whenever steps are empty (previously rendered an empty "Steps" header).
   - Backend `answer_query`: the "draws on unverified article(s)" caution is only added when the answer has steps — a no-match answer didn't draw on anything.
3. **KB-gap logging** (was item 4 in the suggestion list) — `answer_query` logs one line `kb_gap {json}` (query, platform, confidence, top article + score) whenever confidence is low or nothing was retrieved. Goes to stderr via logger `lore.kb_gap` → visible in **Railway logs, filter on `kb_gap`**. This is the list of articles to write next, and the real-usage data §6 item 4 says tuning needs. Note: it logs the full ticket text — fine for Phase 1 synthetic/demo use, but revisit (truncate or redact) before real customer tickets go through it.

**Verified:** retrieval tests 2/2 pass; full pipeline run locally with real Claude calls on Outlook/Polycom/Salesforce (sources + caution + `kb_gap` lines as expected); headless-Chrome render check of all three against a fresh build.

**Still open — needs the user, not code:**
- **Verify the most-used KB articles on a real Windows/M365 machine** (§5): Outlook (KA-WIN-003), OneDrive (KA-WIN-004), password reset, AD lockout, MFA re-enrol. Flip `verification_status` → `"verified"` in each JSON, then `python backend/kb/seed.py` (Railway re-seeds on deploy anyway). Until then the caution note appears on every matched answer.

**Optional, not started:** pre-fill Escalate's "Steps already tried" from the steps Troubleshoot just suggested (engineer deletes what they didn't do). Slightly beyond Phase 1's "independent tools" scope — user's call.

**Gotchas hit this session:**
- `SentenceTransformer("all-MiniLM-L6-v2")` can hang indefinitely on the HuggingFace Hub network check when run from scripts on the iMac. Use `HF_HUB_OFFLINE=1` for local scripts/tests (model is already cached). Model load itself takes ~60s on the iMac.
- `pkill -f 'next start'` doesn't kill a running `npm run start` — the process renames itself `next-server`. Kill by port (`lsof -iTCP:3000 -sTCP:LISTEN`) instead. A stale server serving a rebuilt `.next` silently breaks client JS (buttons do nothing).
- An old uvicorn from an earlier session (PID 79408, port 8000) was still running on the iMac with pre-change code; testing used a fresh one on port 8001 instead of killing it.

## 14. Bootcamp presentation + Swagger docs — 2026-09-30

Written: 2026-09-30, end of session. Nothing is broken; the app, API and deck all work. This is a handoff for the talk.

### 14a. The presentation — done, a few things to fill in

A 30-minute talk for the **Generation UK&I bootcamp (ITS-LON21, 2026)**, presenter Tania Rosa, framed as one support ticket (INC-0001) moving through its lifecycle: status pill on every slide, New → Triage → In progress → Post-incident review → Work notes → Known issues → Pop quiz → Resolved → Closed.

- **The deck (source of truth): https://claude.ai/artifact/Mw3yumQWapmcPhfEguDCA7**, a Claude Slides artifact, **private**. Share it from its Share menu before anyone else needs to open it. Present, speaker notes and PDF/PPTX/web export all live there.
- **32 slides**, speaker notes on every one with cumulative timings adding up to exactly 30:00: cover · hook · problem · statement · who · ticket lifecycle · KB/KCS · **live demo (6 min)** · 3 fallback screenshot slides · how RAG works · why not a chatbot · 3 lessons (query register, "no match must not look like a match", margin tuning) · process · gotchas ("I was my own 1st-line engineer") · known issues · roadmap · **pop quiz (10 slides)** · takeaways · Q&A with a QR code to https://lore-it.netlify.app (tested, it scans).
- **Repo copy:** `docs/presentation/`: `slides/*.html` (one file per slide), `deck.json` (order/sections/fonts), `screenshots/` (3 fallback PNGs, `qr-lore-it.svg`, `shoot.mjs`). This is a **backup of the source**, not something to open directly. If the deck and repo ever disagree, the artifact wins.
- **Quiz design (deliberate, don't "fix" it back):** 5 questions, answered by the room holding up 1–4 fingers. Each question is **two slides**, question then answer (green outline, tick, one-line explanation). An earlier click-to-reveal build only ran in Present mode and leaked the answers in the editor and every export, so it was replaced. **Advance with → / Space / a clicker, not the mouse:** the answer cards look like buttons but a click anywhere in Present mode means "next slide", and slides can't host clickable elements. A standalone clickable quiz page was offered and **declined for now**. Revisit only if wanted.
- **Fallback screenshots** (slides 9–11) are real live output from 2026-09-30. Regenerate after app changes with `node docs/presentation/screenshots/shoot.mjs` (needs only Chrome + Node 24; drives headless Chrome over CDP, hides the Netlify badge, crops to the result cards, and overwrites `fb-*.png`). They then need re-uploading into the deck.

**Still to do before the talk:**
1. ~~**Q&A notes (slide 32):** fill in the real monthly running cost and how long the project took.~~ **Done 2026-10-03.** Cost: Railway free tier; the only spend is the Anthropic API on one account shared across all projects, so no separate Lore-IT bill. Time: one week, 2 hours a day Mon–Fri (~10 hours). Also on 2026-09-30 (late), slide 3 became "Five gaps", adding a fifth dark box on pasting tickets into a public AI chatbot; the notes bridge to slides 13 and 19. Talk is **Tuesday 2026-10-06**.
2. ~~**Re-export the downloadable copy:** `docs/Lore-IT — Bootcamp Talk.html` is **stale** (the 22-slide version). Export from the deck's Share › Export › web page, save over that file, then clean the viewer CSS lint exactly as before: remove empty `property: ;` declarations (18 errors), remove the 2 empty `{ }` rulesets, add `line-clamp: 2;` next to `-webkit-line-clamp`. **Leave** the 3 remaining warnings (`vertical-align` in the reset, `app-region`, `view-transition-group`); they're valid CSS the linter doesn't know. Then commit + push. This is the "second push for the download" agreed with the user.~~ **Done 2026-10-03.** 32-slide export saved over the file, same lint cleanup applied (empty `--custom-property: ;` lines left, they are valid CSS).
3. **On the day:** open `/health` about 10 minutes before (Railway re-seeds on restart and can be slow to wake). Also export a PDF as the offline fallback.

### 14b. Swagger / OpenAPI docs — done, live

FastAPI already served Swagger UI; it just wasn't useful. Commit `30f8c3e`, deployed to Railway (live about 7 minutes after push):
- **https://lore-it-production.up.railway.app/docs** (also `/redoc`, `/openapi.json`) now titled **Lore-IT API**, with a description (unverified KB, no auth, Claude endpoints cost credits), grouped by feature tag, per-route summaries and docstrings.
- **"Try it out" is pre-filled** with CLAUDE.md's contract examples (M365 password ticket, re-locking account, Kerberos error). Useful as a **second demo fallback**: if the Netlify frontend fails, show the backend answering live from `/docs`.
- Documented errors now show the real `{error, code}` shape (`ErrorResponse` in `api/models.py`, plus `VALIDATION_ERROR` / `UPSTREAM_ERROR` / `NOT_FOUND` response dicts) instead of FastAPI's default `{"detail": ...}`.
- Verified locally with `TestClient` (spec, tags, examples, `/docs`, `/redoc`, 422/404 bodies); retrieval tests pass. The 3 Claude endpoints weren't called (credits); their logic didn't change.

### 14c. Open items, not started

- **`pytest` import path:** plain `pytest` (what the README says) fails with `No module named 'rag'`, on `main` before this session too. `python -m pytest` works. Fix: a `backend/pytest.ini` with `pythonpath = .`, or change the README. One line; the user hasn't decided.
- **Rate limiting:** the API is open with no auth (Phase 1 by design), and each `/api/query`, `/api/escalate`, `/api/translate` call spends Anthropic credits. `/docs` makes that trivially easy. **Don't put the `/docs` URL on a slide**, and check Anthropic usage after the talk. Real fix = rate limiting (e.g. per-IP limits in FastAPI). Backlog.
- Everything from §13's "Still open" still stands: verify the top KB articles on a real Windows/M365 machine and flip them to `verified`.

### 14d. Git state

All on `main`, pushed. This session: `0c34d10` (presentation merge), `30f8c3e` (Swagger), `a77996b` (quiz/QR/name), plus the commit carrying this report and the two-slide quiz split. No feature branches left. The untracked `.mhtml` blueprint is still deliberately untouched.

## 9. Air → iMac dev-server networking still broken — do the functional check locally

Written: 2026-09-21. Attempted the functional UI submission check this session with the dev servers running on the iMac and the browser on the Air (via claude-in-chrome and directly in the user's own Chrome). Confirmed still broken, same symptom family as the 2026-09-19 note in §2 ("Connection reset by peer").

**What was tried, all failed with `ERR_EMPTY_RESPONSE`:**
- `http://100.69.31.119:3000` (Tailscale IP — confirmed current via `tailscale ip -4`)
- `http://100.69.31.119:3001`
- `http://192.168.1.138:3000` (plain LAN IP, same Wi-Fi)

**Confirmed NOT the problem (ruled out this session):**
- Server binding — `node` listens on `*:3000` (all interfaces, IPv6), not just loopback.
- Local reachability — `curl` from the iMac itself to both its own LAN IP and Tailscale IP returned `HTTP 200` on both.
- macOS Application Firewall — explicitly has `node` set to "Allow incoming connections" (checked via `socketfilterfw --listapps`).

So the block is somewhere in the path between the two devices, not the app or the obvious firewall rule. Untried: whether other apps/ports reach the iMac from the Air right now at all (would confirm if this is Lore-specific or a general connectivity issue), and deeper network debugging (e.g. `tcpdump` on the iMac while attempting the connection from the Air, or checking a stricter firewall mode / pf rules beyond the per-app Application Firewall).

**Workaround in place:** do this kind of testing directly on the iMac (open the browser there) rather than through the Air or through claude-in-chrome cross-device. Revisit the actual cross-device fix only if remote access becomes a recurring need — not blocking anything right now.

**Also worth knowing when picking back up:** the frontend on this iMac is currently running as a **production build** (`npm run start`, port 3000) rather than `npm run dev` — swapped earlier this session as a workaround for a browser-automation tooling issue unrelated to the app itself. Switch back to `npm run dev` if doing more frontend editing; leave as-is if just continuing the Railway deploy.
