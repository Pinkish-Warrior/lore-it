from fastapi import APIRouter, HTTPException

from api.models import EscalateRequest, EscalateResponse
from rag.pipeline import escalate_ticket

router = APIRouter()


@router.post("/api/escalate", response_model=EscalateResponse)
def escalate(request: EscalateRequest) -> EscalateResponse:
    try:
        result = escalate_ticket(request.description, request.steps_tried)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Escalation assessment failed: {exc}") from exc

    return EscalateResponse(**result)
