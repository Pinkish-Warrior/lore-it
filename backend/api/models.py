from typing import Literal

from pydantic import BaseModel, ConfigDict


# CLAUDE.md "Key conventions": every error body has this shape (see main.py's handlers).
class ErrorResponse(BaseModel):
    error: str
    code: str


# Route `responses=` entries so /docs shows the real error shape (FastAPI's
# default 422 schema documents {"detail": ...}, which main.py replaces).
VALIDATION_ERROR = {422: {"model": ErrorResponse, "description": "Invalid request body (`VALIDATION_ERROR`)"}}
UPSTREAM_ERROR = {502: {"model": ErrorResponse, "description": "Retrieval or the Claude call failed (`HTTP_502`)"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "No article with that ID (`HTTP_404`)"}}


# Request examples below pre-fill Swagger UI's "Try it out" (/docs) — keep them in
# sync with CLAUDE.md's API contracts.
class QueryRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"query": "User says they can't log in to Microsoft 365 — password not working", "platform": "windows"}
            ]
        }
    )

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
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "description": "User locked out of Azure AD, says it keeps re-locking every few minutes",
                    "steps_tried": ["Unlocked in Azure AD portal", "Reset password"],
                    "platform": "windows",
                }
            ]
        }
    )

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
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "technical_text": (
                        "The account lockout was triggered by failed Kerberos pre-authentication attempts. "
                        "The KDC returned KRB5KDC_ERR_PREAUTH_FAILED. Check the domain controller event log ID 4771."
                    ),
                    "tone": "patient",
                }
            ]
        }
    )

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
