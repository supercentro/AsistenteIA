"""Whether a stored run got worse than its reference (change `rag-regression-detection`).

Only what a run records is observed: an abstention or a score. A case or a score that is not there
is a gap, never a loss, and nothing is satisfactory with a gap or without calibration.
"""

import hashlib
import json

from app.repositories.rag_quality_repository import Calibrations, ExpectedCases, StoredRun
from app.schemas.rag_quality import (
    AssessedMetric,
    Assessment,
    CaseChange,
    CaseScoreGap,
    RegressionStatus,
    SettingValue,
    StoredCase,
    StoredResult,
)

# Floating point only: not a tolerance.
EPSILON = 1e-9


def producer_fields(result: StoredResult) -> dict[str, str | dict[str, SettingValue]]:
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


def series(result: StoredResult) -> str:
    return hashlib.sha256(_canonical(producer_fields(result)).encode("utf-8")).hexdigest()[:12]


def incompatible_fields(base: StoredResult, new: StoredResult) -> list[str]:
    before, after = producer_fields(base), producer_fields(new)
    return [name for name in before if _canonical(before[name]) != _canonical(after[name])]


def _scores(case: StoredCase) -> dict[str, float]:
    return {found.metric: found.score for found in case.metrics if found.score is not None}


def _rank(case: StoredCase) -> int:
    """Answered over partial refusal over abstention."""
    if case.abstention:
        return 0
    return 1 if case.partial_refusal else 2


def _metric_names(result: StoredResult) -> list[str]:
    names = [found.metric for case in result.cases for found in case.metrics]
    return list(dict.fromkeys([*result.aggregates, *names]))


def _reference_of(run: StoredRun, runs: list[StoredRun]) -> StoredRun | None:
    """The one baseline of the series; with none, or more than one, there is no reference."""
    own = series(run.result)
    found = [other for other in runs if other.baseline and series(other.result) == own]
    return found[0] if len(found) == 1 else None


def _empty(
    status: RegressionStatus,
    reference: str | None = None,
    *,
    calibrated: bool = False,
    incompatible: list[str] | None = None,
) -> Assessment:
    return Assessment(
        status=status,
        reference_run_id=reference,
        calibrated=calibrated,
        coverage_complete=None,
        incompatible=incompatible or [],
        lost_answers=[],
        partial_refusals=[],
        gained_answers=[],
        missing_cases=[],
        absent_reasons=[],
        lost_scores=[],
        reference_missing_cases=[],
        reference_unscored=[],
        review_cases=[],
        metrics=[],
    )


def _without_reference(run: StoredRun, runs: list[StoredRun]) -> Assessment:
    own = series(run.result)
    others = [
        other
        for other in runs
        if other.baseline
        and other.result.engine == run.result.engine
        and series(other.result) != own
    ]
    if not others or any(other.baseline and series(other.result) == own for other in runs):
        return _empty("no_reference")
    newest = max(others, key=lambda other: (other.result.date, other.result.run_id))
    return _empty("not_comparable", incompatible=incompatible_fields(newest.result, run.result))


def assess(
    run: StoredRun, runs: list[StoredRun], calibrations: Calibrations, expected: ExpectedCases
) -> Assessment:
    reference = _reference_of(run, runs)
    if reference is None:
        return _without_reference(run, runs)
    base, new = reference.result, run.result
    own = series(base)
    names = _metric_names(base)
    calibrated = bool(names) and all((own, name) in calibrations for name in names)
    if base.run_id == new.run_id:
        return _empty("reference", base.run_id, calibrated=calibrated)

    after = {case.case_id: case for case in new.cases}
    why = {entry.case_id: entry for entry in new.absent}
    # An answer the run never got because nothing was retrieved is lost, not a technical gap.
    unretrieved = {name for name, entry in why.items() if entry.reason == "retrieved_nothing"}
    missing: list[str] = []
    # The reference has to be whole too, or part of a run would go unchecked.
    held = {case.case_id for case in base.cases}
    wanted = expected.get(base.golden_set.digest)
    seen = [
        case.case_id for other in runs if series(other.result) == own for case in other.result.cases
    ]
    reference_missing = [
        name for name in dict.fromkeys([*(wanted or []), *seen]) if name not in held
    ]
    reference_unscored = [
        CaseScoreGap(case_id=case.case_id, metric=name)
        for name in names
        for case in base.cases
        if not case.abstention and name not in _scores(case)
    ]
    lost: list[str] = []
    gained: list[str] = []
    answered: list[tuple[StoredCase, StoredCase]] = []
    for case in base.cases:
        other = after.get(case.case_id)
        if other is None:
            if not case.abstention and case.case_id in unretrieved:
                lost.append(case.case_id)
            else:
                missing.append(case.case_id)
            continue
        if _rank(other) > _rank(case):
            gained.append(case.case_id)
        elif _rank(other) < _rank(case):
            lost.append(case.case_id)
        elif not case.abstention:
            answered.append((case, other))

    gaps: list[CaseScoreGap] = []
    drops: list[CaseChange] = []
    metrics: list[AssessedMetric] = []
    gaps += [
        CaseScoreGap(case_id=case_id, metric=name)
        for case_id in gained
        for name in names
        if name not in _scores(after[case_id])
    ]
    unscored_reference = False
    mean_regression = False
    for name in names:
        calibration = calibrations.get((own, name))
        noise = calibration.noise if calibration else None
        threshold = calibration.mean_drop_threshold if calibration else None
        if not any(name in _scores(case) for case in base.cases if not case.abstention):
            unscored_reference = True
        pairs: list[tuple[str, float, float]] = []
        for case, other in answered:
            before = _scores(case).get(name)
            if before is None:
                continue
            value = _scores(other).get(name)
            if value is None:
                gaps.append(CaseScoreGap(case_id=case.case_id, metric=name))
                continue
            pairs.append((case.case_id, before, value))
            if before - value > (noise or 0.0) + EPSILON:
                drops.append(
                    CaseChange(case_id=case.case_id, metric=name, before=before, after=value)
                )
        reference_mean = sum(p[1] for p in pairs) / len(pairs) if pairs else None
        run_mean = sum(p[2] for p in pairs) / len(pairs) if pairs else None
        metrics.append(
            AssessedMetric(
                metric=name,
                paired_cases=len(pairs),
                reference_mean=reference_mean,
                run_mean=run_mean,
                noise=noise,
                threshold=threshold,
            )
        )
        if (
            threshold is not None
            and reference_mean is not None
            and run_mean is not None
            and reference_mean - run_mean > threshold + EPSILON
        ):
            mean_regression = True

    # Without the expected cases of the golden set, a short reference would go unnoticed.
    complete = (
        bool(names)
        and wanted is not None
        and not (missing or gaps or unscored_reference or reference_missing or reference_unscored)
    )
    status: RegressionStatus
    # The mean threshold was calibrated over all the cases: a partial mean does not decide.
    if lost or (mean_regression and complete):
        status = "regression"
    elif not complete:
        status = "incomplete"
    elif not calibrated:
        status = "uncalibrated"
    elif drops or gained:
        status = "review"
    else:
        status = "ok"
    return Assessment(
        status=status,
        reference_run_id=base.run_id,
        calibrated=calibrated,
        coverage_complete=complete,
        incompatible=[],
        lost_answers=lost,
        partial_refusals=[n for n in lost if n in after and after[n].partial_refusal],
        gained_answers=gained,
        missing_cases=missing,
        absent_reasons=[why[name] for name in [*lost, *missing] if name in why],
        lost_scores=gaps,
        reference_missing_cases=reference_missing,
        reference_unscored=reference_unscored,
        review_cases=drops,
        metrics=metrics,
    )
