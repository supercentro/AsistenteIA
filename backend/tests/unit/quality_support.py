"""Synthetic quality results, never shipped (change `ai-quality-dashboard`)."""

import json
from pathlib import Path
from typing import Any

from app.schemas.rag_quality import StoredResult
from app.services.rag_quality_assessment import series as _series


def result(engine: str = "ragas", run_id: str = "a" * 16, **changes: Any) -> dict[str, Any]:
    metric = f"{engine}.faithfulness" if engine == "ragas" else "deepeval.correctness"

    def case(case_id: str, score: float | None, abstention: bool = False) -> dict[str, Any]:
        reason = None if score is not None else "judge failed"
        return {
            "case_id": case_id,
            "kind": "answerable",
            "metrics": [{"metric": metric, "score": score, "not_scored_reason": reason}],
            "error_types": [],
            "abstention": abstention,
        }

    body: dict[str, Any] = {
        "schema_version": "quality-results/1",
        "run_id": run_id,
        "date": "2026-01-02",
        "revision": "abc",
        "engine": engine,
        "engine_version": "1.0",
        "judge_model": "judge",
        "generator_model": "generator",
        "endpoint": "provider",
        "trial_passed": None,
        "golden_set": {"version": "v1", "digest": "g" * 8},
        "references": {"version": "r1", "digest": "r" * 8},
        "metric_settings": {"temperature": "0"},
        "requests": 3,
        "judge_tokens": {"input": 10, "output": 2},
        "cases": [case("one", 1.0), case("two", 0.5), case("abs", 0.2, abstention=True)],
        "aggregates": {metric: {"mean": 0.75, "scored": 2, "total": 2}},
    }
    body.update(changes)
    return body


def calibration(
    body: dict[str, Any],
    metric: str = "ragas.faithfulness",
    *,
    noise: float = 0.0,
    threshold: float = 0.05,
    run_ids: list[str] | None = None,
) -> dict[str, Any]:
    """A calibration entry of the series of `body`."""
    return {
        "series": _series(StoredResult.model_validate_json(json.dumps(body))),
        "metric": metric,
        "noise": noise,
        "mean_drop_threshold": threshold,
        "run_ids": ["1" * 16, "2" * 16, "3" * 16] if run_ids is None else run_ids,
    }


def write(
    folder: Path,
    runs: dict[str, Any],
    calibrations: list[Any] | None = None,
    baselines: set[str] | None = None,
    expected: list[str] | None = None,
) -> Path:
    """`runs` maps a file name to its content (a dict, raw text, or None for a missing file)."""
    entries: list[dict[str, Any]] = []
    for name, content in runs.items():
        baseline = not entries if baselines is None else name in baselines
        entries.append({"file": name, "baseline": baseline, "presentation": {}})
        if content is not None:
            text = content if isinstance(content, str) else json.dumps(content)
            (folder / name).write_text(text, encoding="utf-8")
    # By default the expected cases of each golden set are those of its first baseline.
    golden: dict[str, list[str]] = {}
    for entry in entries:
        content = runs[entry["file"]]
        if entry["baseline"] and isinstance(content, dict):
            digest = str(content.get("golden_set", {}).get("digest", ""))
            held = [case.get("case_id") for case in content.get("cases", [])]
            golden.setdefault(digest, held if expected is None else expected)
    manifest = {
        "runs": entries,
        "calibrations": calibrations or [],
        "golden_sets": [{"digest": d, "judged_case_ids": ids} for d, ids in golden.items() if d],
    }
    (folder / "index.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder
