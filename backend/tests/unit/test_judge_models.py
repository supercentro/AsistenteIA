"""The comparison of two judge models, read by the criteria already fixed (decisions 33 to 36)."""

import asyncio
import json
from collections.abc import Sequence
from pathlib import Path
from random import Random
from typing import Any

import pytest

from tests.evaluation.judge import formats, validation
from tests.evaluation.judge.diagnostic import TARGETS
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringInput, load_input
from tests.evaluation.judge.models import (
    ARMS,
    CANDIDATE,
    CURRENT,
    MODELS,
    STAGES,
    check_same_ground,
    compare,
    experiment,
    first_session,
    first_stage,
    main,
    read_stage,
    sheet,
)
from tests.evaluation.judge.validation_cases import CLAIMS, build_cases
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.judge_support import case
from tests.unit.test_judge_formats import Traced
from tests.unit.test_judge_validation import PILOT, Oracle, Tweak, drop

CONTROL_FAILS = ["cut", "empty"] * 5
OLD = {"current": "tools", "candidate": "schema"}


@pytest.fixture(scope="module")
def data() -> ScoringInput:
    return load_input(PILOT)


def first(
    current: Sequence[str] = CONTROL_FAILS, candidate: Sequence[str] = (), cap: int = 50
) -> dict[str, Any]:
    judges = {"current": Traced(list(current)), "candidate": Traced(list(candidate))}
    gate = RequestGate(cap, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate
    cases = {(run, case_id): case(case_id) for run, case_id in TARGETS}
    return asyncio.run(compare(1, cases, judges, gate))


def first_marks(
    result: dict[str, Any], missing: str | None = None
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Every claim covered and nothing wrong; `missing` drops a claim from one candidate attempt."""
    items, key = sheet(1, result, {}, Random(1))  # noqa: S311
    marks = {
        item["id"]: {"covered": list(formats.CLAIMS[item["case_id"]]), "wrong": []}
        for item in items["items"]
        if item["statements"]
    }
    if missing:
        name = next(
            n for n, w in key.items() if w["arm"] == "candidate" and w["case_id"] == "ans-hi04"
        )
        marks[name]["covered"].remove(missing)
    return items, key, marks


def read_first(result: dict[str, Any], missing: str | None = None) -> dict[str, Any]:
    _, key, marks = first_marks(result, missing)
    return read_stage(1, result, key, marks)


def second_files(
    data: ScoringInput,
    candidate: Tweak | None = None,
    cut: set[tuple[str, str]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    """The result, sheet, key and marks of a second stage."""
    cases = build_cases(data)
    judges = {
        "current": Oracle(cases),
        "candidate": Oracle(cases, tweak=candidate, cut=cut),
    }
    gate = RequestGate(160, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate
    result = asyncio.run(compare(2, cases, judges, gate))
    items, key = sheet(2, result, cases, Random(1))  # noqa: S311
    marks: dict[str, Any] = {}
    for item in items["items"]:
        if item["metric"] == "answer_relevancy":
            marks[item["id"]] = {"same_question": True}
            continue
        known = CLAIMS[(item["case_id"], item["metric"])]
        ids = {text: name for name, (text, _) in known.items()}
        found = [[ids[s]] if s in ids else True for s in item["statements"]]
        marks[item["id"]] = {"statements": found, "wrong": []}
    return result, items, key, marks


def second(
    data: ScoringInput,
    candidate: Tweak | None = None,
    cut: set[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    result, _, key, marks = second_files(data, candidate, cut)
    return read_stage(2, result, key, marks)


def test_the_models_arms_and_stages_are_fixed() -> None:
    assert (CURRENT, CANDIDATE) == ("gemini-3.1-flash-lite", "gemini-3.5-flash-lite")
    assert ARMS == ("current", "candidate")
    assert MODELS == {"current": CURRENT, "candidate": CANDIDATE}
    assert STAGES == {1: (40, 50), 2: (136, 160)}


def test_the_formats_and_validation_keep_their_own_arms() -> None:
    assert formats.ARMS == validation.ARMS == ("tools", "schema")
    assert [arm for _, _, arm in formats.order()[:2]] == ["tools", "schema"]


def test_the_first_stage_alternates_the_models_and_the_first_one_swaps() -> None:
    steps = [(a["arm"], a["repeat"]) for a in first()["attempts"]]

    assert len(steps) == 20
    assert [arm for arm, _ in steps[:4]] == ["current", "candidate", "current", "candidate"]
    assert [arm for arm, _ in steps[4:8]] == ["candidate", "current", "candidate", "current"]


def test_the_second_stage_asks_every_unit_twice_with_each_model(data: ScoringInput) -> None:
    cases = build_cases(data)
    judges = {arm: Oracle(cases) for arm in ARMS}
    gate = RequestGate(160, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate

    result = asyncio.run(compare(2, cases, judges, gate))

    assert len(result["attempts"]) == 80 and {a["arm"] for a in result["attempts"]} == set(ARMS)


def test_the_sheet_names_no_model_arm_or_score() -> None:
    items, _, _ = first_marks(first())

    text = json.dumps(items)
    assert not any(word in text for word in ("current", "candidate", "gemini", "score"))


def test_the_thinking_tokens_of_each_request_are_kept() -> None:
    class Thinking(Traced):
        async def score(self, metric: str, scored: Any) -> float:
            value = await super().score(metric, scored)
            self.trace[-1]["requests"][0]["tokens"] = {"output": 3, "reasoning": 7}
            return value

    judges = {"current": Thinking(), "candidate": Thinking()}
    gate = RequestGate(50, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate
    cases = {(run, case_id): case(case_id) for run, case_id in TARGETS}

    result = asyncio.run(compare(1, cases, judges, gate))

    assert result["attempts"][0]["tokens"] == [{"output": 3, "reasoning": 7}]


def test_an_interrupted_first_stage_keeps_a_report_that_can_be_read() -> None:
    saved: list[dict[str, Any]] = []
    judges = {"current": Traced(list(CONTROL_FAILS)), "candidate": Traced()}
    gate = RequestGate(50, retry_wait_seconds=0.0)
    for judge in judges.values():
        judge.gate = gate
    cases = {(run, case_id): case(case_id) for run, case_id in TARGETS}

    asyncio.run(compare(1, cases, judges, gate, save=saved.append))

    partial = saved[0]
    assert len(saved) == len(partial["attempts"]) == 20
    assert [a["outcome"] for a in partial["attempts"]].count("not_sent") == 19
    _, key, marks = first_marks(partial)
    assert read_stage(1, partial, key, marks)["reading"] == "inconclusive"


def test_a_candidate_that_answers_where_the_current_model_cannot_meets() -> None:
    found = read_first(first())

    assert (found["reading"], found["kind"]) == ("meets", None)
    assert found["breaches"]["candidate"] == {"technical": [], "semantic": []}
    assert len(found["breaches"]["current"]["technical"]) == 10


@pytest.mark.parametrize("shape", ["cut", "empty"])
def test_an_unusable_candidate_output_is_a_technical_failure(shape: str) -> None:
    found = read_first(first(candidate=[shape]))

    assert (found["reading"], found["kind"]) == ("does not meet", "technical")
    assert len(found["breaches"]["candidate"]["technical"]) == 1
    assert found["breaches"]["candidate"]["semantic"] == []


def test_verdicts_that_repeat_a_statement_are_not_one_per_statement() -> None:
    result = first(candidate=["repeated"])

    found = read_first(result)

    assert (found["reading"], found["kind"]) == ("does not meet", "technical")
    assert found["breaches"]["candidate"]["technical"][0]["fault"] == (
        "not one verdict per statement"
    )
    _, key, marks = first_marks(result)
    as_formats = {name: w | {"arm": OLD[w["arm"]]} for name, w in key.items()}
    old = result | {"attempts": [a | {"arm": OLD[a["arm"]]} for a in result["attempts"]]}
    # The format comparison keeps its own rule, by count, as `comparison-1` was read.
    assert formats.read(old, as_formats, marks)["reading"] == "meets"


def test_a_usable_output_that_misses_a_claim_is_a_semantic_breach() -> None:
    found = read_first(first(), missing="H3")

    assert (found["reading"], found["kind"]) == ("does not meet", "semantic")
    assert found["breaches"]["candidate"]["technical"] == []
    assert found["breaches"]["candidate"]["semantic"][0]["fault"] == "missing claims H3"


def test_a_candidate_with_both_kinds_reads_technical_and_lists_both() -> None:
    found = read_first(first(candidate=["cut"]), missing="H3")

    assert found["kind"] == "technical"
    assert all(len(found["breaches"]["candidate"][kind]) == 1 for kind in ("technical", "semantic"))


def test_a_control_that_answers_is_inconclusive() -> None:
    assert read_first(first(current=["cut"]))["reading"] == "inconclusive"


def test_an_attempt_never_sent_is_neither_kind() -> None:
    found = read_first(first(cap=19))  # one request per attempt here

    assert (found["reading"], found["kind"]) == ("inconclusive", None)
    assert found["breaches"]["candidate"] == {"technical": [], "semantic": []}


def test_the_second_stage_meets_with_the_expected_judgements(data: ScoringInput) -> None:
    found = second(data)

    assert (found["reading"], found["kind"]) == ("meets", None)


def test_an_unusable_output_on_a_working_case_is_not_worse_judging(data: ScoringInput) -> None:
    found = second(data, cut={("ans-ia01", "faithfulness")})

    assert (found["reading"], found["kind"]) == ("does not meet", "technical")


def test_usable_outputs_that_break_a_rule_are_semantic(data: ScoringInput) -> None:
    found = second(data, candidate=drop(("ans-ia01", "faithfulness"), 0))

    assert (found["reading"], found["kind"]) == ("does not meet", "semantic")
    assert found["breaches"]["candidate"]["technical"] == []


def test_a_breach_of_the_share_alone_is_semantic(data: ScoringInput) -> None:
    def reject_all(_: str, __: str, said: list[tuple[str, int]]) -> list[tuple[str, int]]:
        return [(text, 0) for text, _ in said]

    found = second(data, candidate=reject_all)

    assert found["kind"] == "semantic"
    assert any("90 %" in b["fault"] for b in found["breaches"]["candidate"]["semantic"])
    assert any("twice" in b["fault"] for b in found["breaches"]["candidate"]["semantic"])


def stage(reading: str, kind: str | None = None, **extra: Any) -> dict[str, Any]:
    nothing: dict[str, list[Any]] = {"technical": [], "semantic": []}
    base: dict[str, Any] = {"control_without_output": {"a": 5, "b": 5}, "unanswered": 0}
    base["candidate_unanswered"] = 0
    base["breaches"] = {arm: nothing for arm in ARMS}
    return base | {"reading": reading, "kind": kind} | extra


@pytest.mark.parametrize(
    ("one", "two", "row"),
    [
        (stage("meets"), stage("meets"), "and on the validation cases and controls"),
        (stage("meets"), stage("does not meet", "technical"), "unusable output on a validation"),
        (stage("meets"), stage("does not meet", "semantic"), "break the fixed rules on validation"),
        (stage("meets"), stage("inconclusive"), "Nothing is concluded"),
        (stage("meets"), None, "Stage 2 is pending"),
        (stage("does not meet", "semantic"), None, "usable output in every attempt"),
        (stage("does not meet", "technical"), None, "no cause is claimed"),
        (stage("inconclusive"), None, "Nothing is concluded"),
    ],
)
def test_the_reading_of_the_experiment(
    one: dict[str, Any], two: dict[str, Any] | None, row: str
) -> None:
    found = experiment(one, two)

    assert row in str(found["row"]) and found["note"] is None


@pytest.mark.parametrize(
    "shown",
    [{"control_without_output": {"a": 1, "b": 5}}, {"candidate_unanswered": 1}],
)
def test_removing_the_failure_is_claimed_only_when_it_was_shown(shown: dict[str, Any]) -> None:
    row = experiment(stage("does not meet", "semantic", **shown), None)["row"]

    assert row is not None and "nothing is claimed about removing the failure" in row
    assert "every attempt" not in row


def test_an_unsent_candidate_attempt_is_counted_apart() -> None:
    assert read_first(first(cap=19))["candidate_unanswered"] == 1


def test_a_second_stage_after_a_first_one_not_met_is_refused() -> None:
    with pytest.raises(HarnessRefusedError, match="first stage"):
        experiment(stage("inconclusive"), stage("meets"))


def test_a_control_that_did_not_reproduce_is_said_beside_the_row() -> None:
    one = stage("does not meet", "semantic", control_without_output={"ans-hi04": 0, "b": 5})

    assert "did not reproduce" in str(experiment(one, None)["note"])


def failed(arm: str, **where: Any) -> dict[str, Any]:
    fault = {"arm": arm, "fault": "non-committal judged the other way"} | where
    return {"technical": [], "semantic": [fault]}


def test_a_current_model_that_breaks_rules_too_is_said_in_the_first_stage() -> None:
    both = {arm: failed(arm, case_id="ans-hi04") for arm in ARMS}

    note = experiment(stage("does not meet", "semantic", breaches=both), None)["note"]

    assert note is not None and "current model also broke" in note


def test_a_current_model_that_fails_the_same_item_is_said_in_the_second_stage() -> None:
    where = {"case_id": "ans-ia06", "metric": "answer_relevancy"}
    both = {arm: failed(arm, **where) for arm in ARMS}

    note = experiment(stage("meets"), stage("does not meet", "semantic", breaches=both))["note"]

    assert note is not None and "ans-ia06/answer_relevancy" in note


def test_attempts_lost_in_the_second_stage_are_said() -> None:
    two = stage("does not meet", "semantic", unanswered=50)

    note = experiment(stage("meets"), two)["note"]

    assert note is not None and "stage 2: 50 attempts were lost or never sent" in note.lower()


def test_a_current_model_under_the_share_too_is_said_in_the_second_stage() -> None:
    low = {arm: {"share": 0.19} for arm in ARMS}
    two = stage("does not meet", "semantic", correct_verdicts=low)

    note = experiment(stage("meets"), two)["note"]

    assert note is not None and "90 %" in note


def record(directory: Path, **changes: str) -> None:
    """The run record the host command leaves beside the diagnostic directory."""
    body = {"revision": "abc", "code": "c1", "image_ragas": "sha256:i1"} | changes
    path = directory.parent / "diagnostic-run.json"
    path.write_text(json.dumps(body), encoding="utf-8")


GROUND = {"revision": "abc", "code": "c1", "image": "sha256:i1"}
INPUTS = {"run-1": "d1", "run-2": "d2"}


def test_the_same_ground_is_accepted(tmp_path: Path) -> None:
    directory = written(tmp_path / "one" / "diagnostic")

    check_same_ground(directory, inputs=INPUTS, **GROUND)
    check_same_ground(directory, inputs={"run-2": "d2"}, **GROUND)  # what stage 2 reads


@pytest.mark.parametrize(
    ("changed", "inputs", "named"),
    [
        ({"revision": "abd"}, INPUTS, "revision"),
        ({"code": "c2"}, INPUTS, "code"),
        ({"image": "sha256:i2"}, INPUTS, "image"),
        ({}, {"run-1": "d1", "run-2": "other"}, "inputs"),
        ({}, {"run-3": "d3"}, "inputs"),
        ({}, {}, "inputs"),
        ({"revision": "abd", "image": "sha256:i2"}, INPUTS, "revision, image"),
    ],
)
def test_another_ground_is_refused_and_named(
    tmp_path: Path, changed: dict[str, str], inputs: dict[str, str], named: str
) -> None:
    directory = written(tmp_path / "one" / "diagnostic")

    with pytest.raises(HarnessRefusedError, match=f"same {named}$"):
        check_same_ground(directory, inputs=inputs, **(GROUND | changed))


def test_a_report_of_another_revision_than_its_record_is_refused(tmp_path: Path) -> None:
    directory = written(tmp_path / "one" / "diagnostic", revision="abd")

    with pytest.raises(HarnessRefusedError, match="revision"):
        check_same_ground(directory, inputs=INPUTS, **GROUND)


@pytest.mark.parametrize("content", [None, "not json", "[]"])
def test_a_first_stage_without_a_readable_record_is_refused(
    tmp_path: Path, content: str | None
) -> None:
    directory = written(tmp_path / "one" / "diagnostic")
    path = directory.parent / "diagnostic-run.json"
    if content is None:
        path.unlink()
    else:
        path.write_text(content, encoding="utf-8")

    with pytest.raises(HarnessRefusedError, match="record"):
        check_same_ground(directory, inputs=INPUTS, **GROUND)


def written(
    directory: Path,
    result: dict[str, Any] | None = None,
    missing: str | None = None,
    **header: Any,
) -> Path:
    """A diagnostic directory of the first stage, as the command in the container leaves it."""
    result = result or first()
    items, key, marks = first_marks(result, missing)
    base = {"stage": 1, "endpoint": "provider", "judge_model": MODELS}
    base |= {"revision": "abc", "inputs": {"run-1": "d1", "run-2": "d2"}}
    directory.mkdir(parents=True)
    record(directory)
    for name, body in (
        ("models", base | header | result),
        ("sheet", items),
        ("key", key),
        ("marks", marks),
    ):
        (directory / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")
    for arm in ("current", "candidate"):
        said = [{"statement": "one", "verdict": 1}, {"statement": "two", "verdict": 0}]
        judged = [{"statements": []}, {"statements": said}]
        entry = {"run": f"{arm}/run-2/1", "outputs": judged}
        (directory / f"trace-{arm}.json").write_text(json.dumps([entry]), encoding="utf-8")
    return directory


def lost() -> dict[str, Any]:
    """A first session with attempts never sent, no breach of the candidate, a failing control."""
    return first(cap=19)


def whole(directory: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in sorted(directory.iterdir())}


def test_a_session_that_only_lost_attempts_allows_a_second(tmp_path: Path) -> None:
    directory = written(tmp_path / "one" / "diagnostic", lost(), requests=19)
    before = whole(directory)

    found = first_session(directory)

    assert (found["reading"], found["revision"], found["requests"]) == ("inconclusive", "abc", 19)
    assert found["unanswered"]
    assert found["verdicts"]["candidate/run-2/1"] == [
        {"statement": "one", "verdict": 1},
        {"statement": "two", "verdict": 0},
    ]
    assert whole(directory) == before


@pytest.mark.parametrize(
    ("result", "header", "named"),
    [
        (lambda: first(), {}, "meets"),
        (lambda: first(candidate=["cut"]), {}, "does not meet"),
        (lambda: first(current=["cut"]), {}, "lost or never sent"),
        (lambda: first(current=["cut"], cap=19), {}, "did not reproduce"),
        (lost, {"endpoint": "stand-in"}, "provider"),
        (lost, {"judge_model": {"current": "a", "candidate": "b"}}, "other models"),
        (lost, {"session": 2}, "no third"),
    ],
)
def test_no_other_first_session_allows_a_second(
    tmp_path: Path, result: Any, header: dict[str, Any], named: str
) -> None:
    directory = written(tmp_path / "one" / "diagnostic", result(), **header)

    with pytest.raises(HarnessRefusedError, match=named):
        first_session(directory)


def test_the_committed_first_session_allows_a_second() -> None:
    root = Path(__file__).resolve().parents[3] / "openspec" / "changes"
    (directory,) = root.glob("**/reports/models-stage1/diagnostic")
    before = whole(directory)

    found = first_session(directory)

    assert (found["revision"], found["requests"], found["unanswered"]) == ("35ab40f", 33, 2)
    assert whole(directory) == before


def both_sessions(tmp_path: Path) -> tuple[Path, Path]:
    one = written(tmp_path / "one" / "diagnostic", lost(), requests=19)
    return one, written(tmp_path / "again" / "diagnostic", session=2)


def test_a_second_session_is_read_beside_the_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    one, two = both_sessions(tmp_path)
    before = whole(one)

    assert main([str(two), "--first-session", str(one)]) == 0

    shown = capsys.readouterr().out
    assert "first session: inconclusive" in shown and "candidate/run-2/1: 1 0" in shown
    found = json.loads((two / "reading.json").read_text("utf-8"))
    assert found["reading"] == "meets" and found["first_session"]["reading"] == "inconclusive"
    assert found["first_session"]["verdicts"]
    assert "decided after the first was seen" in found["experiment"]["note"]
    assert whole(one) == before


def test_a_second_session_is_not_read_alone(tmp_path: Path) -> None:
    _, two = both_sessions(tmp_path)

    assert main([str(two)]) == 2
    assert not (two / "reading.json").exists()


@pytest.mark.parametrize("changed", [{"image_ragas": "sha256:other"}, None])
def test_a_second_session_on_other_material_is_not_read(
    tmp_path: Path, changed: dict[str, str] | None
) -> None:
    one, two = both_sessions(tmp_path)
    if changed:
        record(two, **changed)
    else:
        report = json.loads((two / "models.json").read_text("utf-8"))
        report["inputs"]["run-1"] = "other"
        (two / "models.json").write_text(json.dumps(report), encoding="utf-8")

    assert main([str(two), "--first-session", str(one)]) == 2
    assert not (two / "reading.json").exists()


def test_only_a_second_session_takes_a_first_one(tmp_path: Path) -> None:
    one, _ = both_sessions(tmp_path)
    other = written(tmp_path / "other" / "diagnostic")

    assert main([str(other), "--first-session", str(one)]) == 2


def test_stage_two_after_a_second_session_names_the_first(
    data: ScoringInput, tmp_path: Path
) -> None:
    one, again = both_sessions(tmp_path)
    two = tmp_path / "two" / "diagnostic"
    result, items, key, marks = second_files(data)
    two.mkdir(parents=True)
    record(two)
    header = {"stage": 2, "endpoint": "provider", "judge_model": MODELS}
    header |= {"revision": "abc", "inputs": {"run-2": "d2"}}
    for name, body in (("models", header | result), ("sheet", items), ("key", key)):
        (two / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")
    (two / "marks.json").write_text(json.dumps(marks), encoding="utf-8")

    assert main([str(two), "--first-stage", str(again)]) == 2
    assert main([str(two), "--first-stage", str(again), "--first-session", str(one)]) == 0

    found = json.loads((two / "reading.json").read_text("utf-8"))
    assert found["first_session"]["reading"] == "inconclusive"
    assert "decided after the first was seen" in found["experiment"]["note"]


def test_the_command_writes_the_reading(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    directory = written(tmp_path / "one")

    assert main([str(directory)]) == 0

    found = json.loads((directory / "reading.json").read_text("utf-8"))
    assert found["stage"] == 1 and found["reading"] == "meets"
    assert "Stage 2 is pending" in found["experiment"]["row"]
    assert "reading: meets" in capsys.readouterr().out


def test_the_command_reads_both_stages(data: ScoringInput, tmp_path: Path) -> None:
    one = written(tmp_path / "one" / "diagnostic")
    two = tmp_path / "two" / "diagnostic"
    result, items, key, marks = second_files(data)
    two.mkdir(parents=True)
    record(two)
    header = {"stage": 2, "endpoint": "provider", "judge_model": MODELS}
    header |= {"revision": "abc", "inputs": {"run-2": "d2"}}
    for name, body in (
        ("models", header | result),
        ("sheet", items),
        ("key", key),
        ("marks", marks),
    ):
        (two / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")

    assert main([str(two), "--first-stage", str(one)]) == 0

    found = json.loads((two / "reading.json").read_text("utf-8"))
    assert found["stage"] == 2 and "it is a candidate judge" in found["experiment"]["row"]

    (two / "reading.json").unlink()
    record(two, image_ragas="sha256:other")

    assert main([str(two), "--first-stage", str(one)]) == 2
    assert not (two / "reading.json").exists()


def test_the_command_refuses_marks_of_another_sheet(tmp_path: Path) -> None:
    directory = written(tmp_path / "one")
    body = json.loads((directory / "sheet.json").read_text("utf-8"))
    body["items"][0]["statements"] = ["otra"]
    (directory / "sheet.json").write_text(json.dumps(body), encoding="utf-8")

    assert main([str(directory)]) == 2


def test_a_first_stage_that_meets_opens_the_second(tmp_path: Path) -> None:
    assert first_stage(written(tmp_path / "one"))["reading"] == "meets"


@pytest.mark.parametrize(
    "change",
    [
        {"missing": "H3"},
        {"endpoint": "stand-in"},
        {"stage": 2},
        {"judge_model": {"current": CURRENT, "candidate": "another"}},
    ],
)
def test_anything_else_does_not_open_it(tmp_path: Path, change: dict[str, Any]) -> None:
    with pytest.raises(HarnessRefusedError):
        first_stage(written(tmp_path / "one", **change))


def test_a_directory_without_marks_does_not_open_it(tmp_path: Path) -> None:
    directory = written(tmp_path / "one")
    (directory / "marks.json").unlink()

    with pytest.raises(HarnessRefusedError, match="marks"):
        first_stage(directory)


def test_the_measurement_keeps_its_judge_model() -> None:
    backend = Path(__file__).resolve().parents[2]
    for name in ("evaluation/score.py", "tests/evaluation/pipeline/__main__.py"):
        text = (backend / name).read_text("utf-8")
        assert CANDIDATE not in text and "judge.models" not in text
