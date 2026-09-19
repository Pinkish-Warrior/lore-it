from fastapi import APIRouter, HTTPException

from api.models import QueryRequest, QueryResponse
from rag.pipeline import answer_query

router = APIRouter()


@router.post("/api/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    try:
        result = answer_query(request.query, request.platform)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RAG pipeline failed: {exc}") from exc

    return QueryResponse(**result)
