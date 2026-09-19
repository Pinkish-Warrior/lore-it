from fastapi import APIRouter, HTTPException

from api.models import ScenarioDetail, ScenarioListResponse
from rag.scenarios import get_scenario, list_scenarios

router = APIRouter()


@router.get("/api/scenarios", response_model=ScenarioListResponse)
def scenarios() -> ScenarioListResponse:
    return ScenarioListResponse(scenarios=list_scenarios())


@router.get("/api/scenarios/{article_id}", response_model=ScenarioDetail)
def scenario(article_id: str) -> ScenarioDetail:
    result = get_scenario(article_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Scenario '{article_id}' not found")

    return ScenarioDetail(**result)
