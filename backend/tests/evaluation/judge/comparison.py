"""A report against the baseline (design D10). It informs; it blocks nothing."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

PRODUCER_FIELDS = (
    "golden_set_digest",
    "reference_digest",
    "judge_model",
    "tool",
    "tool_version",
    "metric_settings",
    "endpoint",  # a stand-in report is never compared with a real one
)
# Deterministic figures where a lower value is the better one.
LOWER_IS_BETTER = {"fallback", "unsupported", "refused", "unanswerable_passed"}
NOT_A_METRIC = {"n"}


@dataclass
class Comparison:
    incompatible: list[str] = field(default_factory=list)
    regressions: list[str] = field(default_factory=list)
    review: list[str] = field(default_factory=list)
    judged: list[str] = field(default_factory=list)  # every per-case judged difference


def _deterministic(base: Mapping[str, Any], new: Mapping[str, Any], result: Comparison) -> None:
    for block in ("citation", "retrieval"):
        for group, figures in base.get(block, {}).items():
            for name, before in figures.items():
                if name in NOT_A_METRIC or before is None:
                    continue
                after = new.get(block, {}).get(group, {}).get(name)
                label = f"{block} {group} {name}"
                if after is None:
                    result.regressions.append(f"{label}: {before} before, missing now")
                    continue
                worse = after > before if name in LOWER_IS_BETTER else after < before
                if worse:
                    result.regressions.append(f"{label}: {before} -> {after}")


def compare(
    base: Mapping[str, Any], new: Mapping[str, Any], noise: Mapping[str, float]
) -> Comparison:
    """`noise` is the repeat difference measured per metric; a metric without it has none."""
    result = Comparison()
    _deterministic(base, new, result)
    result.incompatible = [
        name for name in PRODUCER_FIELDS if base["header"].get(name) != new["header"].get(name)
    ]
    if result.incompatible:
        return result
    after_of = {case["case_id"]: case["scores"] for case in new["cases"]}
    for case in base["cases"]:
        for metric, before in case["scores"].items():
            if before is None:
                continue
            after = after_of.get(case["case_id"], {}).get(metric)
            label = f"{case['case_id']} {metric}"
            if after is None:
                result.review.append(f"{label}: scored {before:.2f} before, not scored now")
                continue
            result.judged.append(f"{label}: {after - before:+.2f}")
            if abs(after - before) > noise.get(metric, 0.0) + 1e-9:
                result.review.append(f"{label}: {before:.2f} -> {after:.2f}")
    return result
