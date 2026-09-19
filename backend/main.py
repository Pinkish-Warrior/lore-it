from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes.escalate import router as escalate_router
from api.routes.query import router as query_router
from api.routes.scenarios import router as scenarios_router
from api.routes.translate import router as translate_router
from config import settings

app = FastAPI(title="Lore API")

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
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request", "code": "VALIDATION_ERROR"},
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
