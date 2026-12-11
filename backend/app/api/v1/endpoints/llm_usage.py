"""Aggregated figures of the language model usage, for an `admin` (change `llm-usage-dashboard`).

Switched off unless `LLM_USAGE_DASHBOARD_ENABLED` is on. Students, teachers and anonymous callers
are refused before the setting is looked at.
"""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import AfterValidator

from app.api.deps import get_usage_dashboard_service, require_usage_dashboard
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.llm_usage import LlmUsageResponse
from app.schemas.validators import ensure_no_control_characters
from app.services.llm_usage_dashboard import UsageDashboardService

router = APIRouter(prefix="/admin", tags=["Administration"])

Admin = Annotated[User, Depends(require_usage_dashboard)]
Service = Annotated[UsageDashboardService, Depends(get_usage_dashboard_service)]
FirstDay = Annotated[date | None, Query(alias="from")]
LastDay = Annotated[date | None, Query(alias="to")]
Model = Annotated[
    str | None,
    Query(min_length=1, max_length=100),
    AfterValidator(lambda value: None if value is None else ensure_no_control_characters(value)),
]


def _error(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


_ERRORS: dict[int | str, dict[str, Any]] = {
    401: _error("Missing or invalid token"),
    403: _error("Authenticated but not an administrator"),
    404: _error("The usage figures are off"),
    422: _error("Invalid filter"),
    500: _error("Unexpected error"),
    503: _error("Database unavailable"),
}


@router.get(
    "/llm-usage",
    response_model=LlmUsageResponse,
    responses=_ERRORS,
    summary="Aggregated language model usage (administrator)",
)
def get_llm_usage(
    admin: Admin,
    service: Service,
    first: FirstDay = None,
    last: LastDay = None,
    model: Model = None,
) -> LlmUsageResponse:
    return service.get(first, last, model)
