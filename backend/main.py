from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
