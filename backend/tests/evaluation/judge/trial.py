"""The correctness trial (design D6): every case twice, the controls once, gates E4 to E6."""

from collections.abc import Collection, Mapping
from dataclasses import replace
from typing import Any

from tests.evaluation.judge.answers import is_abstention
from tests.evaluation.judge.correctness import (
    CORRECTNESS,
    ERROR_BELOW,
    NOTE,
    disagreements,
    origin_statement,
)
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput
from tests.evaluation.judge.report import to_dict
from tests.evaluation.judge.scoring import (
    ERROR_METRIC,
    INDICATIVE,
    Earlier,
    EarlierTypes,
    Judge,
    run_scoring,
)
from tests.evaluation.safety import HarnessRefusedError

METRIC = "correctness"
MIN_SCORED = 30  # E4: of the 32 cases, in both passes
MAX_MEAN_DIFFERENCE = 0.15  # E5
MIN_CONTROL_DROP = 0.15  # E6
CEILING = 200
PASSES = ("pass-1", "pass-2")


def _requests(
    case: ScoringCase, label: str, done: Collection[tuple[str, str, str]], scores: Earlier
) -> int:
    if case.reference is None:
        return 0
    key = (label, case.case_id, METRIC)
    earlier = scores.get(key)
    unusable = key in done and earlier is None  # carried forward, never classified
    correct = earlier is not None and earlier >= ERROR_BELOW
    skipped = unusable or correct or is_abstention(case.answer)
    wanted = [METRIC] if skipped else [METRIC, ERROR_METRIC]
    return sum((label, case.case_id, metric) not in done for metric in wanted)


def planned_requests(
    data: ScoringInput,
    plan: Mapping[str, Any],
    *,
    done: Collection[tuple[str, str, str]],
    scores: Earlier | None = None,
) -> int:
    """The worst case without retries: every answer that can be classified is."""
    by_id = {case.case_id: case for case in data.cases}
    known = scores or {}
    both = sum(_requests(case, label, done, known) for label in PASSES for case in data.cases)
    return both + sum(_requests(by_id[key], "control", done, known) for key in plan["controls"])


def preflight_trial(
    data: ScoringInput,
    plan: Mapping[str, Any],
    max_requests: int,
    *,
    done: Collection[tuple[str, str, str]] = (),
    scores: Earlier | None = None,
) -> int:
    if max_requests > CEILING:
        raise HarnessRefusedError(f"the cap exceeds the ceiling of {CEILING} requests")
    by_id = {case.case_id: case for case in data.cases}
    unusable = [
        key
        for key in plan["controls"]
        if key not in by_id or not by_id[key].reference or is_abstention(by_id[key].answer)
    ]
    if unusable:
        raise HarnessRefusedError(f"controls need an answered case: {', '.join(unusable)}")
    planned = planned_requests(data, plan, done=done, scores=scores)
    if planned > max_requests:
        raise HarnessRefusedError(f"{planned} planned requests do not fit under the cap")
    return planned


def preflight_regression(
    data: ScoringInput, max_requests: int, *, done: Collection[tuple[str, str, str]] = ()
) -> int:
    """The worst case of one pass, retries apart: a score and a classification per case."""
    if max_requests > CEILING:
        raise HarnessRefusedError(f"the cap exceeds the ceiling of {CEILING} requests")
    planned = sum(
        ("", case.case_id, metric) not in done
        for case in data.cases
        if case.reference is not None
        for metric in (METRIC, ERROR_METRIC)
    )
    if not planned and not done:
        raise HarnessRefusedError("no case has an approved reference: export again")
    if planned > max_requests:
        raise HarnessRefusedError(f"{planned} planned requests do not fit under the cap")
    return planned


async def run_trial(
    data: ScoringInput,
    plan: Mapping[str, Any],
    judge: Judge,
    gate: RequestGate,
    *,
    date: str,
    revision: str,
    earlier: Earlier | None = None,
    earlier_types: EarlierTypes | None = None,
    labels: Mapping[str, str] | None = None,
    origin: str | None = None,
) -> dict[str, Any]:
    by_id = {case.case_id: case for case in data.cases}
    altered = replace(
        data,
        cases=[replace(by_id[k], answer=c["answer"]) for k, c in plan["controls"].items()],
        excluded=[],
    )
    runs = []
    for label, chosen in ((PASSES[0], data), (PASSES[1], data), ("control", altered)):
        judge.label = label
        runs.append(
            await run_scoring(
                chosen,
                judge,
                gate,
                date=date,
                revision=revision,
                profile=CORRECTNESS,
                earlier=earlier,
                earlier_types=earlier_types,
            )
        )
    first_run, second_run, controls = runs
    first, second, control = ({c.case_id: c.scores[METRIC] for c in run.cases} for run in runs)
    lost = [{c.case_id for c in run.cases if c.lost_to_provider} for run in runs]
    pairs = [
        (a, b) for key in by_id if (a := first[key]) is not None and (b := second[key]) is not None
    ]
    gaps = [abs(a - b) for a, b in pairs]
    # Rounded as the drops are: a difference of exactly the threshold passes.
    mean = round(sum(gaps) / len(gaps), 6) if len(gaps) >= MIN_SCORED else None
    drops = {
        key: None if value is None or (o := first[key]) is None else round(o - value, 6)
        for key, value in control.items()
    }
    gates: dict[str, dict[str, Any]] = {
        "E4": {"passed": len(pairs) >= MIN_SCORED, "scored_in_both": len(pairs)},
        "E5": {
            "passed": mean is not None and mean <= MAX_MEAN_DIFFERENCE,
            "mean_absolute_difference": mean,
        },
        "E6": {
            "passed": all(d is not None and d > MIN_CONTROL_DROP for d in drops.values()),
            "control_drop": drops,
        },
    }
    # What each gate would say had the provider not lost scores: every lost pair without a gap,
    # a lost original at 1 and a lost control at 0.
    recoverable = sum(
        1
        for key in by_id
        if (first[key] is not None or key in lost[0])
        and (second[key] is not None or key in lost[1])
    )
    best = []
    for key, value in control.items():
        original = 1.0 if first[key] is None and key in lost[0] else first[key]
        low = 0.0 if value is None and key in lost[2] else value
        best.append(
            original is not None and low is not None and round(original - low, 6) > MIN_CONTROL_DROP
        )
    could = {
        "E4": recoverable >= MIN_SCORED,
        "E5": recoverable >= MIN_SCORED
        and round(sum(gaps) / recoverable, 6) <= MAX_MEAN_DIFFERENCE,
        "E6": all(best),
    }
    # A control without a score is not a control that was missed; a measured small drop is.
    unscored = None in drops.values() and all(
        d is None or d > MIN_CONTROL_DROP for d in drops.values()
    )
    could["E6"] = could["E6"] or unscored
    closed = gate.closed is not None
    unmeasured = [
        name
        for name, result in gates.items()
        if not result["passed"] and (closed or could[name] or (name == "E5" and mean is None))
    ]
    for name in unmeasured:
        gates[name]["passed"] = None
    not_measured = ""
    if closed:
        not_measured = str(gate.closed)
    elif unmeasured:
        not_measured = f"{', '.join(unmeasured)}: scores missing"
    found = controls.errors
    return {
        "not_measured": not_measured,
        "gates": gates,
        "requests": gate.requests,
        "judge_tokens": dict(judge.tokens),
        "controls_found": {
            key: {"built": item["type"], "found": found.get(key, {}).get("types", [])}
            for key, item in plan["controls"].items()
        },
        "labels_origin": origin if labels else None,
        "disagreements": disagreements(first, labels) if labels else [],
        "passes": [to_dict(first_run), to_dict(second_run)],
        "controls": to_dict(controls),
    }


def render_trial(body: Mapping[str, Any]) -> str:
    head = body["passes"][0]["header"]
    lines = [
        "# Correctness trial",
        "",
        "All documents, questions and users are **fictitious**.",
        "",
        f"> {INDICATIVE} {NOTE}",
        "",
        f"- evaluation: {body.get('evaluation', 'not stated')}",
        f"- engine: {head['tool']} {head['tool_version']}",
        f"- generator model: {head['generator_model']}",
        f"- judge model: {head['judge_model']}",
        *(
            ["- **the judge is the generator model: it may favour its own answers**"]
            if head["judge_model"] == head["generator_model"]
            else []
        ),
        f"- revision: {head['revision']}, date: {head['date']}",
        f"- judge requests: {body['requests']}, tokens: {body['judge_tokens'] or 'unknown'}",
        f"- not measured: {body['not_measured'] or 'nothing'}",
        "",
        "## Gates",
        "",
    ]
    lines += [f"- {name}: {gate}" for name, gate in body["gates"].items()]
    lines += ["", "## Controls", "", "| case | built | found | drop |", "|---|---|---|---|"]
    for key, item in body["controls_found"].items():
        drop = body["gates"]["E6"]["control_drop"].get(key)
        found = ", ".join(item["found"]) or "none"
        shown = "not scored" if drop is None else f"{drop:.2f}"
        lines.append(f"| {key} | {item['built']} | {found} | {shown} |")
    lines += [
        "",
        "## Disagreements with the labels",
        "",
        origin_statement(body.get("labels_origin")),
        "",
    ]
    lines += [
        f"- {row['case_id']}: labelled {row['label']}, scored {row['score']:.2f}"
        for row in body["disagreements"]
    ] or ["- none listed"]
    return "\n".join(lines) + "\n"
