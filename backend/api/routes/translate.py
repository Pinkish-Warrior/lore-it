from fastapi import APIRouter, HTTPException

from api.models import TranslateRequest, TranslateResponse
from rag.pipeline import translate_text

router = APIRouter()


@router.post("/api/translate", response_model=TranslateResponse)
def translate(request: TranslateRequest) -> TranslateResponse:
    try:
        result = translate_text(request.technical_text, request.tone)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Translation failed: {exc}") from exc

    return TranslateResponse(**result)
