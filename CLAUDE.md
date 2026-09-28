# CLAUDE.md — Lore

> Read this file before writing any code. Every decision here was made deliberately. Do not change the tech stack, scope, or architecture without flagging it first.

---

## What this project is

**Lore** is a RAG-powered IT support companion for early-career engineers. It is not an enterprise automation tool — it is a reference and guidance tool that helps a junior IT engineer handle a ticket better *while they are doing the job*, and understand what they did afterward.

The name matters: a cache empties. Lore accumulates.

### Who it is for (Phase 1)

Two specific users — no one else:

1. **Brand new 1st-line support engineer** (0–6 months in role). They have a ticket queue, a user waiting, and no idea where to look. They need a structured answer fast, and they need to know when to stop and escalate.
2. **Bootcamp student / career switcher** (pre-role, self-studying IT support). They want to learn the most common real scenarios before they face them live.

**Not for:** experienced 2nd/3rd line engineers, team leads, or enterprise IT teams. Those are Phase 3+.

---

## Phase 1 scope — build only this

Phase 1 is Windows + M365 only. Four features. No authentication. No KB article generation. No macOS. No Linux.

### Features in Phase 1

| Feature | Description |
|---|---|
| RAG Troubleshooting Assistant | Plain-English query → retrieves from Windows KB → returns structured answer with steps |
| Escalation Decision Guide | Describe a ticket → get complexity score, escalation recommendation, pre-filled escalation note |
| Plain Language Translator | Paste technical explanation → get user-facing plain English version |
| Scenario Walkthroughs | 25 structured Windows/M365 scenario guides, each with triage steps + escalation triggers |

### Explicitly NOT in Phase 1

- No user login or authentication (open tool — anyone can use it)
- No KB article auto-generation from tickets (needs real usage data first — Phase 2)
- No macOS or Linux content
- No ticket history saved per user
- No content gap detection
- No ticket simulation / practice mode
- No Cloudflare Vectorize (ChromaDB only for Phase 1)
- No ServiceNow / Jira integrations

---

## Tech stack — locked in

### Backend
```
Python 3.12
FastAPI
Pydantic v2
Uvicorn
```

### RAG Pipeline
```
ChromaDB          — local vector store (Phase 1)
LangChain         — RAG orchestration
sentence-transformers — embedding model: all-MiniLM-L6-v2
```

### LLM
```
Anthropic Claude API   — claude-haiku-4-5-20251001 for speed/cost
                         claude-sonnet-5 for escalation (more reasoning)
```
> **Updated 2026-09-19:** the original `claude-3-5-haiku-20241022` / `claude-3-5-sonnet-20241022` pins are retired (404 `not_found_error` on this key's workspace). Swapped to current equivalents in the same speed/cost vs. reasoning roles.

### Frontend
```
Next.js 14 (App Router)
React 18
Tailwind CSS
TypeScript
```

### Deployment
```
Railway     — backend (FastAPI)
Netlify     — frontend (Next.js)
```

> **Updated 2026-09-20:** backend containerization is **Railway's Nixpacks auto-build**, not a committed `Dockerfile` — none was ever actually written despite earlier planning docs implying one existed. Nixpacks builds straight from `requirements.txt`; the start command lives in `backend/Procfile`:
> ```
> web: python kb/seed.py && uvicorn main:app --host 0.0.0.0 --port $PORT
> ```
> **ChromaDB persistence: re-seed on every startup, not a persistent volume.** `chroma_data/` is gitignored and the container filesystem is ephemeral, so `kb/seed.py` re-runs on every deploy/restart before `uvicorn` starts. Chosen for simplicity within a time-boxed deploy — 25 articles re-embed in roughly a minute, which is an acceptable startup cost for Phase 1's traffic. A Railway persistent volume (seed once, mount `chroma_data/` across restarts) is the natural upgrade if startup time or embedding-cost-per-restart becomes a real problem — not done because it adds real setup/debugging time for a benefit Phase 1 doesn't need yet.
> One more real cost of re-seeding every restart: `sentence-transformers` also re-downloads/loads the `all-MiniLM-L6-v2` model from the Hugging Face hub each time (no build-time pre-warming step exists), compounding the same restart-latency tradeoff. Same reasoning applies — acceptable for now, first thing to fix if it becomes a real pain point.
>
> If revisiting this: a `Dockerfile` matching the originally planned stack is still a reasonable thing to add later (more control over the exact build), but wasn't necessary to actually get deployed.

### Reused from whoistrs project
The FastAPI project structure, ChromaDB setup, Railway deployment config, Uvicorn startup, and Netlify `next.config.js` / `netlify.toml` are directly reusable. The primary new work is:
1. Seeding the Windows knowledge base
2. Building the four feature endpoints
3. Designing the Lore frontend

---

## Repository structure

```
lore/
├── CLAUDE.md                  ← this file
├── README.md
├── .env.example
├── .gitignore
│
├── backend/
│   ├── Procfile                ← Railway/Nixpacks start command (no Dockerfile — see Deployment section)
│   ├── requirements.txt
│   ├── main.py                ← FastAPI app entry point
│   ├── config.py              ← env vars, settings
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── query.py       ← POST /api/query
│   │   │   ├── escalate.py    ← POST /api/escalate
│   │   │   ├── translate.py   ← POST /api/translate
│   │   │   └── scenarios.py   ← GET /api/scenarios, GET /api/scenarios/{id}
│   │   └── models.py          ← Pydantic request/response models
│   │
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── pipeline.py        ← RAG retrieval logic
│   │   ├── embedder.py        ← Sentence Transformer wrapper
│   │   ├── chroma_client.py   ← ChromaDB connection + collection setup
│   │   └── prompts.py         ← All prompt templates (see section below)
│   │
│   ├── kb/
│   │   ├── articles/          ← 25 KA articles as .md or .json files
│   │   │   ├── KA-WIN-001.md
│   │   │   ├── KA-WIN-002.md
│   │   │   └── ...
│   │   └── seed.py            ← Script to ingest all articles into ChromaDB
│   │
│   └── tests/
│       ├── test_query.py
│       ├── test_escalate.py
│       └── test_translate.py
│
├── frontend/
│   ├── package.json
│   ├── next.config.js
│   ├── netlify.toml
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   │
│   └── src/
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx               ← Home — feature selector
│       │   ├── troubleshoot/
│       │   │   └── page.tsx           ← RAG query interface
│       │   ├── escalate/
│       │   │   └── page.tsx           ← Escalation guide
│       │   ├── translate/
│       │   │   └── page.tsx           ← Plain language translator
│       │   └── scenarios/
│       │       ├── page.tsx           ← Scenario list (25 cards)
│       │       └── [id]/
│       │           └── page.tsx       ← Single scenario walkthrough
│       │
│       ├── components/
│       │   ├── ui/                    ← Reusable primitives (Button, Card, Badge, etc.)
│       │   ├── FeatureCard.tsx
│       │   ├── QueryInput.tsx
│       │   ├── AnswerBlock.tsx        ← RAG response display
│       │   ├── EscalationNote.tsx     ← Pre-filled escalation output
│       │   ├── ScenarioCard.tsx
│       │   └── StepList.tsx
│       │
│       └── lib/
│           ├── api.ts                 ← API client (fetch wrappers)
│           └── types.ts               ← Shared TypeScript types
│
└── chroma_data/                       ← ChromaDB persistent storage (gitignored)
```

---

## Environment variables

### backend `.env`
```
ANTHROPIC_API_KEY=sk-ant-...
CHROMA_PATH=./chroma_data
CHROMA_COLLECTION=lore-kb-windows
ALLOWED_ORIGINS=http://localhost:3000,https://lore.netlify.app
PORT=8000
```

### frontend `.env.local`
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### `.env.example` (commit this, not `.env`)
Copy the above two blocks without values.

---

## API contracts

### `POST /api/query`
RAG troubleshooting assistant.

**Request:**
```json
{
  "query": "User says they can't log in to Microsoft 365 — password not working",
  "platform": "windows"
}
```

**Response:**
```json
{
  "answer": "...",
  "steps": ["Step 1...", "Step 2..."],
  "escalate_if": ["Account has admin role", "Repeated lockouts with no explanation"],
  "sources": [
    { "article_id": "KA-WIN-001", "title": "Password Reset via Azure AD SSPR", "score": 0.92, "verification_status": "unverified" }
  ],
  "confidence": "high"
}
```

---

### `POST /api/escalate`
Escalation decision guide.

**Request:**
```json
{
  "description": "User locked out of Azure AD, says it keeps re-locking every few minutes",
  "steps_tried": ["Unlocked in Azure AD portal", "Reset password"],
  "platform": "windows"
}
```

**Response:**
```json
{
  "complexity": "high",
  "recommendation": "escalate",
  "reason": "Repeated lockouts after reset suggest automated attack or conditional access policy conflict — requires security investigation.",
  "escalation_note": "User: jane@company.com | Issue: Account repeatedly locks within minutes of reset | Steps taken: Unlocked via Entra admin portal, password reset. Re-locked within 5 minutes. Suspected brute-force or Conditional Access conflict. Requires L2 + security review.",
  "capture_before_escalating": [
    "User's UPN (user@company.com)",
    "Time and date of first lockout",
    "Number of failed attempts in sign-in logs",
    "Any suspicious activity reported by user"
  ]
}
```

---

### `POST /api/translate`
Plain language translator.

**Request:**
```json
{
  "technical_text": "The account lockout was triggered by failed Kerberos pre-authentication attempts. The KDC returned KRB5KDC_ERR_PREAUTH_FAILED. Check the domain controller event log ID 4771.",
  "tone": "patient"
}
```
`tone` options: `"patient"` | `"firm"` | `"brief"`

**Response:**
```json
{
  "plain_text": "Your account got locked because something — or someone — tried to sign in with the wrong password too many times. It's a security feature. I've unlocked it now and reset your password. You'll need to create a new one when you sign in. If it locks again straight away, please let me know and we'll look into it further.",
  "tone_used": "patient"
}
```

---

### `GET /api/scenarios`
All 25 scenario summaries.

**Response:**
```json
{
  "scenarios": [
    {
      "id": "KA-WIN-001",
      "number": 1,
      "title": "Password Reset — Azure AD / M365 SSPR",
      "category": "Identity & Access",
      "tags": ["windows", "azure-ad", "password-reset", "high-frequency"],
      "difficulty": "beginner"
    }
  ]
}
```

---

### `GET /api/scenarios/{id}`
Full scenario walkthrough (full KA article content).

**Response:** Full KA article object — all fields from the KA template (title, symptoms, environment, root_cause, resolution_steps, workaround, escalate_if, plain_language, tags).

---

## RAG pipeline specification

### Embedding model
```
model: all-MiniLM-L6-v2   (sentence-transformers)
dimensions: 384
```
Fast, good semantic quality, runs locally without a GPU. Do not swap this without updating the ChromaDB collection schema.

### ChromaDB collection
```
collection name: lore-kb-windows
metadata fields per document:
  - article_id: str        e.g. "KA-WIN-001"
  - platform: str          "windows" (always, Phase 1)
  - category: str          e.g. "Identity & Access"
  - difficulty: str        "beginner" | "intermediate"
  - tags: list[str]
  - title: str
```

### Chunking strategy — SUPERSEDED for Phase 1
> **Decision (2026-09-19):** Section-chunking is scrapped for Phase 1. With only 5–25 articles in the KB, splitting each article into multiple Chroma documents adds complexity (compound IDs, cross-chunk dedup at retrieval, same-article chunks competing against each other) without a retrieval benefit at this scale. It pays off once the KB reaches hundreds of articles — revisit then.
>
> **Phase 1 uses one ChromaDB document per article**, `article_id` as the document ID. See the seed script section below for the actual embedding text used (title + symptoms + root_cause + resolution + escalate_if — richer than the original one-line version, so escalation and resolution-step queries score well too).

<details>
<summary>Original (superseded) chunking table</summary>

Each KA article is chunked into sections — do NOT chunk mid-sentence or across sections.

| Section | Chunk as |
|---|---|
| title + symptoms | Single chunk (high retrieval weight) |
| root_cause | Single chunk |
| resolution_steps | Single chunk per resolution path (Path A, Path B) |
| escalate_if | Single chunk |
| plain_language | Single chunk |

</details>

Chunk overlap: 0 (sections are self-contained — overlap adds noise here).

### Retrieval config
```python
k = 4               # retrieve top 4 chunks
score_threshold = 0.35   # discard below this cosine similarity — lowered from 0.4 on 2026-09-20 after a real "black screen" query showed a genuinely relevant article (KA-WIN-023, symptoms include "screen stays black") scoring 0.377, just under the old cutoff
relative_margin = 0.15   # secondary hits must also score within 0.15 of the top hit — added 2026-09-22, halved cross-article noise at 100% recall
rerank = False      # no reranker in Phase 1 — k=4 is sufficient
filter = {"platform": "windows"}   # always filter by platform
```

### Retrieval flow
```
user query
  → embed with all-MiniLM-L6-v2
  → ChromaDB similarity search (k=4, filter: platform=windows)
  → format retrieved chunks as context
  → build prompt (see Prompt Templates below)
  → send to Claude API
  → parse structured response
  → return to frontend
```

---

## Prompt templates

All prompts live in `backend/rag/prompts.py`. Do not inline prompts in route handlers.

### Feature 1 — RAG Troubleshooting (`TROUBLESHOOT_PROMPT`)

```python
TROUBLESHOOT_PROMPT = """You are Lore, a knowledge companion for early-career IT support engineers. Your job is to give structured, actionable guidance based on the knowledge base articles retrieved below.

RETRIEVED KNOWLEDGE BASE ARTICLES:
{context}

ENGINEER'S QUERY:
{query}

PLATFORM: Windows / Microsoft 365

Respond in this exact JSON structure:
{{
  "answer": "A 2-3 sentence summary of what is likely happening and the recommended approach.",
  "steps": ["Step 1 — specific action", "Step 2 — specific action", "..."],
  "escalate_if": ["Specific condition that requires escalation", "..."],
  "confidence": "high | medium | low",
  "note": "Optional: one sentence if there's an important caveat or if the query doesn't closely match any retrieved article."
}}

Rules:
- Base your answer ONLY on the retrieved articles. Do not invent steps.
- If no retrieved article closely matches the query, set confidence to "low" and note that the knowledge base may not cover this scenario yet.
- Steps must be specific and actionable — not vague ("check the settings") but exact ("Go to entra.microsoft.com → Users → find the user → click Reset password").
- Escalation triggers must be specific binary conditions, not "if you're unsure".
- Do not add conversational filler. The engineer is under time pressure.
"""
```

---

### Feature 2 — Escalation Guide (`ESCALATE_PROMPT`)

```python
ESCALATE_PROMPT = """You are Lore, a knowledge companion for early-career IT support engineers. Assess the ticket described below and produce an escalation decision with a pre-written escalation note.

TICKET DESCRIPTION:
{description}

STEPS ALREADY TRIED:
{steps_tried}

PLATFORM: Windows / Microsoft 365

Respond in this exact JSON structure:
{{
  "complexity": "low | medium | high",
  "recommendation": "resolve" | "escalate" | "escalate-urgent",
  "reason": "One sentence explaining why this complexity level and recommendation.",
  "escalation_note": "Pre-written escalation note ready to paste into the ticket system. Include: user/device identifier if mentioned, issue description, steps already taken, current state, and why it needs L2.",
  "capture_before_escalating": ["Specific thing to capture", "..."]
}}

Complexity guide:
- low: Standard reset, known fix, engineer has the access to do it
- medium: Requires admin access the engineer may not have, or the fix involves risk to other users/systems
- high: Security risk, admin accounts, repeated anomalous behaviour, data loss risk, no clear resolution path

Rules:
- If steps_tried is empty, still assess complexity but note the engineer should attempt standard resolution first.
- The escalation note must be copy-paste ready — write it in third person as if the L1 engineer wrote it.
- capture_before_escalating should be specific fields (user UPN, event log ID, error message text) not vague ("gather information").
"""
```

---

### Feature 3 — Plain Language Translator (`TRANSLATE_PROMPT`)

```python
TRANSLATE_PROMPT = """You are Lore, a knowledge companion for early-career IT support engineers. Rewrite the technical explanation below into plain English for the end user.

TECHNICAL EXPLANATION:
{technical_text}

TONE: {tone}
- patient: warm, reassuring, explains what happened briefly, tells them what to do and what to expect
- firm: clear and direct, minimal explanation, focus on what they need to do
- brief: one or two sentences maximum, action only

Respond in this exact JSON structure:
{{
  "plain_text": "The rewritten user-facing message.",
  "tone_used": "{tone}"
}}

Rules:
- No IT jargon in the output (no "KDC", "Kerberos", "SSPR", "GPO", "DNS", "DHCP" etc.) unless the user would already know the term.
- Do not make the user feel stupid or imply they caused the problem (unless they clearly did, in which case be matter-of-fact, not accusatory).
- Do not promise a specific fix time unless you have been given one.
- Keep it under 80 words for patient/firm, under 25 words for brief.
"""
```

---

### Feature 4 — Scenarios (no LLM call)
Scenario walkthroughs are served directly from the knowledge base articles — they are structured content, not generated responses. The `/api/scenarios/{id}` endpoint reads the KA article from ChromaDB metadata and returns the structured fields. No Claude API call needed.

---

## Knowledge base — KA article format

Each article in `backend/kb/articles/` is a JSON file following this schema:

### Verification status — added 2026-09-19
Every article carries `verification_status`, a whole-article field (not per resolution-path):

| Value | Meaning |
|---|---|
| `"unverified"` | Default for a newly written article. Content is a sketch — not yet walked through on a real Windows/M365 environment. |
| `"verified"` | Someone has actually followed the resolution steps against a real Windows 10/11 + Azure AD setup and confirmed they work. |
| `"failed"` | Verification was attempted and something in the article was wrong (bad step, wrong menu path, outdated UI, etc.) — needs a rewrite, not just a re-test. |

Rules:
- New articles are always seeded as `"unverified"` — do not mark `"verified"` without having actually tested it.
- `seed.py` ingests articles regardless of status (all 3 states are seeded — see the seed script section). `/api/query` still returns results from unverified/failed articles, but the response's `note` field and each entry in `sources` carry the status so the engineer sees a caution rather than mistaking a sketch for confirmed guidance.
- When you get access to a Windows device and confirm an article, flip its `verification_status` to `"verified"` and re-run `python backend/kb/seed.py` to re-upsert the updated metadata.

```json
{
  "article_id": "KA-WIN-001",
  "number": 1,
  "platform": "windows",
  "category": "Identity & Access",
  "difficulty": "beginner",
  "verification_status": "unverified",
  "title": "User cannot log in — password reset via Azure AD / M365 SSPR",
  "symptoms": [
    "I can't log in to my computer / email / Microsoft 365",
    "It says my password is wrong but I haven't changed it",
    "My account is locked",
    "Account says blocked"
  ],
  "environment": {
    "os": "Windows 10 / Windows 11",
    "identity": "Azure Active Directory (cloud-only or hybrid)",
    "apps": ["Microsoft 365", "Teams", "Outlook", "SharePoint"],
    "user_type": "Standard end user (not admin)"
  },
  "root_cause": "One of three things: account lockout from failed attempts, expired password, or forgotten password. On hybrid Azure AD + on-premises AD, a reset may take 2–5 minutes to sync to the Windows device.",
  "resolution": [
    {
      "path": "A — User uses Self-Service Password Reset (SSPR)",
      "steps": [
        "Direct user to aka.ms/sspr or the Forgot my password link on the M365 login screen.",
        "User enters their username and CAPTCHA, selects verification method (SMS or email code).",
        "User enters the code and creates a new password.",
        "Ask user to sign into office.com first to confirm the reset worked before testing Windows login on a hybrid device.",
        "Confirm resolution. Log as Resolved — Password Reset / SSPR."
      ]
    },
    {
      "path": "B — Engineer resets via Azure AD admin portal",
      "steps": [
        "Go to entra.microsoft.com → Users → find the user by name or email.",
        "Check account status. If Blocked — click Unblock sign-in first.",
        "Click Reset password → generate temporary password → set Require password change on next sign-in to ON.",
        "Communicate temp password verbally or via approved secure channel. Do NOT send in Teams or email.",
        "Confirm user has set new password before closing ticket."
      ]
    }
  ],
  "workaround": "User can access M365 apps via browser (office.com) using the new password while waiting for the hybrid AD sync to complete (~5 minutes).",
  "escalate_if": [
    "The account has any admin role (Global Admin, Privileged Role Admin, etc.) — do not reset",
    "Account shows repeated lockouts in a short time with no user explanation — possible brute-force attack",
    "SSPR is failing even though user says they registered — possible licensing or policy issue",
    "After reset, user reports suspicious activity (emails sent they didn't send, unfamiliar sign-in locations)",
    "You do not have the Azure AD Password Administrator role"
  ],
  "capture_before_escalating": [
    "User's display name and UPN (user@company.com)",
    "Time and date of first lockout",
    "Number of failed attempts in sign-in logs (if accessible)",
    "Whether user reports any suspicious activity",
    "Steps already taken"
  ],
  "plain_language": "Your account got locked because of too many failed login attempts — it's a security feature that stops someone from guessing your password. I've reset your password and you'll be asked to create a new one when you sign in. For security, I'll read you the temporary password now rather than sending it in a message. Once you've set your new password on the website, give it about five minutes before your computer catches up — in the meantime you can access your email and files from any browser.",
  "tags": ["windows", "azure-ad", "password-reset", "identity-access", "account-lockout", "sspr", "m365", "entra-id", "hybrid-ad", "phase1", "high-frequency"]
}
```

All 25 articles follow this exact schema. The seed script reads every `.json` file in `backend/kb/articles/` and upserts it into ChromaDB.

---

## The 25 Phase 1 scenarios

| ID | # | Title | Category |
|---|---|---|---|
| KA-WIN-001 | 1 | Password Reset — Azure AD / M365 SSPR | Identity & Access |
| KA-WIN-002 | 2 | Microsoft Teams — no audio / calls dropping | Software & Apps |
| KA-WIN-003 | 3 | Outlook not sending or receiving emails | Software & Apps |
| KA-WIN-004 | 4 | OneDrive not syncing / files missing | Software & Apps |
| KA-WIN-005 | 5 | Microsoft 365 licence says expired | Software & Apps |
| KA-WIN-006 | 6 | Application won't launch or keeps crashing | Software & Apps |
| KA-WIN-007 | 7 | Printer not found / can't print | Software & Apps |
| KA-WIN-008 | 8 | Slow PC performance | Software & Apps |
| KA-WIN-009 | 9 | Account locked out (Active Directory) | Identity & Access |
| KA-WIN-010 | 10 | MFA lost or new phone — re-enrol authenticator | Identity & Access |
| KA-WIN-011 | 11 | New user account provisioning | Identity & Access |
| KA-WIN-012 | 12 | Access permission request — SharePoint / shared drive | Identity & Access |
| KA-WIN-013 | 13 | Conditional Access Policy blocking sign-in | Identity & Access |
| KA-WIN-014 | 14 | New starter laptop setup — Windows 11 + Intune enrolment | Onboarding & Offboarding |
| KA-WIN-015 | 15 | User offboarding — disable account, data handover | Onboarding & Offboarding |
| KA-WIN-016 | 16 | Existing device re-imaging / factory reset | Onboarding & Offboarding |
| KA-WIN-017 | 17 | Software installation request | Onboarding & Offboarding |
| KA-WIN-018 | 18 | VPN won't connect or keeps dropping | Networking & Connectivity |
| KA-WIN-019 | 19 | No network / internet connection | Networking & Connectivity |
| KA-WIN-020 | 20 | Wi-Fi connected but no internet — DNS / proxy | Networking & Connectivity |
| KA-WIN-021 | 21 | Can't reach shared network drive / mapped drive | Networking & Connectivity |
| KA-WIN-022 | 22 | Second monitor not detected | Hardware & Security |
| KA-WIN-023 | 23 | Laptop won't turn on / power issue | Hardware & Security |
| KA-WIN-024 | 24 | BitLocker recovery key request | Hardware & Security |
| KA-WIN-025 | 25 | Suspected phishing / malicious email reported | Hardware & Security |

All 25 articles are written and seeded, and all are `"unverified"` — none has been tested on a real Windows/M365 setup yet. New articles follow the exact same JSON schema as KA-WIN-001. The KA article writing guide and template are in `docs/ka-template.html`.

---

## Knowledge base seed script — `backend/kb/seed.py`

The seed script runs once to populate ChromaDB (and re-runs whenever articles are updated).

```
python backend/kb/seed.py
```

It should:
1. Connect to ChromaDB at `CHROMA_PATH`
2. Get or create collection `lore-kb-windows`
3. For each `.json` file in `backend/kb/articles/`:
   a. Load the article
   b. Build the text to embed — **updated 2026-09-19**: the original `title + symptoms + root_cause` was too thin (a query about escalation or a specific resolution step wouldn't score well against it). Use the richer version instead:
      ```python
      embedding_text = f"""
      {article['title']}
      Symptoms: {' | '.join(article['symptoms'])}
      Root cause: {article['root_cause']}
      Resolution: {' | '.join(step for path in article['resolution'] for step in path['steps'])}
      Escalate if: {' | '.join(article['escalate_if'])}
      """.strip()
      ```
      (`resolution` is a list of `{"path": ..., "steps": [...]}` objects per the KA schema, not a dict — the flattening above iterates the list.)
   c. Embed using `all-MiniLM-L6-v2`
   d. Upsert with `article_id` as the document ID and all top-level fields as metadata
4. Print a count of articles ingested

---

## Frontend — key design decisions

- **No login screen.** The app opens directly to the feature selector. No auth headers, no JWT, no session.
- **Platform selector is hardcoded to Windows in Phase 1.** The UI shows "Windows" as the active platform. Do not build a platform switcher yet — macOS and Linux slots are Phase 3. Leave the switcher in the UI as disabled chips (visual placeholder only).
- **Dark mode support.** Use Tailwind's `dark:` classes. System preference drives it — no manual toggle in Phase 1.
- **Mobile-responsive.** Single-column layout on mobile. The tool will be used on a second monitor or phone while the engineer is on the primary screen with the ticket.
- **No state management library.** React `useState` and `useEffect` are sufficient for Phase 1. Do not reach for Redux or Zustand.
- **API calls use native `fetch`.** No Axios. Define wrappers in `src/lib/api.ts`.

### Colour palette (Tailwind)
```
Primary: blue-600 (#2563EB) — matches Lore brand
Accent green: emerald-500 (#10B981) — success / verified
Warning: amber-600 (#D97706)
Danger: red-600 (#DC2626)
Windows accent: sky-600 (#0284C7)
Surface (light): white / gray-50
Surface (dark): gray-900 / gray-800
```

---

## Running locally

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # fill in ANTHROPIC_API_KEY
python kb/seed.py             # seed ChromaDB (run once)
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env.local    # set NEXT_PUBLIC_API_URL
npm run dev                   # runs on localhost:3000
```

---

## Key conventions

- Python files: `snake_case`. TypeScript files: `PascalCase` for components, `camelCase` for utils.
- All API responses are JSON. All errors return `{ "error": "message", "code": "ERROR_CODE" }`.
- Prompts are never hardcoded in route handlers — always imported from `backend/rag/prompts.py`.
- ChromaDB is accessed only through `backend/rag/chroma_client.py` — never import `chromadb` directly in routes.
- KB articles are the source of truth for scenario content — do not duplicate article content in the frontend.
- Every new KA article must pass the quality checklist in `docs/ka-template.html` before being added to `backend/kb/articles/`.

---

## What to build first — suggested order

1. `backend/` — FastAPI skeleton + health check (`GET /health`)
2. `backend/rag/chroma_client.py` — ChromaDB connection
3. `backend/rag/embedder.py` — Sentence Transformer wrapper
4. `backend/kb/seed.py` — ingestion script
5. Write KA-WIN-001 JSON (already drafted — see above)
6. `backend/api/routes/query.py` — RAG troubleshoot endpoint (validates the full pipeline)
7. `frontend/` — Next.js skeleton + home page
8. `frontend/src/app/troubleshoot/` — wire up to `/api/query`
9. Validate the full loop: query → retrieve → Claude response → frontend display
10. Then build escalate, translate, scenarios in order

Do not build the frontend before the RAG pipeline returns correct responses. Step 9 — the full loop — is the Phase 1 validation milestone.

---

*Last updated: September 2026. Corresponds to Lore MVP Blueprint v2 and KA Template v1.*
