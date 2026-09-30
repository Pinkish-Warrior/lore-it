from fastapi import APIRouter, HTTPException

from api.models import UPSTREAM_ERROR, VALIDATION_ERROR, EscalateRequest, EscalateResponse
from rag.pipeline import escalate_ticket

router = APIRouter(tags=["Escalate"])


@router.post(
    "/api/escalate",
    response_model=EscalateResponse,
    summary="Assess a ticket for escalation",
    responses={**VALIDATION_ERROR, **UPSTREAM_ERROR},
)
def escalate(request: EscalateRequest) -> EscalateResponse:
    """Score the ticket's complexity, recommend resolve or escalate, and write a
    copy-paste escalation note plus what to capture first (Claude Sonnet).
    """
    try:
        result = escalate_ticket(request.description, request.steps_tried)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Escalation assessment failed: {exc}") from exc

    return EscalateResponse(**result)
