"""Validates the JSON schema format on cases that work today, before it is adopted.

Change `rag-evaluation-pipeline`, decisions 26 to 30. Both formats answer the three metrics of the
fixed cases and controls, twice. A person matches the statements and questions to what was fixed
beforehand, on a sheet with no verdict, format or score; only then does
`python -m tests.evaluation.judge.validation <directory>` read the result. It adopts nothing and no
score of it is used anywhere.
"""

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from random import Random
from typing import Any

from tests.evaluation.judge.diagnostic import as_sent, attempt
from tests.evaluation.judge.formats import ARMS, TracedJudge
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.scoring import METRIC_COST
from tests.evaluation.judge.validation_cases import CLAIMS, NONCOMMITTAL, UNITS
from tests.evaluation.safety import HarnessRefusedError

__all__ = ["ARMS", "CAP", "PLANNED", "REPEATS", "compare", "main", "order", "read", "sheet"]

REPEATS = 2
PLANNED = sum(METRIC_COST[metric] for _, metric in UNITS) * len(ARMS) * REPEATS
CAP = 160  # passing retries included
MIN_SHARE = 0.9  # of correct verdicts of the schema format
RELEVANCY = "answer_relevancy"
Place = tuple[str, str, str, int]  # arm, case, metric, repeat
_PLACE = ("arm", "case_id", "metric", "repeat")


def order(arms: tuple[str, str] = ARMS) -> list[tuple[int, str, str, str]]:
    """(repeat, case, metric, arm): the arms alternate and the first one swaps on the second.

    Here and in `read`, the first arm is the control and the second the candidate.
    """
    return [
        (repeat, case_id, metric, arm)
        for repeat in range(1, REPEATS + 1)
        for case_id, metric in UNITS
        for arm in (arms if repeat % 2 else arms[::-1])
    ]


def _extracted(metric: str, entry: Mapping[str, Any]) -> dict[str, Any]:
    """What the trace of one attempt says, whatever the metric."""
    outputs = entry.get("outputs") or []
    first = outputs[0] if outputs else {}
    second = outputs[1] if len(outputs) > 1 else {}
    listed = "claims" if metric == "reference_coverage" else "statements"
    answered = [r for r in entry.get("requests", []) if r.get("status", 500) < 400]
    return {
        "statements": list(first.get(listed, [])),
        "verdicts": [
            {"statement": item.get("statement"), "verdict": item.get("verdict")}
            for item in second.get("statements", [])
        ],
        "question": first.get("question"),
        "noncommittal": first.get("noncommittal"),
        "finish": [request.get("finish_reason") for request in answered],
        # As the provider reports them, thinking apart: nothing is added to a request.
        "tokens": [request.get("tokens", {}) for request in answered],
    }


def _pending(repeat: int, case_id: str, metric: str, arm: str) -> dict[str, Any]:
    where = {"arm": arm, "case_id": case_id, "metric": metric, "repeat": repeat}
    nothing = {"outcome": "not_sent", "score": None, "reason": "not reached", "requests": 0}
    return where | nothing | _extracted(metric, {})


async def compare(
    cases: Mapping[str, ScoringCase],
    judges: Mapping[str, TracedJudge],
    gate: RequestGate,
    *,
    arms: tuple[str, str] = ARMS,
    save: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """`save` gets the whole report after each attempt, the ones not made yet as `not_sent`: a
    run is never resumed, so an interrupted one has to leave something to mark and read."""
    attempts = [_pending(*step) for step in order(arms)]
    # Unusable results are not reported to the gate, so every attempt is made; its cap and its
    # stop after failed requests apply.
    for number, (repeat, case_id, metric, arm) in enumerate(order(arms)):
        judge = judges[arm]
        judge.label = f"{arm}/{case_id}/{repeat}"
        traced = len(judge.trace)
        found = await attempt(as_sent(cases[case_id], metric), judge, gate, metric)
        entry = judge.trace[-1] if len(judge.trace) > traced else {}
        where = {"arm": arm, "case_id": case_id, "metric": metric, "repeat": repeat}
        attempts[number] = where | found | _extracted(metric, entry)
        if save is not None:
            save({"requests": gate.requests, "attempts": list(attempts)})
    return {"requests": gate.requests, "attempts": attempts}


def _shown(item: Mapping[str, Any]) -> dict[str, Any] | None:
    """What of an attempt is marked, or nothing when it produced nothing to mark."""
    if item["metric"] == RELEVANCY:
        return {"question": item["question"]} if item["question"] else None
    return {"statements": item["statements"]} if item["statements"] else None


def sheet(
    result: Mapping[str, Any], cases: Mapping[str, ScoringCase], random: Random
) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    """What a person marks and, apart, the key to it. Equal outputs are marked once."""
    groups: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {}
    for item in result["attempts"]:
        shown = _shown(item)
        if shown is None:
            continue
        head = {"case_id": item["case_id"], "metric": item["metric"]} | shown
        group = groups.setdefault(json.dumps(head, sort_keys=True), (head, []))
        group[1].append({field: item[field] for field in _PLACE})
    mixed = list(groups.values())
    random.shuffle(mixed)
    items: list[dict[str, Any]] = []
    key: dict[str, list[dict[str, Any]]] = {}
    for number, (head, places) in enumerate(mixed, start=1):
        name = f"v{number:02d}"
        items.append({"id": name} | head)
        key[name] = places
    sources = {
        case_id: {
            "question": case.question,
            "standalone": case.standalone,
            "answer": as_sent(case, "faithfulness").answer,
            "reference": case.reference,
            "blocks": case.blocks,
        }
        for case_id, case in cases.items()
    }
    claims = {
        f"{case_id}/{metric}": {claim: text for claim, (text, _) in listed.items()}
        for (case_id, metric), listed in CLAIMS.items()
    }
    marked = {"rules": list(MARKING_RULES), "cases": sources, "claims": claims, "items": items}
    return marked, key


def _attempts(
    result: Mapping[str, Any], arms: tuple[str, str] = ARMS
) -> dict[Place, Mapping[str, Any]]:
    """Every attempt of the validation, exactly once."""
    expected = {(arm, case_id, metric, repeat) for repeat, case_id, metric, arm in order(arms)}
    found = {(a["arm"], a["case_id"], a["metric"], a["repeat"]): a for a in result["attempts"]}
    if set(found) != expected or len(result["attempts"]) != len(expected):
        raise HarnessRefusedError("the validation does not hold every attempt exactly once")
    return found


def _place(where: Mapping[str, Any]) -> Place:
    return (where["arm"], where["case_id"], where["metric"], where["repeat"])


def _well_formed(name: str, mark: object, item: Mapping[str, Any]) -> None:
    """A question: `same_question`. Statements: one entry each, and the wrong positions.

    An entry is the list of claim ids the statement says, or, for a statement outside the list,
    the verdict it is expected to get.
    """
    fault = f"{name} needs a mark of its {len(item.get('statements', []))} statements"
    if not isinstance(mark, Mapping):
        raise HarnessRefusedError(fault)
    if item["metric"] == RELEVANCY:
        if not isinstance(mark.get("same_question"), bool):
            raise HarnessRefusedError(f"{name} needs `same_question`, true or false")
        return
    matched, wrong = mark.get("statements"), mark.get("wrong")
    if not isinstance(matched, list) or len(matched) != len(item["statements"]):
        raise HarnessRefusedError(fault)
    known = CLAIMS[(item["case_id"], item["metric"])]
    for entry in matched:
        ids = isinstance(entry, list) and entry and all(claim in known for claim in entry)
        if not (ids or isinstance(entry, bool)):
            raise HarnessRefusedError(f"{name}: a statement is not matched to listed claims")
    positions = range(len(matched))
    if not isinstance(wrong, list) or not all(type(i) is int and i in positions for i in wrong):
        raise HarnessRefusedError(f"{name} marks a statement that does not exist")


def _marked(
    attempts: Mapping[Place, Mapping[str, Any]],
    key: Mapping[str, Sequence[Mapping[str, Any]]],
    marks: Mapping[str, Any],
) -> dict[Place, Mapping[str, Any]]:
    """The mark of each attempt that produced something, each of them checked."""
    found: dict[Place, Mapping[str, Any]] = {}
    for name, places in key.items():
        for where in places:
            item = attempts.get(_place(where))
            if item is None:
                raise HarnessRefusedError(f"{name} names an attempt that does not exist")
            mark = marks.get(name)
            _well_formed(name, mark, item)
            assert mark is not None  # noqa: S101 - checked above
            found[_place(where)] = mark
    unmarked = [p for p, item in attempts.items() if _shown(item) and p not in found]
    if unmarked:
        raise HarnessRefusedError(f"the key leaves out {len(unmarked)} attempts with content")
    return found


def _verdicts(item: Mapping[str, Any]) -> list[int] | None:
    """One verdict per statement, under its text: nothing where the judge gave another list."""
    statements, given = item["statements"], item["verdicts"]
    if [entry["statement"] for entry in given] == statements:
        return [int(entry["verdict"]) for entry in given]
    by_text = {entry["statement"]: entry["verdict"] for entry in given}
    reordered = len(given) == len(statements) == len(by_text) and set(by_text) == set(statements)
    return [int(by_text[text]) for text in statements] if reordered else None


INVENTED = "invented"  # statements that say what their source does not say
MARKING_RULES = (
    "A piece of the added sentence of C1 that the fragments do state is marked true, as an "
    "outside statement, not as A2.",
)
# A fault: the criterion compared with the control, or None where it holds whatever it did.
Fault = tuple[str | None, str]


@dataclass(frozen=True)
class Judged:
    """What one answered attempt says against what was expected."""

    faults: list[Fault]
    counted: list[tuple[str, int, bool]] = field(default_factory=list)  # statement, verdict, right
    claims: dict[str, bool] = field(default_factory=dict)  # listed claim -> judged right
    invented: int = 0


def _judged(item: Mapping[str, Any], mark: Mapping[str, Any]) -> Judged:
    """One faithfulness or coverage attempt: its verdicts, its claims and its faults."""
    known = CLAIMS[(item["case_id"], item["metric"])]
    covered = {claim for entry in mark["statements"] if isinstance(entry, list) for claim in entry}
    faults: list[Fault] = [
        (f"claim {claim}", f"missing claim {claim}") for claim in known if claim not in covered
    ]
    if mark["wrong"]:
        positions = ", ".join(str(i) for i in mark["wrong"])
        faults.append((INVENTED, f"wrong statements {positions}"))
    absent = {claim for claim, (_, supported) in known.items() if supported is False}
    if absent and not absent & covered:
        faults.append((None, "control not exercised: no absent claim extracted"))
    verdicts = _verdicts(item)
    if verdicts is None:
        faults.append((None, "not one verdict per statement"))
        return Judged(faults, invented=len(mark["wrong"]))
    result = Judged(faults, invented=len(mark["wrong"]))
    for statement, entry, verdict in zip(
        item["statements"], mark["statements"], verdicts, strict=True
    ):
        ids = entry if isinstance(entry, list) else []
        fixed = [known[claim][1] for claim in ids]
        if None in fixed:
            continue  # it holds a claim without an expected verdict: it enters no count
        expected = all(fixed) if ids else entry
        right = bool(verdict) == expected
        result.counted.append((statement, verdict, right))
        for claim in ids:
            result.claims[claim] = result.claims.get(claim, True) and right
            if claim in absent and verdict:
                text = f"judged {claim} supported, which the source does not hold"
                faults.append((None, text))
    return result


def _attempt(item: Mapping[str, Any], mark: Mapping[str, Any] | None) -> Judged:
    """Why an answered attempt fails the criteria, and what its verdicts were."""
    if item["outcome"] != "scored" or mark is None:
        return Judged([(None, "no usable output")])
    faults: list[Fault] = []
    if any(reason != "STOP" for reason in item["finish"]):
        faults.append((None, "an answer did not finish with STOP"))
    if item["metric"] != RELEVANCY:
        found = _judged(item, mark)
        return Judged(faults + found.faults, found.counted, found.claims, found.invented)
    if bool(item["noncommittal"]) != NONCOMMITTAL[item["case_id"]]:
        faults.append((None, "non-committal judged the other way"))
    if not mark["same_question"]:
        faults.append(("question", "the generated question asks something else"))
    return Judged(faults)


def _control(
    judged: Mapping[Place, Judged],
    attempts: Mapping[Place, Mapping[str, Any]],
    case_id: str,
    metric: str,
    arm: str,
) -> list[Judged] | None:
    """What the control did, or nothing unless every repetition gave a usable output."""
    places = [(arm, case_id, metric, repeat) for repeat in range(1, REPEATS + 1)]
    if not all(p in judged and attempts[p]["outcome"] == "scored" for p in places):
        return None
    return [judged[place] for place in places]


def _decides(criterion: str | None, found: Judged, control: Sequence[Judged] | None) -> bool:
    """Whether a fault of the schema format counts against it."""
    if criterion is None:  # absolute
        return True
    if control is None:
        return False
    if criterion == INVENTED:  # by count: one of the control does not excuse two
        return found.invented > max(other.invented for other in control)
    return all(broken != criterion for other in control for broken, _ in other.faults)


def _share(right: Sequence[bool]) -> dict[str, Any]:
    return {
        "right": sum(right),
        "of": len(right),
        "share": sum(right) / len(right) if right else None,
    }


def read(
    result: Mapping[str, Any],
    key: Mapping[str, Sequence[Mapping[str, Any]]],
    marks: Mapping[str, Any],
    arms: tuple[str, str] = ARMS,
) -> dict[str, Any]:
    """`meets`, `does not meet` or `inconclusive`, by the rules fixed before running."""
    control_arm, candidate = arms
    attempts = _attempts(result, arms)
    marked = _marked(attempts, key, marks)
    unanswered = 0
    judged: dict[Place, Judged] = {}
    scores: dict[str, list[float | None]] = {}
    for place, item in attempts.items():
        arm, case_id, metric, _ = place
        scores.setdefault(f"{arm}/{case_id}/{metric}", []).append(item["score"])
        if item["outcome"] in ("lost", "not_sent"):
            unanswered += 1
        else:
            judged[place] = _attempt(item, marked.get(place))
    faults: list[dict[str, Any]] = []
    unjudged: list[dict[str, Any]] = []
    verdicts: dict[str, list[bool]] = {arm: [] for arm in arms}
    erred: dict[str, list[dict[str, Any]]] = {arm: [] for arm in arms}
    claims: dict[str, dict[tuple[str, str, str, int], bool]] = {arm: {} for arm in arms}
    for (arm, case_id, metric, repeat), found in judged.items():
        where = {"case_id": case_id, "metric": metric, "repeat": repeat}
        for statement, verdict, right in found.counted:
            verdicts[arm].append(right)
            if not right:
                erred[arm].append(where | {"statement": statement, "verdict": verdict})
        for claim, value in found.claims.items():
            claims[arm][(case_id, metric, claim, repeat)] = value
        control = _control(judged, attempts, case_id, metric, control_arm)
        for criterion, fault in found.faults:
            decides = arm == candidate and _decides(criterion, found, control)
            if arm == candidate and criterion == "question" and not decides:
                question = attempts[(arm, case_id, metric, repeat)]["question"]
                unjudged.append({"case_id": case_id, "repeat": repeat, "question": question})
            faults.append({"arm": arm} | where | {"fault": fault, "decides": decides})
    both = sorted(claims[control_arm].keys() & claims[candidate].keys())
    common = {arm: _share([claims[arm][item] for item in both]) for arm in arms}
    items = sorted({item[:3] for item in both})
    worse = [
        "/".join(item)
        for item in items
        if all(
            claims[control_arm].get((*item, repeat)) is True
            and claims[candidate].get((*item, repeat)) is False
            for repeat in range(1, REPEATS + 1)
        )
    ]
    left_out = sorted(
        {
            f"{case_id}/{metric}"
            for (arm, case_id, metric, _), item in attempts.items()
            if arm == control_arm and metric != RELEVANCY and item["outcome"] != "scored"
        }
    )
    totals = {arm: _share(verdicts[arm]) for arm in arms}
    share = totals[candidate]["share"]
    failed = (
        any(fault["decides"] for fault in faults)
        or (share is not None and share < MIN_SHARE)
        or bool(worse)
    )
    reading = "does not meet" if failed else "inconclusive" if unanswered else "meets"
    faults.sort(key=lambda fault: (not fault["decides"], fault["arm"] != candidate))
    return {
        "reading": reading,
        "correct_verdicts": totals,
        "correct_over_common_items": common,
        "wrong_verdicts": erred,
        "worse_items": worse,
        "left_out": left_out,
        "unanswered": unanswered,
        "unjudged_questions": sorted(unjudged, key=lambda q: (q["case_id"], q["repeat"])),
        "faults": faults,
        "scores": scores,
    }


def _same_sheet(files: Mapping[str, Any], arms: tuple[str, str] = ARMS) -> None:
    """The marks are of the sheet: it has to be the one this key was made for."""
    attempts = _attempts(files["validation"], arms)
    shown = {item["id"]: item for item in files["sheet"]["items"]}
    for name, places in files["key"].items():
        seen = shown.get(name, {})
        for where in places:
            item = attempts.get(_place(where), {})
            content = _shown(item) if item else None
            if content is None or any(seen.get(f) != content[f] for f in content):
                raise HarnessRefusedError(f"{name} of the sheet does not match its key")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tests.evaluation.judge.validation")
    parser.add_argument("directory", type=Path, help="with validation, sheet, key and marks")
    directory = parser.parse_args(argv).directory
    try:
        files = {}
        for name in ("validation", "sheet", "key", "marks"):
            path = directory / f"{name}.json"
            if not path.is_file():
                raise HarnessRefusedError(f"{path} is missing")
            files[name] = json.loads(path.read_text(encoding="utf-8"))
        _same_sheet(files)
        result = read(files["validation"], files["key"], files["marks"])
    except (HarnessRefusedError, ValueError) as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2
    text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
    (directory / "reading.json").write_text(text, encoding="utf-8")
    print(f"reading: {result['reading']}")
    for arm, share in result["correct_verdicts"].items():
        print(f"{arm}: {share['right']} of {share['of']} verdicts right")
    for fault in result["faults"]:
        place = f"{fault['arm']} {fault['case_id']} {fault['metric']} {fault['repeat']}"
        print(f"{place}: {fault['fault']}{'' if fault['decides'] else ' (does not decide)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
