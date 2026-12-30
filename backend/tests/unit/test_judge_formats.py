"""The comparison of the function call with a JSON schema response."""

import asyncio
import json
import math
from collections import Counter
from pathlib import Path
from random import Random
from typing import Any

import pytest

from tests.evaluation.judge.diagnostic import TARGETS
from tests.evaluation.judge.formats import (
    ARMS,
    CAP,
    CLAIMS,
    PLANNED,
    REPEATS,
    compare,
    main,
    order,
    read,
    sheet,
)
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.scoring import FakeJudge
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.judge_support import case

STATEMENTS = ["uno", "dos"]


class Traced(FakeJudge):
    """A judge that leaves the trace the RAGAS adapter leaves."""

    def __init__(self, shapes: list[str] | None = None) -> None:
        super().__init__({})
        self.shapes = list(shapes or [])  # its own copy: it is consumed
        self.trace: list[dict[str, Any]] = []
        self.asked: list[str] = []

    async def score(self, metric: str, case: ScoringCase) -> float:
        await super().score(metric, case)
        self.asked.append(case.case_id)
        shape = self.shapes.pop(0) if self.shapes else "good"
        statements = [] if shape == "empty" else STATEMENTS
        outputs: list[dict[str, Any]] = [] if shape == "cut" else [{"statements": statements}]
        if shape in ("good", "repeated"):
            judged = statements[:1] * len(statements) if shape == "repeated" else statements
            outputs.append({"statements": [{"statement": t, "verdict": 1} for t in judged]})
        finish = "MAX_TOKENS" if shape == "cut" else "STOP"
        self.trace.append(
            {"outputs": outputs, "requests": [{"status": 200, "finish_reason": finish}]}
        )
        return 1.0 if shape in ("good", "repeated") else math.nan


def run(tools: list[str], schema: list[str]) -> tuple[dict[str, Any], dict[str, Traced]]:
    judges = {"tools": Traced(tools), "schema": Traced(schema)}
    gate = RequestGate(CAP, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate
    cases = {(number, case_id): case(case_id) for number, case_id in TARGETS}
    return asyncio.run(compare(cases, judges, gate)), judges


def marked(result: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Every statement right and every claim covered."""
    items, key = sheet(result, Random(1))  # noqa: S311
    marks = {
        item["id"]: {"covered": list(CLAIMS[item["case_id"]]), "wrong": []}
        for item in items["items"]
        if item["statements"]
    }
    return key, marks


CONTROL_FAILS = ["cut", "empty"] * 5


def test_the_bounds_and_the_claims_are_fixed() -> None:
    assert ARMS == ("tools", "schema")
    assert (REPEATS, PLANNED, CAP) == (5, 40, 50)
    assert list(CLAIMS["ans-hi04"]) == [f"H{n}" for n in range(1, 9)]
    assert list(CLAIMS["follow-02"]) == ["F1", "F2"]


def test_the_arms_alternate_and_the_first_one_swaps() -> None:
    steps = order()

    assert len(steps) == 20
    assert [arm for _, _, arm in steps[:4]] == ["tools", "schema", "tools", "schema"]
    assert [arm for _, _, arm in steps[4:8]] == ["schema", "tools", "schema", "tools"]
    assert Counter((target, arm) for _, target, arm in steps) == {
        (target, arm): 5 for target in TARGETS for arm in ARMS
    }


def test_every_attempt_is_made_although_many_in_a_row_give_nothing() -> None:
    result, judges = run(["cut"] * 10, ["empty"] * 10)

    assert [len(judges[arm].asked) for arm in ARMS] == [10, 10]
    assert {a["outcome"] for a in result["attempts"]} == {"unusable"}


def test_an_attempt_keeps_its_statements_verdicts_and_finish_reasons() -> None:
    result, _ = run([], [])
    first = result["attempts"][0]

    assert (first["arm"], first["case_id"], first["repeat"]) == ("tools", "follow-02", 1)
    assert first["statements"] == STATEMENTS and first["verdicts"] == 2
    assert first["finish"] == ["STOP"] and first["score"] == 1.0


def test_the_sheet_shows_no_arm_score_or_outcome() -> None:
    result, _ = run(CONTROL_FAILS, [])

    items, key = sheet(result, Random(1))  # noqa: S311

    assert len(items["items"]) == len(key) == 20
    assert {field for item in items["items"] for field in item} == {"id", "case_id", "statements"}
    text = json.dumps(items)
    assert not any(word in text for word in ("tools", "schema", "score", "unusable"))
    assert [key[item["id"]]["arm"] for item in items["items"]] != [
        a["arm"] for a in result["attempts"]
    ]


def test_meets_needs_every_schema_attempt_and_a_control_that_fails() -> None:
    result, _ = run(CONTROL_FAILS, [])

    assert read(result, *marked(result))["reading"] == "meets"


def test_a_control_that_answers_is_inconclusive() -> None:
    result, _ = run(["cut"], [])

    assert read(result, *marked(result))["reading"] == "inconclusive"


@pytest.mark.parametrize("shape", ["cut", "empty"])
def test_one_schema_attempt_without_a_usable_output_does_not_meet(shape: str) -> None:
    result, _ = run(CONTROL_FAILS, [shape])

    assert read(result, *marked(result))["reading"] == "does not meet"


@pytest.mark.parametrize("fault", ["missing", "wrong"])
def test_a_missing_claim_or_a_wrong_statement_does_not_meet_despite_the_score(fault: str) -> None:
    result, _ = run(CONTROL_FAILS, [])
    key, marks = marked(result)
    one = next(i for i in marks if key[i]["arm"] == "schema")
    if fault == "missing":
        marks[one]["covered"] = marks[one]["covered"][1:]
    else:
        marks[one]["wrong"] = [1]

    reading = read(result, key, marks)

    assert reading["reading"] == "does not meet" and fault in reading["faults"][0]["fault"]


def test_a_wrong_statement_of_the_control_decides_nothing() -> None:
    result, _ = run(["good"] + CONTROL_FAILS, [])
    key, marks = marked(result)
    one = next(i for i in marks if key[i]["arm"] == "tools")
    marks[one]["wrong"] = [0]

    assert read(result, key, marks)["reading"] == "meets"


def test_a_lost_attempt_is_inconclusive_unless_the_schema_already_failed() -> None:
    result, _ = run(CONTROL_FAILS, [])
    lost = next(a for a in result["attempts"] if a["arm"] == "schema")
    lost.update(outcome="lost", statements=[], verdicts=0, finish=[])
    assert read(result, *marked(result))["reading"] == "inconclusive"

    failed = [a for a in result["attempts"] if a["arm"] == "schema"][1]
    failed.update(outcome="unusable", statements=[], verdicts=0)
    assert read(result, *marked(result))["reading"] == "does not meet"


@pytest.mark.parametrize("spoil", ["absent", "unknown claim", "no such statement"])
def test_marks_that_do_not_fit_the_sheet_are_refused(spoil: str) -> None:
    result, _ = run(CONTROL_FAILS, [])
    key, marks = marked(result)
    one = next(iter(marks))
    if spoil == "absent":
        del marks[one]
    elif spoil == "unknown claim":
        marks[one]["covered"] = ["Z9"]
    else:
        marks[one]["wrong"] = [2]

    with pytest.raises(HarnessRefusedError):
        read(result, key, marks)


def test_the_reading_command_needs_the_marks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    result, _ = run(CONTROL_FAILS, [])
    key, marks = marked(result)
    items, _ = sheet(result, Random(1))  # noqa: S311
    for name, body in (("comparison", result), ("key", key), ("sheet", items)):
        (tmp_path / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")
    assert main([str(tmp_path)]) == 2 and not (tmp_path / "reading.json").exists()

    (tmp_path / "marks.json").write_text(json.dumps(marks), encoding="utf-8")

    assert main([str(tmp_path)]) == 0
    assert json.loads((tmp_path / "reading.json").read_text("utf-8"))["reading"] == "meets"
    assert "meets" in capsys.readouterr().out


@pytest.mark.parametrize("kept", ["control only", "one schema attempt less", "one twice"])
def test_a_comparison_without_every_attempt_is_not_read(kept: str) -> None:
    result, _ = run(CONTROL_FAILS, [])
    key, marks = marked(result)
    if kept == "control only":
        result["attempts"] = [a for a in result["attempts"] if a["arm"] == "tools"]
    elif kept == "one schema attempt less":
        result["attempts"].remove(next(a for a in result["attempts"] if a["arm"] == "schema"))
    else:
        result["attempts"][1] = result["attempts"][0]

    with pytest.raises(HarnessRefusedError):
        read(result, key, marks)


@pytest.mark.parametrize(
    "bad",
    [
        {"covered": [], "wrong": ""},
        {"covered": [], "wrong": None},
        {"covered": "H1", "wrong": []},
        {"covered": [], "wrong": ["0"]},
        {"covered": [], "wrong": [True]},
    ],
)
def test_a_mark_of_the_wrong_shape_is_refused(bad: dict[str, Any]) -> None:
    result, _ = run(CONTROL_FAILS, [])
    key, marks = marked(result)
    marks[next(iter(marks))] = bad

    with pytest.raises(HarnessRefusedError):
        read(result, key, marks)


def test_a_key_that_does_not_cover_every_attempt_is_refused() -> None:
    result, _ = run(CONTROL_FAILS, [])
    key, marks = marked(result)
    del key[next(iter(key))]

    with pytest.raises(HarnessRefusedError):
        read(result, key, marks)


def test_the_sheet_carries_the_answer_each_case_is_checked_against() -> None:
    result, _ = run([], [])

    items, _ = sheet(result, Random(1))  # noqa: S311

    assert set(items["answers"]) == {"ans-hi04", "follow-02"}
    assert all(items["answers"].values())


def test_a_sheet_that_is_not_the_one_of_this_key_is_refused(tmp_path: Path) -> None:
    result, _ = run(CONTROL_FAILS, [])
    items, key = sheet(result, Random(1))  # noqa: S311
    _, marks = marked(result)
    items["items"][0]["statements"] = ["otra cosa"]
    for name, body in (("comparison", result), ("key", key), ("marks", marks), ("sheet", items)):
        (tmp_path / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")

    assert main([str(tmp_path)]) == 2 and not (tmp_path / "reading.json").exists()
