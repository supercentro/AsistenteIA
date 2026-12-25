"""Figures and comparisons of the stored quality results (change `ai-quality-dashboard`).

It only reads. The comparison follows the rule of the evaluation harness (`tests/evaluation/judge/
comparison.py`), written again because the application never imports the tests.
"""

import datetime
import hashlib
import json

from app.core.errors import NotFoundError, SameRunComparisonError
from app.repositories.rag_quality_repository import (
    RagQualityRepository,
    StoredQuality,
    StoredRun,
)
from app.schemas.rag_quality import (
    CaseChange,
    CaseMetric,
    CaseResult,
    Classification,
    Engine,
    MetricComparison,
    RunComparison,
    RunDetail,
    RunList,
    RunSummary,
    SettingValue,
    StoredCase,
    StoredMetric,
    StoredResult,
)


def _withheld(result: StoredResult, case: StoredCase) -> bool:
    """A DeepEval score of an abstention is not a result (decision of change KAN-6)."""
    return result.engine == "deepeval" and case.abstention


def _metric(metric: StoredMetric, withheld: bool) -> CaseMetric:
    return CaseMetric(
        metric=metric.metric,
        score=None if withheld else metric.score,
        not_scored_reason=None if withheld else metric.not_scored_reason,
        withheld="abstention" if withheld else None,
    )


def _classification(run: StoredRun, case: StoredCase) -> Classification:
    if run.result.engine == "ragas":  # it classifies no error
        return "not_performed"
    if case.case_id in (run.presentation.not_classified or []):
        return "not_classified"
    return "recorded"


def _producer_fields(result: StoredResult) -> dict[str, str | dict[str, SettingValue]]:
    """What two runs must share to be compared."""
    return {
        "engine": result.engine,
        "engine_version": result.engine_version,
        "judge_model": result.judge_model,
        "golden_set_digest": result.golden_set.digest,
        "reference_digest": result.references.digest,
        "metric_settings": result.metric_settings,
        "endpoint": result.endpoint,
    }


def _canonical(value: object) -> str:
    """One notion of "equal" for the series and the comparison: 1 and 1.0 differ."""
    return json.dumps(value, sort_keys=True)


def _series(result: StoredResult) -> str:
    return hashlib.sha256(_canonical(_producer_fields(result)).encode("utf-8")).hexdigest()[:12]


def _scored_cases(result: StoredResult, metric: str) -> set[str]:
    """The answered cases a mean of this metric is computed over."""
    return {
        case.case_id
        for case in result.cases
        if not case.abstention
        for found in case.metrics
        if found.metric == metric and found.score is not None
    }


def _summary(run: StoredRun) -> RunSummary:
    result, facts = run.result, run.presentation
    abstentions = sum(1 for case in result.cases if case.abstention)
    return RunSummary(
        run_id=result.run_id,
        date=datetime.date.fromisoformat(result.date),
        revision=result.revision,
        engine=result.engine,
        engine_version=result.engine_version,
        judge_model=result.judge_model,
        generator_model=result.generator_model,
        endpoint=result.endpoint,
        trial_passed=result.trial_passed,
        golden_set=result.golden_set,
        references=result.references,
        series=_series(result),
        is_baseline=run.baseline,
        decision=facts.decision,
        requests=result.requests,
        judge_tokens=result.judge_tokens,
        retries=facts.retries,
        generation_latency_ms=None,  # `quality-results/1` does not record it
        controls=facts.controls,
        label_agreement=facts.label_agreement,
        aggregates=result.aggregates,
        case_count=len(result.cases),
        answered_count=len(result.cases) - abstentions,
        abstention_count=abstentions,
        not_scored_count=sum(
            1
            for case in result.cases
            if not _withheld(result, case)
            for metric in case.metrics
            if metric.score is None
        ),
    )


def _incompatible(base: StoredResult, new: StoredResult) -> list[str]:
    after = _producer_fields(new)
    before = _producer_fields(base)
    return [name for name in before if _canonical(before[name]) != _canonical(after[name])]


def _changes(base: StoredResult, new: StoredResult, noise: dict[str, float]) -> list[CaseChange]:
    after_of = {case.case_id: case for case in new.cases}
    changes: list[CaseChange] = []
    for case in base.cases:
        if _withheld(base, case):
            continue
        other = after_of.get(case.case_id)
        if other is not None and _withheld(new, other):
            continue  # an abstention takes no part, on either side
        scores = {} if other is None else {metric.metric: metric.score for metric in other.metrics}
        for metric in case.metrics:
            if metric.score is None:
                continue
            after = scores.get(metric.metric)
            if after is None or abs(after - metric.score) > noise.get(metric.metric, 0.0) + 1e-9:
                changes.append(
                    CaseChange(
                        case_id=case.case_id,
                        metric=metric.metric,
                        before=metric.score,
                        after=after,
                    )
                )
    return changes


class RagQualityService:
    def __init__(self, repository: RagQualityRepository) -> None:
        self._repository = repository

    def list_runs(self, engine: Engine | None = None) -> RunList:
        stored = self._repository.load()
        runs = [
            _summary(run) for run in stored.runs if engine is None or run.result.engine == engine
        ]
        runs.sort(key=lambda run: (run.date, run.run_id), reverse=True)
        return RunList(runs=runs, unreadable_count=stored.unreadable)

    def get_run(self, run_id: str) -> RunDetail:
        run = self._find(self._repository.load(), run_id)
        result = run.result
        return RunDetail(
            **_summary(run).model_dump(),
            metric_settings=result.metric_settings,
            cases=[
                CaseResult(
                    case_id=case.case_id,
                    kind=case.kind,
                    abstention=case.abstention,
                    error_types=case.error_types,
                    classification=_classification(run, case),
                    metrics=[_metric(m, _withheld(result, case)) for m in case.metrics],
                )
                for case in result.cases
            ],
        )

    def compare(self, baseline_id: str, run_id: str) -> RunComparison:
        if baseline_id == run_id:
            raise SameRunComparisonError()
        stored = self._repository.load()
        base = self._find(stored, baseline_id).result
        new = self._find(stored, run_id).result
        incompatible = _incompatible(base, new)
        metrics: list[MetricComparison] = []
        if not incompatible:
            for name, before in base.aggregates.items():
                after = new.aggregates.get(name)
                metrics.append(
                    MetricComparison(
                        metric=name,
                        baseline_mean=before.mean,
                        run_mean=after.mean if after else None,
                        noise=stored.noise.get(name, 0.0),
                        baseline_scored=before.scored,
                        baseline_total=before.total,
                        run_scored=after.scored if after else None,
                        run_total=after.total if after else None,
                        same_cases=_scored_cases(base, name) == _scored_cases(new, name),
                    )
                )
        return RunComparison(
            baseline_run_id=baseline_id,
            run_id=run_id,
            incompatible=incompatible,
            metrics=metrics,
            changes=[] if incompatible else _changes(base, new, stored.noise),
        )

    @staticmethod
    def _find(stored: StoredQuality, run_id: str) -> StoredRun:
        for run in stored.runs:
            if run.result.run_id == run_id:
                return run
        raise NotFoundError("Resource not found")
