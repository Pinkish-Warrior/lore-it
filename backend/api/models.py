from typing import Literal

from pydantic import BaseModel


class QueryRequest(BaseModel):
    query: str
    platform: Literal["windows"] = "windows"


class SourceArticle(BaseModel):
    article_id: str
    title: str
    score: float
    verification_status: Literal["unverified", "verified", "failed"]


class QueryResponse(BaseModel):
    answer: str
    steps: list[str]
    escalate_if: list[str]
    sources: list[SourceArticle]
    confidence: Literal["high", "medium", "low"]
    note: str | None = None
