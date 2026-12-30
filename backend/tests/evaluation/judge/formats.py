"""Compares the function call with a JSON schema response (change `rag-evaluation-pipeline`).

The same two inputs as the diagnostic, both formats, alternating. The statements each attempt
extracts are marked by a person against the claims below, on a sheet that shows no format; only
then does `python -m tests.evaluation.judge.formats <directory>` read the result. Nothing here is
a measurement: no score of it is used anywhere.
"""

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from random import Random
from typing import Any, Protocol

from tests.evaluation.judge.diagnostic import METRIC, TARGETS, as_sent, attempt
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.scoring import Judge
from tests.evaluation.safety import HarnessRefusedError

ARMS = ("tools", "schema")  # the control first: the format of a measurement run
REPEATS = 5
PLANNED = len(TARGETS) * len(ARMS) * REPEATS * 2  # faithfulness is two requests
CAP = 50  # passing retries included
CONTROL_FAILURES = 2  # of the control on each input, or the comparison says nothing

# Fixed before running and approved by the owner on 2026-12-27. Matched by meaning.
CLAIMS = {
    "ans-hi04": {
        "H1": "Spain lost Cuba, Puerto Rico and the Philippines at the end of the 19th century",
        "H2": "The loss followed the war with the United States",
        "H3": "The defeat caused a deep moral crisis",
        "H4": "The defeat gave rise to a generation of writers who reflected on the problem "
        "of Spain",
        "H5": "The situation drove regeneracionismo",
        "H6": "Regeneracionismo was a movement of intellectuals such as Joaquín Costa",
        "H7": "They criticised caciquismo and the backwardness of the country",
        "H8": "They proposed reforms in education, agriculture and administration",
    },
    "follow-02": {
        "F1": "The context has no information on how the weights are adjusted during training",
        "F2": "The context mentions that the learning rate controls the step size of "
        "gradient descent",
    },
}


class TracedJudge(Judge, Protocol):
    trace: list[dict[str, Any]]


def order(arms: tuple[str, str] = ARMS) -> list[tuple[int, tuple[int, str], str]]:
    """(repeat, target, arm): the arms alternate and the first one swaps on each repetition.

    Here and in `read`, the first arm is the control and the second the candidate.
    """
    return [
        (repeat, target, arm)
        for repeat in range(1, REPEATS + 1)
        for target in TARGETS
        for arm in (arms if repeat % 2 else arms[::-1])
    ]


def _extracted(entry: Mapping[str, Any]) -> dict[str, Any]:
    """What the trace of one attempt says: statements, verdicts and how each answer ended."""
    outputs = entry.get("outputs") or []
    statements = outputs[0].get("statements", []) if outputs else []
    verdicts = outputs[1].get("statements", []) if len(outputs) > 1 else []
    answered = [r for r in entry.get("requests", []) if r.get("status", 500) < 400]
    return {
        "statements": list(statements),
        "verdicts": len(verdicts),
        "judged": [item.get("statement") for item in verdicts],  # the statement of each verdict
        "finish": [request.get("finish_reason") for request in answered],
        # As the provider reports them, thinking apart: nothing is added to a request.
        "tokens": [request.get("tokens", {}) for request in answered],
    }


def _where(repeat: int, target: tuple[int, str], arm: str) -> dict[str, Any]:
    run, case_id = target
    return {"arm": arm, "run": run, "case_id": case_id, "repeat": repeat, "metric": METRIC}


def _pending(repeat: int, target: tuple[int, str], arm: str) -> dict[str, Any]:
    nothing = {"outcome": "not_sent", "score": None, "reason": "not reached", "requests": 0}
    return _where(repeat, target, arm) | nothing | _extracted({})


async def compare(
    cases: Mapping[tuple[int, str], ScoringCase],
    judges: Mapping[str, TracedJudge],
    gate: RequestGate,
    *,
    arms: tuple[str, str] = ARMS,
    save: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """`save` gets the whole report after each attempt, the ones not made yet as `not_sent`: a
    run is never resumed, so an interrupted one has to leave something to mark and read."""
    attempts = [_pending(*step) for step in order(arms)]
    # What each attempt is checked against: the answer as sent, the same in both formats.
    answers = {case_id: as_sent(cases[(run, case_id)]).answer for run, case_id in TARGETS}
    # The stop after unusable results in a row is the scorer's: nothing here reports them to the
    # gate, so they close nothing. Its cap and its stop after failed requests apply.
    for number, (repeat, (run, case_id), arm) in enumerate(order(arms)):
        judge = judges[arm]
        judge.label = f"{arm}/run-{run}/{repeat}"
        traced = len(judge.trace)
        found = await attempt(as_sent(cases[(run, case_id)]), judge, gate)
        entry = judge.trace[-1] if len(judge.trace) > traced else {}
        attempts[number] = _where(repeat, (run, case_id), arm) | found | _extracted(entry)
        if save is not None:
            partial = {"requests": gate.requests, "answers": answers}
            save(partial | {"attempts": list(attempts)})
    return {"requests": gate.requests, "answers": answers, "attempts": attempts}


def sheet(
    result: Mapping[str, Any], random: Random
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """What a person marks (no arm, score or outcome) and, apart, the key to it."""
    attempts = list(result["attempts"])
    random.shuffle(attempts)
    items: list[dict[str, Any]] = []
    key: dict[str, dict[str, Any]] = {}
    for number, item in enumerate(attempts, start=1):
        name = f"s{number:02d}"
        items.append({"id": name, "case_id": item["case_id"], "statements": item["statements"]})
        key[name] = {field: item[field] for field in ("arm", "run", "case_id", "repeat")}
    return {"claims": CLAIMS, "answers": result["answers"], "items": items}, key


def _manual_fault(item: Mapping[str, Any], mark: Mapping[str, Any]) -> str | None:
    missing = [claim for claim in CLAIMS[item["case_id"]] if claim not in mark["covered"]]
    if missing:
        return f"missing claims {', '.join(missing)}"
    if mark["wrong"]:
        return f"wrong statements {', '.join(str(index) for index in mark['wrong'])}"
    return None


def _one_each(item: Mapping[str, Any], by_text: bool) -> bool:
    """One verdict per statement: by count, or `by_text`, each under its statement's text."""
    if item["verdicts"] != len(item["statements"]):
        return False
    return not by_text or sorted(map(str, item["judged"])) == sorted(item["statements"])


def _fault(
    item: Mapping[str, Any], mark: Mapping[str, Any] | None, by_text: bool = False
) -> str | None:
    """Why an answered attempt does not meet the criteria, or nothing."""
    if item["outcome"] != "scored":
        return "no usable output"
    if not item["statements"]:
        return "no statement"
    if not _one_each(item, by_text):
        return "not one verdict per statement"
    if any(reason != "STOP" for reason in item["finish"]):
        return "an answer did not finish with STOP"
    assert mark is not None  # noqa: S101 - `_checked` requires a mark for every statement list
    return _manual_fault(item, mark)


def _well_formed(mark: object) -> bool:
    """`covered`, a list of claim ids, and `wrong`, a list of positions."""
    if not isinstance(mark, Mapping):
        return False
    covered, wrong = mark.get("covered"), mark.get("wrong")
    return (
        isinstance(covered, list)
        and all(isinstance(claim, str) for claim in covered)
        and isinstance(wrong, list)
        and all(type(index) is int for index in wrong)  # `True` is not a position
    )


def _attempts(
    result: Mapping[str, Any],
    key: Mapping[str, Mapping[str, Any]],
    arms: tuple[str, str] = ARMS,
) -> dict[tuple[str, str, int], Mapping[str, Any]]:
    """Every attempt of the comparison, once, and each of them named by the key."""
    expected = {(arm, case_id, repeat) for repeat, (_, case_id), arm in order(arms)}
    found = {(a["arm"], a["case_id"], a["repeat"]): a for a in result["attempts"]}
    if set(found) != expected or len(result["attempts"]) != len(expected):
        raise HarnessRefusedError("the comparison does not hold every attempt exactly once")
    named = [(k["arm"], k["case_id"], k["repeat"]) for k in key.values()]
    if set(named) != expected or len(named) != len(expected):
        raise HarnessRefusedError("the key does not name every attempt exactly once")
    return found


def _checked(
    attempts: Mapping[tuple[str, str, int], Mapping[str, Any]],
    key: Mapping[str, Mapping[str, Any]],
    marks: Mapping[str, Any],
) -> dict[tuple[str, str, int], Any]:
    """The mark of each attempt, refusing marks that do not fit what was extracted."""
    found: dict[tuple[str, str, int], Any] = {}
    for name, where in key.items():
        place = (where["arm"], where["case_id"], where["repeat"])
        statements = attempts[place]["statements"]
        if not statements:
            continue
        mark = marks.get(name)
        if mark is None or not _well_formed(mark):
            raise HarnessRefusedError(f"{name} needs a mark with the lists `covered` and `wrong`")
        if set(mark["covered"]) - set(CLAIMS[where["case_id"]]):
            raise HarnessRefusedError(f"{name} covers a claim that is not in the list")
        if any(index not in range(len(statements)) for index in mark["wrong"]):
            raise HarnessRefusedError(f"{name} marks a statement that does not exist")
        found[place] = mark
    return found


def read(
    result: Mapping[str, Any],
    key: Mapping[str, Mapping[str, Any]],
    marks: Mapping[str, Any],
    arms: tuple[str, str] = ARMS,
    *,
    by_text: bool = False,
) -> dict[str, Any]:
    """`meets`, `does not meet` or `inconclusive`, by the rules fixed before running."""
    control_arm, candidate = arms
    attempts = _attempts(result, key, arms)
    marked = _checked(attempts, key, marks)
    faults: list[dict[str, Any]] = []
    unanswered = 0
    control = {case_id: 0 for _, case_id in TARGETS}
    for place, item in attempts.items():
        arm, case_id, repeat = place
        if item["outcome"] in ("lost", "not_sent"):
            unanswered += 1
            continue
        if arm == control_arm:
            control[case_id] += item["outcome"] == "unusable"
        fault = _fault(item, marked.get(place), by_text)
        if fault is not None:
            faults.append({"arm": arm, "case_id": case_id, "repeat": repeat, "fault": fault})
    if any(item["arm"] == candidate for item in faults):
        reading = "does not meet"
    elif unanswered or min(control.values()) < CONTROL_FAILURES:
        reading = "inconclusive"
    else:
        reading = "meets"
    faults.sort(key=lambda item: item["arm"] != candidate)
    return {
        "reading": reading,
        "control_without_output": control,
        "unanswered": unanswered,
        "faults": faults,
    }


def _same_sheet(files: Mapping[str, Any], arms: tuple[str, str] = ARMS) -> None:
    """The marks are of the sheet: it has to be the one this key was made for."""
    attempts = _attempts(files["comparison"], files["key"], arms)
    shown = {item["id"]: item for item in files["sheet"]["items"]}
    for name, where in files["key"].items():
        item = attempts[(where["arm"], where["case_id"], where["repeat"])]
        seen = shown.get(name, {})
        if (seen.get("case_id"), seen.get("statements")) != (item["case_id"], item["statements"]):
            raise HarnessRefusedError(f"{name} of the sheet does not match its key")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tests.evaluation.judge.formats")
    parser.add_argument("directory", type=Path, help="with comparison, key and marks")
    directory = parser.parse_args(argv).directory
    try:
        files = {}
        for name in ("comparison", "key", "marks", "sheet"):
            path = directory / f"{name}.json"
            if not path.is_file():
                raise HarnessRefusedError(f"{path} is missing")
            files[name] = json.loads(path.read_text(encoding="utf-8"))
        _same_sheet(files)
        result = read(files["comparison"], files["key"], files["marks"])
    except (HarnessRefusedError, ValueError) as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2
    text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
    (directory / "reading.json").write_text(text, encoding="utf-8")
    print(f"reading: {result['reading']}")
    for fault in result["faults"]:
        print(f"{fault['arm']} {fault['case_id']} {fault['repeat']}: {fault['fault']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
