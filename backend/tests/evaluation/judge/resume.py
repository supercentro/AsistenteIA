"""What a run directory records so a later run can reuse its outcomes instead of paying again."""

import hashlib
import json
import math
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tests.evaluation.judge.scoring import ERROR_METRIC, ERROR_TYPES
from tests.evaluation.safety import HarnessRefusedError

MANIFEST, TRACE = "run.json", "trace.json"


def fingerprint(
    *,
    input_bytes: bytes,
    plan: Mapping[str, Any] | None,
    judge_model: str,
    tool: str,
    tool_version: str,
    metric_settings: Mapping[str, Any],
    revision: str,
    endpoint: str,
) -> dict[str, str]:
    """Everything a score depends on: scores are only reused when all of it is the same."""
    return {
        "input_sha256": hashlib.sha256(input_bytes).hexdigest(),
        "plan": json.dumps(plan, sort_keys=True, ensure_ascii=False),
        "judge_model": judge_model,
        "tool": tool,
        "tool_version": tool_version,
        "metric_settings": json.dumps(dict(metric_settings), sort_keys=True),
        "revision": revision,
        "endpoint": endpoint,
    }


def endpoint_of(*, stand_in: bool, revision: str) -> str:
    """Which kind of judge answers. A real run states the code it runs, or it could not be told
    apart from a run of other code."""
    if stand_in:
        return "stand-in"
    if revision.strip() in ("", "unknown"):
        raise HarnessRefusedError("a real run needs --revision")
    return "provider"


def write_atomically(path: Path, text: str) -> None:
    """The old file or the new one, never a half of either if the process dies."""
    partial = path.with_name(f"{path.name}.partial")
    partial.write_text(text, encoding="utf-8")
    os.replace(partial, path)


def write_manifest(directory: Path, made_by: Mapping[str, str]) -> None:
    text = json.dumps(dict(made_by), indent=1, ensure_ascii=False)
    write_atomically(directory / MANIFEST, text)


def _usable(entry: Mapping[str, Any]) -> bool:
    value = entry.get("score")
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0.0 <= value <= 1.0
    )


def _typed(entry: Mapping[str, Any]) -> bool:
    types = entry.get("types")
    return isinstance(types, list) and bool(types) and all(t in ERROR_TYPES for t in types)


def _final(entry: Mapping[str, Any]) -> bool:
    if entry.get("outcome") == "unusable":
        return True
    if entry.get("outcome") != "scored":
        return False
    return _typed(entry) if entry.get("metric") == ERROR_METRIC else _usable(entry)


def load_earlier(directory: Path, made_by: Mapping[str, str]) -> list[dict[str, Any]]:
    """The final entries of the earlier trace, marked with the run that paid for them."""
    try:
        recorded = json.loads((directory / MANIFEST).read_text(encoding="utf-8"))
        trace = json.loads((directory / TRACE).read_text(encoding="utf-8"))
        different = sorted(key for key, value in made_by.items() if recorded.get(key) != value)
        # An unusable output followed by anything else was a second attempt, even a lost one.
        again = retried_of([e for e in trace if {"run", "case_id", "metric", "outcome"} <= set(e)])
        entries = [
            {"reused_from": directory.name, **entry}
            | (
                {"retried": True}
                if (entry["run"], entry["case_id"], entry["metric"]) in again
                else {}
            )
            for entry in trace
            if {"run", "case_id", "metric"} <= set(entry) and _final(entry)
        ]
        readable = isinstance(trace, list) and all(isinstance(e, dict) for e in trace)
    except (OSError, ValueError, TypeError, AttributeError):
        readable, different, entries = False, [], []
    if not readable:
        raise HarnessRefusedError(f"the run {directory.name!r} has no readable record to resume")
    if different:
        raise HarnessRefusedError(f"cannot resume: {', '.join(different)} differs")
    return entries


def scores_of(entries: list[dict[str, Any]]) -> dict[tuple[str, str, str], float | None]:
    return {
        (e["run"], e["case_id"], e["metric"]): (
            float(e["score"]) if e["outcome"] == "scored" else None
        )
        for e in entries
        if e["metric"] != ERROR_METRIC
    }


def retried_of(entries: list[dict[str, Any]]) -> set[tuple[str, str, str]]:
    """The metrics that already had their second attempt: an unusable output and then another."""
    seen: set[tuple[str, str, str]] = set()
    twice: set[tuple[str, str, str]] = set()
    for entry in entries:
        key = (entry["run"], entry["case_id"], entry["metric"])
        if entry["metric"] == ERROR_METRIC:
            continue
        if key in seen or entry.get("retried"):
            twice.add(key)
        elif entry["outcome"] == "unusable":
            seen.add(key)
    return twice


def types_of(entries: list[dict[str, Any]]) -> dict[tuple[str, str], list[str]]:
    return {
        (e["run"], e["case_id"]): list(e["types"]) if e["outcome"] == "scored" else []
        for e in entries
        if e["metric"] == ERROR_METRIC
    }
