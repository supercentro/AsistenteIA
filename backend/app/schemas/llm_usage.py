"""Response of the usage dashboard (change `llm-usage-dashboard`).

Aggregates by UTC day and model only: no field can hold a record, its identifier or hour, or
anything about a person, subject or conversation. A figure that is not known is `null`, never zero.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.services.llm_usage_report import BudgetState


class UsageErrors(BaseModel):
    blocked: int
    empty: int
    timeout: int
    provider_error: int


class UsageTotals(BaseModel):
    calls: int
    failures: int
    errors: UsageErrors
    retries: int | None
    calls_without_attempts: int
    input_tokens: int | None
    output_tokens: int | None
    calls_without_tokens: int
    estimated_cost_usd: float | None
    calls_without_cost: int
    latency_avg_ms: int | None
    latency_max_ms: int | None


class UsageDay(UsageTotals):
    day: date


class UsageModelDay(UsageDay):
    model: str
    backend: Literal["gemini", "fake"]


class UsageBudget(BaseModel):
    day: date
    requests_today: int
    requests_today_uncounted: int
    daily_requests_limit: int | None
    daily_status: BudgetState
    month_start: date
    month_cost_usd: float | None
    month_calls_without_cost: int
    monthly_cost_limit_usd: float | None
    monthly_status: BudgetState


class LlmUsageResponse(BaseModel):
    first_day: date
    last_day: date
    model: str | None
    retention_days: int
    recording: bool
    models: list[str]
    fake_model_calls: int
    totals: UsageTotals
    days: list[UsageDay]
    rows: list[UsageModelDay]
    budget: UsageBudget
