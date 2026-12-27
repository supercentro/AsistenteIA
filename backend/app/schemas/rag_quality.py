"""Stored quality results and their responses (change `ai-quality-dashboard`).

The stored shape is `quality-results/1`: figures and what produced them, never a text of a case.
Unknown fields are refused, so a file that carried one would not be served.
"""

import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator, model_validator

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
    # Says the material lacks it and then more: judged and in the means (rule `refusal-2`).
    partial_refusal: bool = False
    retried_metrics: list[Name] = []

    @model_validator(mode="after")
    def _one_class(self) -> "StoredCase":
        if self.abstention and self.partial_refusal:
            raise ValueError("an abstention is not a partial refusal")
        return self

    @field_validator("metrics")
    @classmethod
    def _one_score_each(cls, value: list[StoredMetric]) -> list[StoredMetric]:
        if len({entry.metric for entry in value}) != len(value):
            raise ValueError("a metric is repeated")
        return value


# Why a judged case is not in a run. Only the first one is behaviour of the product.
AbsenceReason = Literal["retrieved_nothing", "answer_call_failed", "not_reproduced", "not_run"]


class AbsentCase(_Stored):
    case_id: Name
    reason: AbsenceReason


class GoldenSetCases(_Stored):
    """The cases a run of one golden set is expected to judge."""

    digest: Name
    judged_case_ids: Annotated[list[Name], Field(min_length=1, max_length=2000)]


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
    absent: Annotated[list[AbsentCase], Field(max_length=2000)] = []
    # Digest of everything that produced the run; earlier runs did not record it.
    configuration: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None

    @model_validator(mode="after")
    def _absent_once_and_not_present(self) -> "StoredResult":
        names = [entry.case_id for entry in self.absent]
        if len(set(names)) != len(names) or {case.case_id for case in self.cases} & set(names):
            raise ValueError("an absence record contradicts the cases")
        return self

    @field_validator("cases")
    @classmethod
    def _one_entry_each(cls, value: list[StoredCase]) -> list[StoredCase]:
        # The last copy would win and could hide a lost answer.
        if len({case.case_id for case in value}) != len(value):
            raise ValueError("a case is repeated")
        return value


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


class Calibration(_Stored):
    """The measured noise and accepted mean drop of one metric of one comparability series."""

    series: Annotated[str, Field(pattern=r"^[0-9a-f]{12}$")]
    metric: Name
    noise: Score
    mean_drop_threshold: Score
    run_ids: list[RunId]  # the repeated measurements behind the figures

    @field_validator("run_ids")
    @classmethod
    def _repeated(cls, value: list[str]) -> list[str]:
        if len(set(value)) < 3:
            raise ValueError("a calibration needs three distinct measurement runs")
        return value


class ManifestRun(_Stored):
    file: Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]*\.json$")]
    baseline: bool
    presentation: Presentation


class Manifest(_Stored):
    # Each entry is validated on its own, so one bad entry does not hide the others.
    runs: list[object]
    calibrations: list[object]
    golden_sets: list[object] = []  # without one, its series is never `ok`


RegressionStatus = Literal[
    "reference",
    "no_reference",
    "not_comparable",
    "regression",
    "incomplete",
    "uncalibrated",
    "review",
    "ok",
]


class CaseChange(BaseModel):
    """A case to review: it moved more than the noise, or it is no longer scored."""

    case_id: str
    metric: str
    before: float
    after: float | None


class CaseScoreGap(BaseModel):
    case_id: str
    metric: str


class AssessedMetric(BaseModel):
    """Both means are over the cases answered and scored in both runs."""

    metric: str
    paired_cases: int
    reference_mean: float | None
    run_mean: float | None
    noise: float | None  # None: not calibrated
    threshold: float | None


class Assessment(BaseModel):
    """A run against the reference of its series; observed losses apart from gaps."""

    status: RegressionStatus
    reference_run_id: str | None
    calibrated: bool
    coverage_complete: bool | None  # None: nothing was compared
    incompatible: list[str]
    lost_answers: list[str]
    partial_refusals: list[str]  # the lost ones whose run answer is a partial refusal
    gained_answers: list[str]
    missing_cases: list[str]
    absent_reasons: list[AbsentCase]  # of lost and missing cases that record why
    lost_scores: list[CaseScoreGap]
    reference_missing_cases: list[str]  # held by another run of the series, not by the reference
    reference_unscored: list[CaseScoreGap]
    review_cases: list[CaseChange]
    metrics: list[AssessedMetric]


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
    assessment: Assessment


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
    partial_refusal: bool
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


class RunComparison(BaseModel):
    baseline_run_id: str
    run_id: str
    incompatible: list[str]
    metrics: list[MetricComparison]
    changes: list[CaseChange]
