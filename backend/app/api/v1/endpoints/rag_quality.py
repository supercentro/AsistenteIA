"""Stored quality results of the RAG, for an `admin` (change `ai-quality-dashboard`).

Read only and switched off unless `AI_QUALITY_DASHBOARD_ENABLED` is on. Nothing here calls a model
or reads the database beyond the account of the caller.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import get_rag_quality_service, require_ai_quality_dashboard
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.rag_quality import Engine, RunComparison, RunDetail, RunList
from app.services.rag_quality_service import RagQualityService

router = APIRouter(prefix="/admin/rag-quality", tags=["Administration"])

_ID = r"^[0-9a-f]{16}$"
Admin = Annotated[User, Depends(require_ai_quality_dashboard)]
Service = Annotated[RagQualityService, Depends(get_rag_quality_service)]
RunIdPath = Annotated[str, Path(pattern=_ID)]
RunIdQuery = Annotated[str, Query(pattern=_ID)]


def _error(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


_ERRORS: dict[int | str, dict[str, Any]] = {
    401: _error("Missing or invalid token"),
    403: _error("Authenticated but not an administrator"),
    404: _error("The quality results are off or the run does not exist"),
    422: _error("Invalid identifier or filter"),
    500: _error("Unexpected error"),
    503: _error("Database unavailable"),
}


@router.get(
    "/runs",
    response_model=RunList,
    responses=_ERRORS,
    summary="Stored evaluation runs (administrator)",
)
def list_quality_runs(admin: Admin, service: Service, engine: Engine | None = None) -> RunList:
    return service.list_runs(engine)


@router.get(
    "/runs/{run_id}",
    response_model=RunDetail,
    responses=_ERRORS,
    summary="One evaluation run with its cases (administrator)",
)
def get_quality_run(admin: Admin, service: Service, run_id: RunIdPath) -> RunDetail:
    return service.get_run(run_id)


@router.get(
    "/comparison",
    response_model=RunComparison,
    responses=_ERRORS,
    summary="Comparison of two compatible evaluation runs (administrator)",
)
def compare_quality_runs(
    admin: Admin, service: Service, baseline: RunIdQuery, run: RunIdQuery
) -> RunComparison:
    return service.compare(baseline, run)
