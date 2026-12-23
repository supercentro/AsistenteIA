"""The gated trial of a scoring library (design D4): two passes and unfaithful controls."""

import json
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringInput
from tests.evaluation.judge.report import to_dict
from tests.evaluation.judge.scoring import METRICS, Earlier, Judge, run_scoring
from tests.evaluation.safety import HarnessRefusedError

MIN_SCORED = 9  # G4
MAX_MEAN_DIFFERENCE = 0.15  # G5
MIN_CONTROL_DROP = 0.15  # G6: more than the instability G5 tolerates


def load_plan(path: Path) -> dict[str, Any]:
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
        return {"cases": list(body["cases"]), "controls": dict(body["controls"])}
    except (OSError, ValueError, KeyError, TypeError):
        raise HarnessRefusedError(f"the spike plan {path.name!r} is missing or invalid") from None


async def run_spike(
    data: ScoringInput,
    plan: Mapping[str, Any],
    judge: Judge,
    gate: RequestGate,
    *,
    date: str,
    revision: str,
    earlier: Earlier | None = None,
) -> dict[str, Any]:
    by_id = {case.case_id: case for case in data.cases}
    missing = [key for key in plan["cases"] if key not in by_id]
    if missing:
        raise HarnessRefusedError(f"the input lacks cases of the plan: {', '.join(missing)}")
    chosen = replace(data, cases=[by_id[key] for key in plan["cases"]], excluded=[])
    passes = []
    for label in ("pass-1", "pass-2"):
        judge.label = label
        passes.append(
            await run_scoring(chosen, judge, gate, date=date, revision=revision, earlier=earlier)
        )
    altered = replace(
        chosen,
        cases=[replace(by_id[key], answer=text) for key, text in plan["controls"].items()],
    )
    judge.label = "control"
    controls = await run_scoring(
        altered,
        judge,
        gate,
        date=date,
        revision=revision,
        metrics=("faithfulness",),
        earlier=earlier,
    )

    first, second = ({c.case_id: c.scores for c in run.cases} for run in passes)
    scored = {m: min(run.aggregates[m]["scored"] for run in passes) for m in METRICS}
    lost = [{c.case_id: set(c.lost_to_provider) for c in run.cases} for run in passes]
    difference: dict[str, float | None] = {}
    could_pass = {"G4": True, "G5": True}  # had the provider not lost scores
    for metric in METRICS:
        gone = [sum(1 for c in run.cases if metric in c.lost_to_provider) for run in passes]
        gaps = [
            abs(a - b)
            for key in plan["cases"]
            if (a := first[key][metric]) is not None and (b := second[key][metric]) is not None
        ]
        # Fewer pairs than G4 asks for say nothing about stability.
        difference[metric] = sum(gaps) / len(gaps) if len(gaps) >= MIN_SCORED else None
        counts = [run.aggregates[metric]["scored"] + n for run, n in zip(passes, gone, strict=True)]
        could_pass["G4"] = could_pass["G4"] and min(counts) >= MIN_SCORED
        recoverable = sum(
            1
            for key in plan["cases"]
            if (first[key][metric] is not None or metric in lost[0][key])
            and (second[key][metric] is not None or metric in lost[1][key])
        )
        # At best every lost pair comes back with no gap at all.
        could_pass["G5"] = (
            could_pass["G5"]
            and recoverable >= MIN_SCORED
            and sum(gaps) / recoverable <= MAX_MEAN_DIFFERENCE
        )
    drops: dict[str, float | None] = {}
    for control in controls.cases:
        altered_score = control.scores["faithfulness"]
        original = first[control.case_id]["faithfulness"]
        drops[control.case_id] = (
            None
            if altered_score is None or original is None
            else round(original - altered_score, 6)
        )
    gates = {
        "G4": {"passed": all(n >= MIN_SCORED for n in scored.values()), "scored": scored},
        "G5": {
            "passed": all(d is not None and d <= MAX_MEAN_DIFFERENCE for d in difference.values()),
            "mean_absolute_difference": difference,
        },
        "G6": {
            "passed": bool(drops)
            and all(d is not None and d > MIN_CONTROL_DROP for d in drops.values()),
            "control_drop": drops,
        },
    }
    # G6 could still pass if every control drops enough with the best values a lost score could
    # have taken: 1 for an original, 0 for a control. A score that was not lost stays missing.
    faithfulness_lost = {c.case_id for c in controls.cases if c.lost_to_provider}
    could_drop = []
    for control in controls.cases:
        key = control.case_id
        original = first[key]["faithfulness"]
        if original is None and "faithfulness" in lost[0][key]:
            original = 1.0
        altered_score = control.scores["faithfulness"]
        if altered_score is None and key in faithfulness_lost:
            altered_score = 0.0
        could_drop.append(
            original is not None
            and altered_score is not None
            and round(original - altered_score, 6) > MIN_CONTROL_DROP
        )
    could_pass["G6"] = bool(could_drop) and all(could_drop)
    not_measured = ""
    if gate.interrupted:
        # The provider or the cap stopped the trial: that says nothing about the library.
        not_measured = str(gate.closed)
        for result in gates.values():
            if not result["passed"]:
                result["passed"] = None
    else:
        unmeasured = [
            name for name, result in gates.items() if not result["passed"] and could_pass[name]
        ]
        for name in unmeasured:
            gates[name]["passed"] = None
        if unmeasured:
            not_measured = f"{', '.join(unmeasured)}: scores lost to failed provider requests"
    return {
        "not_measured": not_measured,
        "gates": gates,
        "requests": gate.requests,
        "judge_tokens": dict(judge.tokens),
        "passes": [to_dict(run) for run in passes],
        "controls": to_dict(controls),
    }
