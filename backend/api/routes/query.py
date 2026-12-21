from fastapi import APIRouter, Depends, HTTPException

from api.models import UPSTREAM_ERROR, VALIDATION_ERROR, QueryRequest, QueryResponse
from api.rate_limit import claude_rate_limit
from rag.pipeline import answer_query

router = APIRouter(tags=["Troubleshoot"], dependencies=[Depends(claude_rate_limit)])


@router.post(
    "/api/query",
    response_model=QueryResponse,
    summary="Troubleshoot a ticket",
    responses={**VALIDATION_ERROR, **UPSTREAM_ERROR},
)
def query(request: QueryRequest) -> QueryResponse:
    """Search the Windows/M365 knowledge base for the ticket summary and return
    steps, escalation triggers and the source articles (Claude Haiku).

    Works best with a ticket-style summary, as an engineer would write it for a
    colleague, rather than the user's own words. `confidence` is `low` when no
    article is a real match.
    """
    try:
        result = answer_query(request.query, request.platform)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RAG pipeline failed: {exc}") from exc

    return QueryResponse(**result)
