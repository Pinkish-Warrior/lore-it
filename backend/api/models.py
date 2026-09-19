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


class EscalateRequest(BaseModel):
    description: str
    steps_tried: list[str] = []
    platform: Literal["windows"] = "windows"


class EscalateResponse(BaseModel):
    complexity: Literal["low", "medium", "high"]
    recommendation: Literal["resolve", "escalate", "escalate-urgent"]
    reason: str
    escalation_note: str
    capture_before_escalating: list[str]


class TranslateRequest(BaseModel):
    technical_text: str
    tone: Literal["patient", "firm", "brief"] = "patient"


class TranslateResponse(BaseModel):
    plain_text: str
    tone_used: Literal["patient", "firm", "brief"]


class ScenarioSummary(BaseModel):
    id: str
    number: int
    title: str
    category: str
    tags: list[str]
    difficulty: Literal["beginner", "intermediate"]


class ScenarioListResponse(BaseModel):
    scenarios: list[ScenarioSummary]


class ResolutionPath(BaseModel):
    path: str
    steps: list[str]


class ScenarioEnvironment(BaseModel):
    os: str
    identity: str
    apps: list[str]
    user_type: str


class ScenarioDetail(BaseModel):
    article_id: str
    number: int
    platform: Literal["windows"]
    category: str
    difficulty: Literal["beginner", "intermediate"]
    verification_status: Literal["unverified", "verified", "failed"]
    title: str
    symptoms: list[str]
    environment: ScenarioEnvironment
    root_cause: str
    resolution: list[ResolutionPath]
    workaround: str
    escalate_if: list[str]
    capture_before_escalating: list[str]
    plain_language: str
    tags: list[str]
