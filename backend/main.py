from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes.escalate import router as escalate_router
from api.routes.query import router as query_router
from api.routes.scenarios import router as scenarios_router
from api.routes.translate import router as translate_router
from config import settings

API_DESCRIPTION = """
RAG-powered IT support companion for early-career 1st-line engineers — Windows + Microsoft 365 (Phase 1).

Answers are grounded in 25 knowledge base articles, all currently **unverified** (not yet tested on a real
Windows device), so every matched answer carries a caution note.

No authentication. The Claude-backed endpoints (Troubleshoot, Escalate, Translate) spend API credits on every call,
so they are rate-limited per client IP and globally per day; over the limit they return **429** with `Retry-After`.

Errors always return `{"error": "message", "code": "ERROR_CODE"}`.

Frontend: https://lore-it.netlify.app
"""

app = FastAPI(
    title="Lore-IT API",
    version="0.1.0",
    summary="A cache empties. Lore accumulates.",
    description=API_DESCRIPTION,
    openapi_tags=[
        {"name": "Troubleshoot", "description": "Ticket summary in, structured steps and sources out."},
        {"name": "Escalate", "description": "Complexity score, recommendation and a copy-paste escalation note."},
        {"name": "Translate", "description": "Technical explanation in, plain-English user message out."},
        {"name": "Scenarios", "description": "The 25 knowledge base walkthroughs, served straight from ChromaDB."},
        {"name": "Health", "description": "Liveness check."},
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(query_router)
app.include_router(escalate_router)
app.include_router(translate_router)
app.include_router(scenarios_router)


# CLAUDE.md "Key conventions": all errors return {"error": ..., "code": ...}.
# FastAPI's default HTTPException/validation error bodies use "detail" —
# reshape both here so every route gets the documented contract for free.
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "code": f"HTTP_{exc.status_code}"},
        headers=getattr(exc, "headers", None),  # keep e.g. Retry-After on 429s
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request", "code": "VALIDATION_ERROR"},
    )


@app.get("/health", tags=["Health"], summary="Liveness check")
def health() -> dict:
    return {"status": "ok"}
