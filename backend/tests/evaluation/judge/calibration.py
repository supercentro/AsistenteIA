"""Noise and accepted mean drop of a series, measured over repeated equivalent runs (design D12).

Reads result files and prints entries. It writes nothing into the published data: the owner
publishes an entry, with the files of its runs, in a reviewed pull request.
"""

import itertools
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.repositories.rag_quality_repository import (
    Calibrations,
    RagQualityRepository,
    StoredRun,
)
from app.schemas.rag_quality import StoredCase, StoredResult
from app.services.rag_quality_assessment import series
from tests.evaluation.judge.pipeline_results import read_result
from tests.evaluation.safety import HarnessRefusedError

MIN_RUNS = 3
# What must be equal for the difference between two runs to be noise and nothing else.
SAME = ("revision", "generator_model", "configuration")


@dataclass(frozen=True)
class Calibrated:
    entries: list[dict[str, Any]]
    changed_answers: list[str]  # answered in one run, abstained in another


def _scores(case: StoredCase) -> dict[str, float]:
    return {found.metric: found.score for found in case.metrics if found.score is not None}


def _class(case: StoredCase) -> str:
    if case.abstention:
        return "abstention"
    return "partial" if case.partial_refusal else "answered"


def _check(runs: Sequence[StoredResult]) -> None:
    if len({run.run_id for run in runs}) != len(runs) or len(runs) < MIN_RUNS:
        raise HarnessRefusedError(f"calibration needs {MIN_RUNS} distinct runs")
    if len({series(run) for run in runs}) != 1:
        raise HarnessRefusedError("the runs belong to different series")
    for name in SAME:
        values = {getattr(run, name) for run in runs}
        if len(values) != 1 or None in values:
            raise HarnessRefusedError(f"the runs differ in the {name}, or do not record it")
    if runs[0].endpoint != "provider":
        raise HarnessRefusedError("a stand-in run measures nothing")
    if any(run.absent for run in runs):
        raise HarnessRefusedError("a run has absent cases: noise is measured over whole runs")
    if len({frozenset(case.case_id for case in run.cases) for run in runs}) != 1:
        raise HarnessRefusedError("the runs do not hold the same cases")


def _calibrate(runs: Sequence[StoredResult]) -> Calibrated:
    _check(runs)
    names = list(runs[0].aggregates)
    by_run = [{case.case_id: case for case in run.cases} for run in runs]
    for held in by_run:
        for case in held.values():
            if not case.abstention and set(names) - set(_scores(case)):
                raise HarnessRefusedError(f"a score of {case.case_id} is missing in a run")
    entries = []
    for name in names:
        noise, threshold, measured = 0.0, 0.0, False
        for first, second in itertools.combinations(by_run, 2):
            pairs = [
                (_scores(case)[name], _scores(second[case_id])[name])
                for case_id, case in first.items()
                # Another behaviour is not noise: it would widen what a later run may lose.
                if not case.abstention and _class(case) == _class(second[case_id])
            ]
            if not pairs:
                continue
            measured = True
            noise = max(noise, *(abs(a - b) for a, b in pairs))
            gap = abs(sum(a for a, _ in pairs) - sum(b for _, b in pairs)) / len(pairs)
            threshold = max(threshold, gap)
        if not measured:
            raise HarnessRefusedError(f"no case is answered in two runs for {name}")
        entries.append(
            {
                "series": series(runs[0]),
                "metric": name,
                "noise": noise,
                "mean_drop_threshold": threshold,
                "run_ids": sorted(run.run_id for run in runs),
            }
        )
    changed = sorted(
        case_id for case_id in by_run[0] if len({_class(held[case_id]) for held in by_run}) > 1
    )
    return Calibrated(entries, changed)


def calibrate(paths: Sequence[Path]) -> Calibrated:
    return _calibrate([read_result(path) for path in paths])


RECORD = Path(__file__).resolve().parents[1] / "pipeline-runs.json"


def _wrong_selection(
    runs: Sequence[StoredRun], calibrations: Calibrations, record: Path
) -> list[str]:
    """One set of runs per series, and every whole run the pipeline recorded is in it."""
    held = {run.result.run_id: run.result for run in runs}
    chosen: dict[str, set[frozenset[str]]] = {}
    for (found_series, _), entry in calibrations.items():
        chosen.setdefault(found_series, set()).add(frozenset(entry.run_ids))
    if not chosen:
        return []
    try:
        recorded: list[dict[str, Any]] = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["there is no readable record of the real runs"]
    wrong = []
    for found_series, sets in sorted(chosen.items()):
        if len(sets) > 1:
            wrong.append(f"{found_series}: its metrics do not use the same runs")
        used = frozenset().union(*sets)
        results = [held[name] for name in used if name in held]
        engines = {result.engine for result in results}
        configurations = {result.configuration for result in results}
        whole = {
            found["run_id"]
            for item in recorded
            if item.get("configuration") in configurations
            for engine, found in item.get("results", {}).items()
            if engine in engines and found.get("whole")
        }
        if whole - used:
            wrong.append(f"{found_series}: a whole run of the record was left out")
        if used - whole:
            wrong.append(f"{found_series}: a measurement run is not whole in the record")
    return wrong


def _wrong_references(runs: Sequence[StoredRun], calibrations: Calibrations) -> list[str]:
    """The reference of a calibrated series is its earliest measurement run: no figure chooses."""
    held = {run.result.run_id: run.result for run in runs}
    measured: dict[str, set[str]] = {}
    for (found_series, _), entry in calibrations.items():
        measured.setdefault(found_series, set()).update(entry.run_ids)
    wrong = []
    for found_series, run_ids in sorted(measured.items()):
        dated = sorted((held[name].date, name) for name in run_ids if name in held)
        baselines = [
            run.result.run_id for run in runs if run.baseline and series(run.result) == found_series
        ]
        if not baselines or not dated:
            continue
        if len(dated) > 1 and dated[0][0] == dated[1][0]:
            wrong.append(f"{found_series}: the first two runs share a date, none is the earliest")
        elif baselines != [dated[0][1]]:
            wrong.append(f"{found_series}: the reference is not the earliest measurement run")
    return wrong


def verify_shipped(folder: Path | None = None, record: Path = RECORD) -> list[str]:
    """What is wrong with the shipped calibrations: each must follow from its shipped runs."""
    repository = RagQualityRepository() if folder is None else RagQualityRepository(folder)
    stored = repository.load()
    held = {run.result.run_id: run.result for run in stored.runs}
    wrong = _wrong_selection(stored.runs, stored.calibrations, record)
    wrong += _wrong_references(stored.runs, stored.calibrations)
    for (found_series, metric), entry in stored.calibrations.items():
        label = f"{found_series} {metric}"
        if not set(entry.run_ids) <= set(held):
            wrong.append(f"{label}: a measurement run is not shipped")
            continue
        try:
            derived = _calibrate([held[run_id] for run_id in entry.run_ids]).entries
        except HarnessRefusedError as refusal:
            wrong.append(f"{label}: {refusal}")
            continue
        wanted = json.loads(entry.model_dump_json())
        match = [item for item in derived if item["metric"] == metric]
        figures = ("series", "noise", "mean_drop_threshold")
        if not match or any(
            match[0][name] != wanted[name]
            if name == "series"
            else abs(match[0][name] - wanted[name]) > 1e-9
            for name in figures
        ):
            wrong.append(f"{label}: the figures do not follow from its runs")
    return wrong
