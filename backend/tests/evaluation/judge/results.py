"""One results file for every engine: figures and what produced them, never a text of a case."""

import hashlib
import json
from typing import Any

from tests.evaluation.safety import HarnessRefusedError

SCHEMA = "quality-results/1"
HEADER = (
    "tool",
    "tool_version",
    "judge_model",
    "generator_model",
    "golden_set_version",
    "golden_set_digest",
    "reference_version",
    "reference_digest",
    "metric_settings",
    "date",
    "revision",
)


def trial_passed(body: dict[str, Any]) -> bool | None:
    """Whether every gate of a trial passed; `None` for a report that is not a trial."""
    if "passes" not in body:
        return None
    gates = body.get("gates") or {}
    return bool(gates) and all(gate.get("passed") is True for gate in gates.values())


def convert(
    raw: bytes,
    *,
    absent: list[dict[str, str]] | None = None,
    configuration: str | None = None,
) -> dict[str, Any]:
    """A scoring report of either engine, or the first pass of a correctness trial."""
    try:
        body = json.loads(raw)
        report = body["passes"][0] if "passes" in body else body
        head = report["header"]
        missing = [name for name in HEADER if name not in head]
        endpoint = body.get("endpoint") or head.get("endpoint")
        if not endpoint:
            missing.append("endpoint")
        if missing:
            raise HarnessRefusedError(f"the report lacks: {', '.join(missing)}")
        engine = head["tool"]
        errors = report.get("errors", {})
        cases = [
            {
                "case_id": case["case_id"],
                "kind": case["kind"],
                "metrics": [
                    {
                        "metric": f"{engine}.{name}",
                        "score": score,
                        "not_scored_reason": case["not_scored"].get(name),
                    }
                    for name, score in case["scores"].items()
                ],
                "error_types": errors.get(case["case_id"], {}).get("types", []),
                "abstention": case["abstention"],
                # Written only when there is something to say: older reports convert as before.
                **({"partial_refusal": True} if case.get("partial_refusal") else {}),
                **(
                    {"retried_metrics": [f"{engine}.{name}" for name in case["retried"]]}
                    if case.get("retried")
                    else {}
                ),
            }
            for case in report["cases"]
        ]
        result = {
            "schema_version": SCHEMA,
            "run_id": hashlib.sha256(raw).hexdigest()[:16],
            "date": head["date"],
            "revision": head["revision"],
            "engine": engine,
            "engine_version": head["tool_version"],
            "judge_model": head["judge_model"],
            "generator_model": head["generator_model"],
            "endpoint": endpoint,
            "trial_passed": trial_passed(body),
            "golden_set": {
                "version": head["golden_set_version"],
                "digest": head["golden_set_digest"],
            },
            "references": {
                "version": head["reference_version"],
                "digest": head["reference_digest"],
            },
            "metric_settings": head["metric_settings"],
            "requests": body["requests"],
            # A resume that reused everything sent nothing: that is zero tokens, not unknown ones.
            "judge_tokens": body["judge_tokens"]
            or ({"input": 0, "output": 0} if body["requests"] == 0 else {}),
            "cases": cases,
            "aggregates": {f"{engine}.{name}": item for name, item in report["aggregates"].items()},
        }
        # Only a pipeline run knows them: a result without them is what it was before.
        if absent is not None:
            result["absent"] = absent
        if configuration is not None:
            result["configuration"] = configuration
        return result
    except (ValueError, KeyError, TypeError, AttributeError, IndexError) as error:
        raise HarnessRefusedError(f"not a readable scoring report: {error}"[:120]) from None
