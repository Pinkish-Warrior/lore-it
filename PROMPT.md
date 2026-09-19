Read CLAUDE.md in full before doing anything else. That file is the single source of truth for this project — architecture, API contracts, prompt templates, build order, and conventions are all defined there. Do not make assumptions that contradict it.

Project: Lore IT — a RAG-powered IT support companion for early-career engineers.

Your goal for today is to complete steps 1–5 from the build order in CLAUDE.md:

1. Scaffold the repo structure exactly as defined
2. Set up the FastAPI backend with a health check endpoint
3. Initialise ChromaDB and create the lore-kb-windows collection
4. Build the seed script (backend/kb/seed.py) and ingest the articles in kb/articles/
5. Wire up the RAG pipeline and validate it returns a coherent response to the query "user can't log in to their account"

Do not touch the frontend until step 5 passes. The RAG loop must return correct results before any UI is built.

When step 5 is working, show me the raw JSON response from POST /api/query so I can verify it before we continue.

Ask me if anything in CLAUDE.md is ambiguous before writing code, not after.