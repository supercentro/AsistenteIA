"""Stored quality results and their responses (change `ai-quality-dashboard`).

The stored shape is `quality-results/1`: figures and what produced them, never a text of a case.
Unknown fields are refused, so a file that carried one would not be served.
"""

import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

Engine = Literal["ragas", "deepeval"]
RunId = Annotated[str, Field(pattern=r"^[0-9a-f]{16}$")]
ShortText = Annotated[str, Field(max_length=300)]
Name = Annotated[str, Field(min_length=1, max_length=120)]
Score = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
Count = Annotated[int, Field(ge=0)]
SettingValue = str | int | float | bool | list[str]
# How the errors of a case were classified: an empty list means "none found" only when recorded.
Classification = Literal["recorded", "not_classified", "not_performed"]


def _real_date(value: str) -> str:
    """The pattern alone admits days that do not exist."""
    datetime.date.fromisoformat(value)
    return value


class _Stored(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class VersionedDigest(_Stored):
    version: Name
    digest: Name


class JudgeTokens(_Stored):
    input: Count
    output: Count


class MetricAggregate(_Stored):
    mean: Score | None
    scored: Count
    total: Count


class StoredMetric(_Stored):
    metric: Name
    score: Score | None
    not_scored_reason: ShortText | None


class StoredCase(_Stored):
    case_id: Name
    kind: Name
    metrics: list[StoredMetric]
    error_types: list[Name]
    abstention: bool


class StoredResult(_Stored):
    schema_version: Literal["quality-results/1"]
    run_id: RunId
    date: Annotated[str, Field(pattern=r"^\d{4}-\d{2}-\d{2}$"), AfterValidator(_real_date)]
    revision: Name
    engine: Engine
    engine_version: Name
    judge_model: Name
    generator_model: Name
    endpoint: Name
    trial_passed: bool | None
    golden_set: VersionedDigest
    references: VersionedDigest
    metric_settings: dict[str, SettingValue]
    requests: Count
    judge_tokens: JudgeTokens
    cases: Annotated[list[StoredCase], Field(max_length=2000)]
    aggregates: dict[str, MetricAggregate]


class Controls(_Stored):
    detected: Count
    total: Count


class LabelAgreement(_Stored):
    agreed: Count
    total: Count
    labels_origin: Literal["ai_assisted", "human"]


class Presentation(_Stored):
    """Facts of a run that the results format does not carry."""

    retries: Count | None = None
    not_classified: list[Name] | None = None
    decision: Literal["go_limited"] | None = None
    controls: Controls | None = None
    label_agreement: LabelAgreement | None = None


class ManifestRun(_Stored):
    file: Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]*\.json$")]
    baseline: bool
    presentation: Presentation


class Manifest(_Stored):
    # Each entry is validated on its own, so one bad entry does not hide the others.
    runs: list[object]
    noise: dict[str, Score]


class RunSummary(BaseModel):
    run_id: str
    date: datetime.date
    revision: str
    engine: Engine
    engine_version: str
    judge_model: str
    generator_model: str
    endpoint: str
    trial_passed: bool | None
    golden_set: VersionedDigest
    references: VersionedDigest
    series: str  # opaque: two runs share it exactly when they are comparable
    is_baseline: bool
    decision: Literal["go_limited"] | None
    requests: int
    judge_tokens: JudgeTokens
    retries: int | None
    generation_latency_ms: int | None
    controls: Controls | None
    label_agreement: LabelAgreement | None
    aggregates: dict[str, MetricAggregate]
    case_count: int
    answered_count: int
    abstention_count: int
    not_scored_count: int


class RunList(BaseModel):
    runs: list[RunSummary]
    unreadable_count: int


class CaseMetric(BaseModel):
    metric: str
    score: float | None
    not_scored_reason: str | None
    withheld: Literal["abstention"] | None


class CaseResult(BaseModel):
    case_id: str
    kind: str
    abstention: bool
    error_types: list[str]
    classification: Classification
    metrics: list[CaseMetric]


class RunDetail(RunSummary):
    metric_settings: dict[str, SettingValue]
    cases: list[CaseResult]


class MetricComparison(BaseModel):
    metric: str
    baseline_mean: float | None
    run_mean: float | None
    noise: float
    baseline_scored: int
    baseline_total: int
    run_scored: int | None
    run_total: int | None
    same_cases: bool  # the answered cases with a score are the same on both sides


class CaseChange(BaseModel):
    """A case to review: it moved more than the declared noise, or it is no longer scored."""

    case_id: str
    metric: str
    before: float
    after: float | None


class RunComparison(BaseModel):
    baseline_run_id: str
    run_id: str
    incompatible: list[str]
    metrics: list[MetricComparison]
    changes: list[CaseChange]
