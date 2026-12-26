"""The steps of a pipeline run that need the product: absences and the verdict."""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from app.repositories.rag_quality_repository import RagQualityRepository, StoredRun
from app.schemas.rag_quality import Presentation, StoredResult
from app.services.rag_quality_assessment import assess
from tests.evaluation.safety import HarnessRefusedError


def absent_cases(
    expected: Sequence[str], report: Mapping[str, Any], scoring: Mapping[str, Any]
) -> list[dict[str, str]]:
    """Why each expected case is not among the judged ones."""
    judged = {item["case_id"] for item in scoring["cases"]}
    empty = set(report["unsent_cases"]) | {
        item["case_id"] for item in scoring["excluded"] if item["reason"] == "no retrieved block"
    }
    failed = set(report["failed_cases"])
    unreproduced = {
        item["case_id"]
        for item in scoring["excluded"]
        if item["reason"].startswith("not reproduced")
    }
    found = []
    for case_id in expected:
        if case_id in judged:
            continue
        if case_id in empty:
            reason = "retrieved_nothing"
        elif case_id in failed:
            reason = "answer_call_failed"
        elif case_id in unreproduced:
            reason = "not_reproduced"
        else:
            reason = "not_run"
        found.append({"case_id": case_id, "reason": reason})
    return found


def read_result(path: Path) -> StoredResult:
    try:
        return StoredResult.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise HarnessRefusedError(f"the result {path.name!r} is missing or invalid") from None


def assess_new(paths: Sequence[Path], folder: Path | None = None) -> list[dict[str, Any]]:
    """The application's own verdict of new results against the published ones."""
    repository = RagQualityRepository() if folder is None else RagQualityRepository(folder)
    stored = repository.load()
    new = [StoredRun(read_result(path), False, Presentation()) for path in paths]
    held = {run.result.run_id for run in new}
    runs = [run for run in stored.runs if run.result.run_id not in held] + new
    return [
        {
            "run_id": run.result.run_id,
            "engine": run.result.engine,
            "assessment": json.loads(
                assess(run, runs, stored.calibrations, stored.expected).model_dump_json()
            ),
        }
        for run in new
    ]
