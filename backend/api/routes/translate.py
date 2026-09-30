from fastapi import APIRouter, HTTPException

from api.models import UPSTREAM_ERROR, VALIDATION_ERROR, TranslateRequest, TranslateResponse
from rag.pipeline import translate_text

router = APIRouter(tags=["Translate"])


@router.post(
    "/api/translate",
    response_model=TranslateResponse,
    summary="Rewrite a technical explanation for the end user",
    responses={**VALIDATION_ERROR, **UPSTREAM_ERROR},
)
def translate(request: TranslateRequest) -> TranslateResponse:
    """Rewrite technical text as a jargon-free message in a `patient`, `firm` or
    `brief` tone (Claude Haiku).
    """
    try:
        result = translate_text(request.technical_text, request.tone)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Translation failed: {exc}") from exc

    return TranslateResponse(**result)
