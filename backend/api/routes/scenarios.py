from fastapi import APIRouter, HTTPException

from api.models import NOT_FOUND, VALIDATION_ERROR, ScenarioDetail, ScenarioListResponse
from rag.scenarios import get_scenario, list_scenarios

router = APIRouter(tags=["Scenarios"])


@router.get("/api/scenarios", response_model=ScenarioListResponse, summary="List all scenarios")
def scenarios() -> ScenarioListResponse:
    """Summaries of the 25 Windows/M365 knowledge base articles. No LLM call."""
    return ScenarioListResponse(scenarios=list_scenarios())


@router.get(
    "/api/scenarios/{article_id}",
    response_model=ScenarioDetail,
    summary="Get one scenario walkthrough",
    responses={**NOT_FOUND, **VALIDATION_ERROR},
)
def scenario(article_id: str) -> ScenarioDetail:
    """The full knowledge base article, e.g. `KA-WIN-001`. No LLM call."""
    result = get_scenario(article_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Scenario '{article_id}' not found")

    return ScenarioDetail(**result)
