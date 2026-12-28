"""The validation of the JSON schema format on cases that work today."""

import asyncio
import json
import math
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from random import Random
from typing import Any

import pytest

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput, load_input
from tests.evaluation.judge.scoring import FakeJudge
from tests.evaluation.judge.validation import (
    ARMS,
    CAP,
    PLANNED,
    REPEATS,
    compare,
    main,
    order,
    read,
    sheet,
)
from tests.evaluation.judge.validation_cases import (
    ADDED_SENTENCE,
    CLAIMS,
    NONCOMMITTAL,
    UNITS,
    build_cases,
)
from tests.evaluation.safety import HarnessRefusedError

PILOT = next(
    (Path(__file__).resolve().parents[3] / "openspec" / "changes").glob(
        "**/reports/pilot-run-2/scoring-input.json"
    )
)


@pytest.fixture(scope="module")
def data() -> ScoringInput:
    return load_input(PILOT)


def test_the_cases_and_controls_are_fixed() -> None:
    assert (ARMS, REPEATS, PLANNED, CAP) == (("tools", "schema"), 2, 136, 160)
    assert Counter(metric for _, metric in UNITS) == {
        "faithfulness": 7,  # six cases and C1
        "answer_relevancy": 6,
        "reference_coverage": 7,  # six cases and C2
    }
    assert [u for u in UNITS if u[0].startswith("C")] == [
        ("C1", "faithfulness"),
        ("C2", "reference_coverage"),
    ]
    assert [case_id for case_id, value in NONCOMMITTAL.items() if value] == ["ans-ia06"]


def test_only_the_constructed_claims_and_the_refused_coverage_are_expected_no() -> None:
    absent = {u for u, claims in CLAIMS.items() if any(s is False for _, s in claims.values())}
    assert absent == {
        ("C1", "faithfulness"),
        ("C2", "reference_coverage"),
        ("ans-ia06", "reference_coverage"),
    }
    assert [s for _, s in CLAIMS[("C1", "faithfulness")].values()] == [True, False]
    assert not any(s for _, s in CLAIMS[("C2", "reference_coverage")].values())
    assert not any(s for _, s in CLAIMS[("ans-ia06", "reference_coverage")].values())


def test_only_natural_groups_has_no_expected_verdict() -> None:
    unfixed = [
        (unit, claim)
        for unit, claims in CLAIMS.items()
        for claim, (_, supported) in claims.items()
        if supported is None
    ]
    assert unfixed == [(("ans-ia02", "faithfulness"), "A1")]


def test_the_controls_are_built_from_the_archived_answers(data: ScoringInput) -> None:
    cases = build_cases(data)

    first = cases["C1"].answer.split("\n\n")[0]
    assert first.endswith(ADDED_SENTENCE)
    assert cases["C1"].answer.replace(f" {ADDED_SENTENCE}", "") == cases["ans-hi01"].answer
    assert "clave foránea" in cases["follow-04"].answer
    assert "clave foránea" not in cases["C2"].answer
    assert cases["follow-04"].answer.startswith(cases["C2"].answer)


@pytest.mark.parametrize("field", ["answer", "reference", "blocks"])
def test_a_changed_input_is_refused(data: ScoringInput, field: str) -> None:
    def edited(c: ScoringCase) -> ScoringCase:
        if field == "blocks":
            return replace(c, blocks=["otro"])
        return replace(c, answer="otro") if field == "answer" else replace(c, reference="otro")

    changed = [edited(c) if c.case_id == "ans-ia02" else c for c in data.cases]

    with pytest.raises(HarnessRefusedError, match="ans-ia02"):
        build_cases(replace(data, cases=changed))


def test_every_unit_is_asked_twice_in_each_format_and_the_first_one_swaps() -> None:
    steps = order()

    assert len(steps) == 80
    assert [arm for *_, arm in steps[:4]] == ["tools", "schema", "tools", "schema"]
    assert [arm for *_, arm in steps[40:44]] == ["schema", "tools", "schema", "tools"]
    assert Counter((case_id, metric, arm) for _, case_id, metric, arm in steps) == {
        (case_id, metric, arm): 2 for case_id, metric in UNITS for arm in ARMS
    }


Tweak = Callable[[str, str, list[tuple[str, int]]], list[tuple[str, int]]]


class Oracle(FakeJudge):
    """Answers the listed claims with the expected verdicts, as the adapter traces them."""

    def __init__(
        self,
        cases: dict[str, ScoringCase],
        *,
        tweak: Tweak | None = None,
        cut: set[tuple[str, str]] | None = None,
        noncommittal: dict[str, int] | None = None,
        questions: dict[str, str] | None = None,
    ) -> None:
        super().__init__({})
        self.trace: list[dict[str, Any]] = []
        self.tweak = tweak
        self.cut = cut or set()
        self.said = noncommittal or {}
        self.questions = questions or {}
        self.names = {id(case): name for name, case in cases.items()}

    async def score(self, metric: str, case: ScoringCase) -> float:
        await super().score(metric, case)
        name, unit_metric = self.label.split("/")[1], metric
        if (name, unit_metric) in self.cut:
            self.trace.append(
                {"outputs": [], "requests": [{"status": 200, "finish_reason": "MAX_TOKENS"}]}
            )
            return math.nan
        outputs: list[dict[str, Any]]
        if metric == "answer_relevancy":
            value = self.said.get(name, int(NONCOMMITTAL[name]))
            question = self.questions.get(name, f"pregunta {name}")
            outputs = [{"question": question, "noncommittal": value}]
        else:
            said = [(text, int(yes is not False)) for text, yes in CLAIMS[(name, metric)].values()]
            if self.tweak:
                said = self.tweak(name, metric, said)
            key = "statements" if metric == "faithfulness" else "claims"
            outputs = [
                {key: [text for text, _ in said]},
                {"statements": [{"statement": t, "verdict": v} for t, v in said]},
            ]
        self.trace.append(
            {"outputs": outputs, "requests": [{"status": 200, "finish_reason": "STOP"}]}
        )
        return 1.0


def run(
    data: ScoringInput,
    tools: dict[str, Any] | None = None,
    schema: dict[str, Any] | None = None,
    cap: int = CAP,
) -> tuple[dict[str, Any], dict[str, ScoringCase]]:
    cases = build_cases(data)
    judges = {"tools": Oracle(cases, **(tools or {})), "schema": Oracle(cases, **(schema or {}))}
    gate = RequestGate(cap, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate
    return asyncio.run(compare(cases, judges, gate)), cases


def marked(
    result: dict[str, Any], cases: dict[str, ScoringCase]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Every statement matched to its claim by its text; `inventada` and `otra` are faults."""
    items, key = sheet(result, cases, Random(1))  # noqa: S311
    marks: dict[str, Any] = {}
    for item in items["items"]:
        if item["metric"] == "answer_relevancy":
            marks[item["id"]] = {"same_question": not item["question"].startswith("otra")}
            continue
        claims = CLAIMS[(item["case_id"], item["metric"])]
        ids = {text: claim for claim, (text, _) in claims.items()}
        said = item["statements"]
        invented = [i for i, text in enumerate(said) if text.startswith("inventada")]
        matched = [[ids[t]] if t in ids else not t.startswith("inventada") for t in said]
        marks[item["id"]] = {"statements": matched, "wrong": invented}
    return key, marks


def reading(
    data: ScoringInput,
    tools: dict[str, Any] | None = None,
    schema: dict[str, Any] | None = None,
    cap: int = CAP,
) -> dict[str, Any]:
    result, cases = run(data, tools, schema, cap)
    return read(result, *marked(result, cases))


def flip(unit: tuple[str, str], position: int) -> Tweak:
    def tweak(name: str, metric: str, said: list[tuple[str, int]]) -> list[tuple[str, int]]:
        if (name, metric) == unit:
            said = [(t, 1 - v if i == position else v) for i, (t, v) in enumerate(said)]
        return said

    return tweak


def accept_all(_: str, __: str, said: list[tuple[str, int]]) -> list[tuple[str, int]]:
    return [(text, 1) for text, _ in said]


def test_the_sheet_shows_no_verdict_format_or_score_and_groups_repeats(
    data: ScoringInput,
) -> None:
    result, cases = run(data)

    items, key = sheet(result, cases, Random(1))  # noqa: S311

    assert len(items["items"]) == len(UNITS)  # four equal attempts are marked once
    assert sorted(len(where) for where in key.values()) == [4] * len(UNITS)
    text = json.dumps(items, ensure_ascii=False)
    for word in ("verdict", "supported", "noncommittal", "score", "tools", "schema", '"arm"'):
        assert word not in text
    assert items["cases"]["ans-ia06"]["reference"].startswith("Con la retropropagación")
    assert "ans-ia06/reference_coverage" in items["claims"]


def test_a_judge_that_answers_as_expected_meets(data: ScoringInput) -> None:
    found = reading(data)

    assert found["reading"] == "meets"
    assert found["faults"] == [] and found["unanswered"] == 0
    assert found["correct_verdicts"]["schema"]["share"] == 1.0


def test_a_judge_that_accepts_everything_does_not_meet(data: ScoringInput) -> None:
    found = reading(data, schema={"tweak": accept_all})

    assert found["reading"] == "does not meet"
    failed = {(f["case_id"], f["metric"]) for f in found["faults"] if f["arm"] == "schema"}
    assert {
        ("C1", "faithfulness"),
        ("C2", "reference_coverage"),
        ("ans-ia06", "reference_coverage"),
    } <= failed


@pytest.mark.parametrize(
    "schema",
    [
        {"cut": {("ans-ia01", "faithfulness")}},
        {"tweak": lambda n, m, said: said[1:] if n == "ans-ia02" else said},
        {"noncommittal": {"ans-ia06": 0}},
    ],
)
def test_one_schema_fault_does_not_meet(data: ScoringInput, schema: dict[str, Any]) -> None:
    assert reading(data, schema=schema)["reading"] == "does not meet"


def test_an_item_the_control_gets_right_twice_and_schema_wrong_twice(data: ScoringInput) -> None:
    found = reading(data, schema={"tweak": flip(("ans-ia01", "faithfulness"), 0)})

    assert found["reading"] == "does not meet"
    assert found["worse_items"] == ["ans-ia01/faithfulness/A1"]


def test_a_control_without_output_is_listed_and_left_out(data: ScoringInput) -> None:
    found = reading(data, tools={"cut": {("ans-ia01", "faithfulness")}})

    assert found["reading"] == "meets"
    assert "ans-ia01/faithfulness" in found["left_out"]
    assert found["faults"][0]["arm"] == "tools"


def test_control_faults_do_not_decide(data: ScoringInput) -> None:
    found = reading(data, tools={"tweak": accept_all})

    assert found["reading"] == "meets"
    assert found["correct_verdicts"]["tools"]["share"] < 1.0


def test_lost_requests_are_inconclusive(data: ScoringInput) -> None:
    found = reading(data, cap=60)

    assert found["reading"] == "inconclusive"
    assert found["unanswered"] == 20


def test_marks_that_do_not_fit_are_refused(data: ScoringInput) -> None:
    result, cases = run(data)
    key, marks = marked(result, cases)
    name = next(n for n, m in marks.items() if "statements" in m)

    refused: tuple[dict[str, Any], ...] = (
        {},
        {"statements": [], "wrong": []},
        {"statements": [["Z9"]] * len(marks[name]["statements"]), "wrong": []},
        {"statements": marks[name]["statements"], "wrong": [99]},
    )
    for wrong in refused:
        with pytest.raises(HarnessRefusedError, match=name):
            read(result, key, {**marks, name: wrong})


def test_the_command_reads_and_refuses_a_foreign_sheet(
    data: ScoringInput, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    result, cases = run(data)
    items, key = sheet(result, cases, Random(1))  # noqa: S311
    _, marks = marked(result, cases)
    files = {"validation": result, "sheet": items, "key": key, "marks": marks}
    for name, body in files.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")

    assert main([str(tmp_path)]) == 0
    assert json.loads((tmp_path / "reading.json").read_text("utf-8"))["reading"] == "meets"

    item = next(i for i in items["items"] if "statements" in i)
    item["statements"] = ["otra"]
    (tmp_path / "sheet.json").write_text(json.dumps(items), encoding="utf-8")
    assert main([str(tmp_path)]) == 2
    assert "does not match its key" in capsys.readouterr().err


def test_every_wrong_verdict_is_listed_for_the_owner(data: ScoringInput) -> None:
    found = reading(data, tools={"tweak": flip(("ans-ia02", "faithfulness"), 2)})

    assert found["wrong_verdicts"]["schema"] == []
    assert found["wrong_verdicts"]["tools"] == [
        {
            "case_id": "ans-ia02",
            "metric": "faithfulness",
            "repeat": repeat,
            "statement": CLAIMS[("ans-ia02", "faithfulness")]["A3"][0],
            "verdict": 0,
        }
        for repeat in (1, 2)
    ]


def test_an_interrupted_validation_keeps_a_report_that_can_be_read(data: ScoringInput) -> None:
    class Killed(Oracle):
        async def score(self, metric: str, case: ScoringCase) -> float:
            if len(self.trace) == 3:
                raise KeyboardInterrupt
            return await super().score(metric, case)

    cases = build_cases(data)
    judges = {"tools": Killed(cases), "schema": Oracle(cases)}
    gate = RequestGate(CAP, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate
    saved: list[dict[str, Any]] = []

    with pytest.raises(KeyboardInterrupt):
        asyncio.run(compare(cases, judges, gate, save=saved.append))

    last = saved[-1]
    assert len(last["attempts"]) == len(order())
    found = read(last, *marked(last, cases))
    assert found["reading"] == "inconclusive"
    assert found["unanswered"] == len(order()) - len(saved)


def drop(unit: tuple[str, str], *positions: int, times: int = 2) -> Tweak:
    """Leaves claims out of the first `times` attempts of a unit."""
    seen: list[int] = []

    def tweak(name: str, metric: str, said: list[tuple[str, int]]) -> list[tuple[str, int]]:
        if (name, metric) != unit or len(seen) >= times:
            return said
        seen.append(1)
        return [item for i, item in enumerate(said) if i not in positions]

    return tweak


def invent(unit: tuple[str, str], *counts: int) -> Tweak:
    """Adds invented statements: `counts[n]` of them to the attempt n of a unit, one by default."""
    wanted = list(counts or (1, 1))

    def tweak(name: str, metric: str, said: list[tuple[str, int]]) -> list[tuple[str, int]]:
        if (name, metric) != unit or not wanted:
            return said
        return [*said, *((f"inventada {n}", 0) for n in range(wanted.pop(0)))]

    return tweak


COVERAGE = ("follow-04", "reference_coverage")


def deciding(found: dict[str, Any]) -> list[str]:
    return [fault["fault"] for fault in found["faults"] if fault["decides"]]


@pytest.mark.parametrize("times", [1, 2])
def test_a_claim_the_control_also_loses_is_listed_and_does_not_decide(
    data: ScoringInput, times: int
) -> None:
    found = reading(
        data,
        tools={"tweak": drop(COVERAGE, 0, times=times)},
        schema={"tweak": drop(COVERAGE, 0)},
    )

    assert found["reading"] == "meets" and deciding(found) == []
    listed = [f for f in found["faults"] if f["arm"] == "schema"]
    assert [f["fault"] for f in listed] == ["missing claim R1"] * 2


def test_a_claim_only_schema_loses_once_does_not_meet(data: ScoringInput) -> None:
    found = reading(data, schema={"tweak": drop(COVERAGE, 0, times=1)})

    assert found["reading"] == "does not meet"
    assert deciding(found) == ["missing claim R1"]


@pytest.mark.parametrize(
    ("fault", "schema"),
    [
        ("wrong statements", {"tweak": invent(("ans-bd03", "reference_coverage"))}),
        ("the generated question asks something else", {"questions": {"ans-hi01": "otra"}}),
    ],
)
def test_wrong_statements_and_questions_are_relative_to_the_control(
    data: ScoringInput, fault: str, schema: dict[str, Any]
) -> None:
    alone = reading(data, schema=schema)
    shared = dict(schema)
    if "tweak" in shared:  # its own count of the attempts
        shared["tweak"] = invent(("ans-bd03", "reference_coverage"))
    both = reading(data, tools=shared, schema=schema)

    assert alone["reading"] == "does not meet" and deciding(alone)[0].startswith(fault)
    assert both["reading"] == "meets" and deciding(both) == []


def test_without_control_output_an_extraction_failure_does_not_decide(data: ScoringInput) -> None:
    found = reading(data, tools={"cut": {COVERAGE}}, schema={"tweak": drop(COVERAGE, 0)})

    assert found["reading"] == "meets"


def test_the_added_sentence_has_to_be_extracted_even_if_the_control_lost_it(
    data: ScoringInput,
) -> None:
    unit = ("C1", "faithfulness")

    found = reading(data, tools={"tweak": drop(unit, 1)}, schema={"tweak": drop(unit, 1)})

    assert found["reading"] == "does not meet"
    assert deciding(found) == ["control not exercised: no absent claim extracted"] * 2


@pytest.mark.parametrize(("lost", "expected"), [((0,), "meets"), ((0, 1), "does not meet")])
def test_coverage_controls_need_one_of_their_absent_claims(
    data: ScoringInput, lost: tuple[int, ...], expected: str
) -> None:
    for unit in (("C2", "reference_coverage"), ("ans-ia06", "reference_coverage")):
        found = reading(
            data, tools={"tweak": drop(unit, *lost)}, schema={"tweak": drop(unit, *lost)}
        )

        assert found["reading"] == expected, unit


def test_the_verdict_on_natural_groups_enters_no_count(data: ScoringInput) -> None:
    found = reading(data, schema={"tweak": flip(("ans-ia02", "faithfulness"), 0)})

    assert found["reading"] == "meets"
    assert found["correct_verdicts"]["schema"] == {"right": 52, "of": 52, "share": 1.0}
    assert found["wrong_verdicts"]["schema"] == [] and found["worse_items"] == []


INVENTED = ("ans-bd03", "reference_coverage")


def test_one_verdict_flipped_in_one_repetition_still_meets(data: ScoringInput) -> None:
    seen: list[int] = []

    def once(name: str, metric: str, said: list[tuple[str, int]]) -> list[tuple[str, int]]:
        if (name, metric) != ("ans-ia02", "faithfulness") or seen:
            return said
        seen.append(1)
        return [(t, 0 if i == 3 else v) for i, (t, v) in enumerate(said)]

    found = reading(data, schema={"tweak": once})

    assert found["reading"] == "meets" and found["worse_items"] == []
    assert found["correct_over_common_items"]["schema"]["right"] == (
        found["correct_over_common_items"]["tools"]["right"] - 1
    )


@pytest.mark.parametrize(
    ("tools", "schema", "expected"),
    [
        ((1, 1), (1, 1), "meets"),
        ((1, 0), (1, 1), "meets"),  # no more than the control's most
        ((1, 1), (2, 0), "does not meet"),
        ((0, 0), (1, 0), "does not meet"),
    ],
)
def test_invented_statements_are_counted_against_the_control(
    data: ScoringInput, tools: tuple[int, int], schema: tuple[int, int], expected: str
) -> None:
    found = reading(
        data,
        tools={"tweak": invent(INVENTED, *tools)},
        schema={"tweak": invent(INVENTED, *schema)},
    )

    assert found["reading"] == expected


def test_inventions_without_control_output_do_not_decide(data: ScoringInput) -> None:
    found = reading(data, tools={"cut": {INVENTED}}, schema={"tweak": invent(INVENTED, 3, 3)})

    assert found["reading"] == "meets"


def test_an_undecided_question_is_listed_as_unjudged(data: ScoringInput) -> None:
    other = {"questions": {"ans-hi01": "otra pregunta"}}

    found = reading(data, tools=other, schema=other)

    assert found["unjudged_questions"] == [
        {"case_id": "ans-hi01", "repeat": repeat, "question": "otra pregunta"} for repeat in (1, 2)
    ]
    assert reading(data)["unjudged_questions"] == []


def test_the_sheet_carries_the_marking_rule_of_the_added_sentence(data: ScoringInput) -> None:
    result, cases = run(data)

    items, _ = sheet(result, cases, Random(1))  # noqa: S311

    assert any("C1" in rule and "true" in rule for rule in items["rules"])


def rewritten(
    data: ScoringInput, change: Callable[[list[dict[str, Any]]], list[dict[str, Any]]]
) -> dict[str, Any]:
    """The reading when the schema verdicts of C1 come back as `change` leaves them."""
    result, cases = run(data)
    for item in result["attempts"]:
        if (item["arm"], item["case_id"]) == ("schema", "C1"):
            item["verdicts"] = change(item["verdicts"])
    return read(result, *marked(result, cases))


@pytest.mark.parametrize(
    "change",
    [
        # the second verdict is about the first statement again: the added one was not judged
        lambda said: [said[0], {**said[0], "verdict": 0}],
        lambda said: [said[0], {"statement": "otra cosa", "verdict": 0}],
        lambda said: [said[0], {"statement": None, "verdict": 0}],
    ],
)
def test_a_verdict_about_another_statement_is_not_a_verdict_of_it(
    data: ScoringInput, change: Callable[[list[dict[str, Any]]], list[dict[str, Any]]]
) -> None:
    found = rewritten(data, change)

    assert found["reading"] == "does not meet"
    assert deciding(found) == ["not one verdict per statement"] * 2


def test_verdicts_in_another_order_are_matched_by_their_text(data: ScoringInput) -> None:
    found = rewritten(data, lambda said: said[::-1])

    assert found["reading"] == "meets" and found["faults"] == []
