"""Scoring of stored answers by a judge. A metric that cannot be obtained is never a number."""

import math
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Protocol, cast

from tests.evaluation.judge.answers import (
    classify_refusal,
    strip_citation_markers,
    strip_source_footer,
)
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput

METRICS = ("faithfulness", "answer_relevancy", "reference_coverage")
NEEDS_REFERENCE = {"reference_coverage"}
WITHOUT_MARKERS = {"answer_relevancy", "reference_coverage"}
# How the harness treats the answer before and after the judge: part of the metric settings.
SCORING_SETTINGS = {
    "source_footer": "removed",
    "abstentions": "apart",
    "citation_markers": "removed for relevancy and coverage",
    # Both change what a figure means, so they make another comparability series.
    "abstention_rule": "refusal-2",
    "unusable_retries": 1,
}
# The most requests one metric of one case costs: what a second attempt needs to be sent.
METRIC_COST = {"faithfulness": 2, "answer_relevancy": 1, "reference_coverage": 2, "correctness": 1}
ERROR_TYPES = ("contradiction", "unsupported_addition", "omission")
ERROR_METRIC = "error_types"  # the trace entry of a classification, never a score
# (run label, case id, metric) of an outcome the run being resumed already got: a score, or None
# for an unusable result. Both are final; anything else is asked again.
Earlier = Mapping[tuple[str, str, str], float | None]
# (run label, case id) of a classification already asked: an empty list was unusable.
EarlierTypes = Mapping[tuple[str, str], list[str]]
UNUSABLE_EARLIER = "unusable result in an earlier run"
COVERAGE_NOTE = (
    "reference_coverage is reference answer coverage (Cobertura de la respuesta de referencia): "
    "the share of the claims of the approved reference found in the answer. It is not accuracy: it "
    "does not detect added or wrong statements."
)
INDICATIVE = (
    "Judged figures are indicative: a model judges, with known limits (self-preference when the "
    "judge is the generator model, few cases, one author of cases and references)."
)


@dataclass(frozen=True)
class Profile:
    """What an engine measures and how the harness treats the answer for it."""

    metrics: tuple[str, ...]
    needs_reference: frozenset[str]
    without_markers: frozenset[str]
    settings: Mapping[str, Any]
    note: str
    typed: str | None = None  # the metric whose low scores are given error types
    error_below: float = 0.0


RAGAS = Profile(
    METRICS, frozenset(NEEDS_REFERENCE), frozenset(WITHOUT_MARKERS), SCORING_SETTINGS, COVERAGE_NOTE
)


class Judge(Protocol):
    """What a scoring library is behind: one metric of one case, between 0 and 1."""

    tool: str
    tool_version: str
    model: str
    metric_settings: Mapping[str, Any]
    tokens: dict[str, int]
    label: str  # which part of a run is being scored, for the trace

    async def score(self, metric: str, case: ScoringCase) -> float: ...

    def settled(self, outcome: str) -> None:
        """What the last metric asked ended as: scored, unusable, lost or not_sent."""


class Classifier(Judge, Protocol):
    """A judge that also types the errors of a low answer, in one request."""

    async def classify(self, case: ScoringCase) -> list[str]: ...


class FakeJudge:
    """Deterministic judge for the tests; one admitted request per metric."""

    tool = "fake"
    tool_version = "0"
    model = "fake-judge"

    def __init__(
        self,
        values: Mapping[str, float] | None = None,
        fail: Mapping[tuple[str, str], Exception] | None = None,
    ) -> None:
        self.metric_settings: Mapping[str, Any] = {}
        self.tokens: dict[str, int] = {}
        self.gate: RequestGate | None = None
        self.label = ""
        self.outcomes: list[str] = []
        self._values = dict(values or {})
        self._fail = dict(fail or {})

    async def score(self, metric: str, case: ScoringCase) -> float:
        assert self.gate is not None  # noqa: S101 - test double
        await self.gate.admit()
        error = self._fail.get((case.case_id, metric))
        self.gate.record(ok=error is None)
        if error is not None:
            raise error
        return self._values.get(metric, 1.0)

    def settled(self, outcome: str) -> None:
        self.outcomes.append(outcome)


@dataclass(frozen=True)
class CaseScores:
    case_id: str
    kind: str
    scores: dict[str, float | None]
    not_scored: dict[str, str] = field(default_factory=dict)
    requests: int = 0
    abstention: bool = False
    lost_to_provider: list[str] = field(default_factory=list)
    partial_refusal: bool = False
    retried: list[str] = field(default_factory=list)  # asked twice: the first gave no score


@dataclass(frozen=True)
class ScoringReport:
    header: dict[str, Any]
    cases: list[CaseScores]
    aggregates: dict[str, dict[str, Any]]
    citation: dict[str, dict[str, Any]]
    retrieval: dict[str, dict[str, float]]
    excluded: list[dict[str, str]]
    notes: list[str]
    requests: int
    judge_tokens: dict[str, int]
    abstentions: dict[str, dict[str, Any]] = field(default_factory=dict)
    errors: dict[str, dict[str, Any]] = field(default_factory=dict)  # by case id
    note: str = COVERAGE_NOTE


def _average(cases: list[CaseScores], metric: str) -> dict[str, Any]:
    values = [v for c in cases if (v := c.scores[metric]) is not None]
    return {
        "mean": sum(values) / len(values) if values else None,
        "scored": len(values),
        "total": len(cases),
    }


async def _one(
    judge: Judge, gate: RequestGate, metric: str, case: ScoringCase, profile: Profile
) -> tuple[float | None, str, bool]:
    """The score, or why there is none, and whether that is because the output gave none."""
    if metric in profile.needs_reference and case.reference is None:
        return None, "no approved reference", False
    if metric == "answer_relevancy" and case.history and case.standalone is None:
        return None, "no approved standalone question", False
    if gate.closed is not None:
        return None, gate.closed, False
    failed, refused = gate.provider_failures, gate.refused
    error_kind = ""
    value = math.nan
    try:
        value = await judge.score(metric, case)
    except Exception as error:  # noqa: BLE001 - only the type is kept: text can echo input
        error_kind = type(error).__name__
    if not error_kind and (isinstance(value, bool) or not 0.0 <= value <= 1.0):
        error_kind = "unusable result"  # NaN is outside every range
    if not error_kind:
        judge.settled("scored")
        gate.judged(ok=True)
        return float(value), "", False
    # Whose fault it was decides whether a resumed run may ask again (design D7).
    if gate.provider_failures > failed:
        judge.settled("lost")
    elif gate.refused > refused:
        judge.settled("not_sent")
    else:
        judge.settled("unusable")
        return None, error_kind, True  # the caller decides whether this was the last attempt
    return None, gate.closed or error_kind, False


async def _types(judge: Classifier, gate: RequestGate, case: ScoringCase) -> tuple[list[str], str]:
    """The error types of one answer, or the reason why there are none. The score is not touched."""
    if gate.closed is not None:
        return [], gate.closed
    failed, refused = gate.provider_failures, gate.refused
    try:
        types = await judge.classify(case)
        reason = "" if types and set(types) <= set(ERROR_TYPES) else "unusable result"
    except Exception as error:  # noqa: BLE001 - only the type is kept: text can echo input
        types, reason = [], type(error).__name__
    if not reason:
        judge.settled("scored")
        return list(types), ""
    if gate.provider_failures > failed:
        judge.settled("lost")
    elif gate.refused > refused:
        judge.settled("not_sent")
    else:
        judge.settled("unusable")
        # Final, like an unusable score: a resume would not ask it again.
        if not reason.startswith("unusable"):
            reason = f"unusable result ({reason})"
    return [], gate.closed or reason


async def run_scoring(
    data: ScoringInput,
    judge: Judge,
    gate: RequestGate,
    *,
    date: str,
    revision: str,
    profile: Profile = RAGAS,
    metrics: tuple[str, ...] | None = None,
    earlier: Earlier | None = None,
    earlier_types: EarlierTypes | None = None,
    earlier_retried: Collection[tuple[str, str, str]] = (),
    planned_requests: int | None = None,
) -> ScoringReport:
    metrics = metrics or profile.metrics
    errors: dict[str, dict[str, Any]] = {}
    cases: list[CaseScores] = []
    reused = carried = 0
    dealt = 0  # planned requests of the metrics already dealt with
    for case in data.cases:
        scores: dict[str, float | None] = {}
        missing: dict[str, str] = {}
        before = gate.requests
        judged = replace(case, answer=strip_source_footer(case.answer))
        unmarked = replace(judged, answer=strip_citation_markers(judged.answer, len(judged.blocks)))
        lost: list[str] = []
        retried: list[str] = []
        for metric in metrics:
            key = (judge.label, case.case_id, metric)
            if earlier is not None and key in earlier:
                if key in earlier_retried:
                    retried.append(metric)
                scores[metric] = earlier[key]
                if earlier[key] is None:
                    missing[metric] = UNUSABLE_EARLIER
                    carried += 1
                else:
                    reused += 1
                continue
            failed = gate.provider_failures
            sent = unmarked if metric in profile.without_markers else judged
            before_metric = gate.requests
            value, reason, unusable = await _one(judge, gate, metric, sent, profile)
            if unusable:
                # Only an output without a score is asked again, once, and only from the margin
                # that no planned request needs. A score is never asked again, whatever it is.
                cost = METRIC_COST.get(metric, 1)
                # What other metrics still have planned is not margin, retries of the gate
                # included: they are already in `gate.requests`.
                ahead = (
                    None if planned_requests is None else max(0, planned_requests - dealt - cost)
                )
                if (
                    ahead is not None
                    and gate.closed is None
                    and gate.requests + cost + ahead <= gate.cap
                ):
                    value, reason, unusable = await _one(judge, gate, metric, sent, profile)
                    retried.append(metric)
                if unusable:
                    gate.judged(ok=False)
                    reason = gate.closed or reason
            if gate.requests > before_metric:
                dealt += METRIC_COST.get(metric, 1)
            scores[metric] = value
            if value is None:
                missing[metric] = reason
                if gate.provider_failures > failed:
                    lost.append(metric)
        refusal = classify_refusal(judged.answer)
        abstention = refusal == "abstention"
        if profile.typed in scores and case.reference is not None:
            if earlier_types is None or (judge.label, case.case_id) not in earlier_types:
                dealt += 1  # its classification is planned, asked or not
            score = scores[profile.typed]
            types, reason = [], ""
            if abstention:
                types = ["wrong_abstention"]
            elif score is not None and score < profile.error_below:
                asked = (judge.label, case.case_id)
                if earlier_types is not None and asked in earlier_types:
                    types = earlier_types[asked]
                    reason = "" if types else UNUSABLE_EARLIER
                else:
                    sent = unmarked if profile.typed in profile.without_markers else judged
                    types, reason = await _types(cast(Classifier, judge), gate, sent)
            if types or reason:
                errors[case.case_id] = {"types": types, "not_classified": reason}
        spent = gate.requests - before
        cases.append(
            CaseScores(
                case.case_id,
                case.kind,
                scores,
                missing,
                spent,
                abstention,
                lost,
                partial_refusal=refusal == "partial",
                retried=retried,
            )
        )
    answered = [c for c in cases if not c.abstention]
    abstained = [c for c in cases if c.abstention]
    aggregates = {metric: _average(answered, metric) for metric in metrics}
    header = {
        "source_report": data.source_report,
        "source_sha256": data.source_sha256,
        "generator_model": data.generator_model,
        "source_revision": data.source_revision,
        "embedder": data.embedder,
        "golden_set_version": data.golden_set_version,
        "golden_set_digest": data.golden_set_digest,
        "reference_version": data.reference_version,
        "reference_digest": data.reference_digest,
        "judge_model": judge.model,
        "tool": judge.tool,
        "tool_version": judge.tool_version,
        "metric_settings": {**judge.metric_settings, **profile.settings},
        "reused_scores": reused,
        "reused_unusable": carried,
        "date": date,
        "revision": revision,
    }
    notes = [] if gate.closed is None else [f"the run is partial: {gate.closed}"]
    notes += [
        f"{case.case_id}: the material covers this question only partly. {case.material_note}"
        for case in data.cases
        if case.material_note
    ]
    return ScoringReport(
        header=header,
        cases=cases,
        aggregates=aggregates,
        citation=data.citation,
        retrieval=data.retrieval,
        excluded=data.excluded,
        notes=notes,
        requests=gate.requests,
        judge_tokens=dict(judge.tokens),
        abstentions={metric: _average(abstained, metric) for metric in metrics},
        errors=errors,
        note=profile.note,
    )
