"""Retrieval compared case by case with a committed reference (change `rag-regression-detection`).

Synthetic reports over a tiny golden set: no database, no embedding model, no provider.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.cases import golden_set_digest
from tests.evaluation.retrieval_regression import main

OK, REGRESSION, REFUSED, REVIEW, INCOMPLETE, UNCALIBRATED = range(6)


def _case(case_id: str, kind: str, expected: str, **more: Any) -> dict[str, Any]:
    values: dict[str, Any] = {"id": case_id, "kind": kind, "subject": "bio", "question": "q?"}
    values["expected"] = {"type": expected}
    if expected == "sources":
        values["expected"]["sources"] = [{"filename": "a.md", "passage_contains": "hoja"}]
    values.update(more)
    return values


@pytest.fixture
def golden(tmp_path: Path) -> Path:
    root = tmp_path / "set"
    (root / "corpus" / "bio").mkdir(parents=True)
    (root / "corpus" / "bio" / "a.md").write_text("La hoja es verde.\n", encoding="utf-8")
    (root / "VERSION").write_text("tiny-1\n", encoding="utf-8")
    cases = [
        _case("a1", "answerable", "sources"),
        _case("a2", "answerable", "sources"),
        _case("u1", "unanswerable", "no_material"),
        _case("n1", "not_enrolled", "denied", student="not_enrolled"),
    ]
    (root / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
    return root


def _outcome(case_id: str, **changes: Any) -> dict[str, Any]:
    observed: dict[str, dict[str, Any]] = {
        "a1": {"kind": "answerable", "hit_rank": 1, "refused": False},
        "a2": {"kind": "answerable", "hit_rank": None, "refused": False},
        "u1": {"kind": "unanswerable", "refused": True, "passed": False},
        "n1": {"kind": "not_enrolled", "denied": True},
    }
    values = {"case_id": case_id, "hit_rank": None, "refused": None, "passed": None}
    values |= {"denied": False, "leaked": False} | observed[case_id] | changes
    return values


def _report(
    golden: Path,
    path: Path,
    changes: dict[str, dict[str, Any]] | None = None,
    *,
    drop: tuple[str, ...] = (),
    stamp: str = "1",
    **header: Any,
) -> Path:
    head: dict[str, Any] = {
        "mode": "retrieval",
        "golden_set_version": "tiny-1",
        "golden_set_digest": golden_set_digest(golden),
        "embedder": "local",
        "embedding_model": "model-a",
        "top_k": 5,
        "threshold": 0.3,
        "revision": stamp,
    }
    outcomes = [
        _outcome(case_id, **(changes or {}).get(case_id, {}))
        for case_id in ("a1", "a2", "u1", "n1")
        if case_id not in drop
    ]
    path.write_text(json.dumps({"header": head | header, "outcomes": outcomes}), encoding="utf-8")
    return path


def _write_reference(golden: Path, tmp_path: Path, *extra: str, **second: Any) -> int:
    first = _report(golden, tmp_path / "r1.json")
    other = _report(golden, tmp_path / "r2.json", stamp="2", **second)
    return main(
        [
            "write-reference",
            "--report",
            str(first),
            "--report",
            str(other),
            "--reference",
            str(tmp_path / "reference.json"),
            "--golden-set",
            str(golden),
            *extra,
        ]
    )


@pytest.fixture
def reference(golden: Path, tmp_path: Path) -> Path:
    assert _write_reference(golden, tmp_path) == OK
    return tmp_path / "reference.json"


def _compare(
    golden: Path,
    reference: Path,
    capsys: pytest.CaptureFixture[str],
    changes: dict[str, dict[str, Any]] | None = None,
    **more: Any,
) -> tuple[int, str]:
    report = _report(golden, reference.parent / "new.json", changes, **more)
    capsys.readouterr()
    code = main(
        [
            "compare",
            "--report",
            str(report),
            "--reference",
            str(reference),
            "--golden-set",
            str(golden),
        ]
    )
    printed = capsys.readouterr()
    return code, printed.out + printed.err


def test_an_equal_report_is_ok(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, text = _compare(golden, reference, capsys)

    assert code == OK and text.startswith("result: ok")


def test_a_lost_source_is_a_regression_even_when_the_hit_rate_rises(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # a1 loses its source; a2 gains one and a new one would keep the aggregate equal or higher
    code, text = _compare(
        golden, reference, capsys, {"a1": {"hit_rank": None}, "a2": {"hit_rank": 1}}
    )

    assert code == REGRESSION
    assert "regression: a1: no accepted source is reached any more" in text
    assert "gain: a2" in text


@pytest.mark.parametrize(
    ("case_id", "change"),
    [
        ("a2", {"refused": True}),
        ("u1", {"passed": True, "refused": False}),
        ("n1", {"denied": False, "refused": False}),
        ("a2", {"denied": True, "refused": None}),
        ("a1", {"leaked": True}),
    ],
    ids=["newly refused", "unanswerable passes", "access not denied", "access denied", "leak"],
)
def test_worse_refusal_access_and_isolation_are_regressions(
    golden: Path,
    reference: Path,
    capsys: pytest.CaptureFixture[str],
    case_id: str,
    change: dict[str, Any],
) -> None:
    code, text = _compare(golden, reference, capsys, {case_id: change})

    assert code == REGRESSION and f"regression: {case_id}:" in text


def test_a_leak_is_a_regression_even_if_the_reference_had_it(
    golden: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    leak = {"a1": {"leaked": True}}
    first = _report(golden, tmp_path / "r1.json", leak)
    second = _report(golden, tmp_path / "r2.json", leak, stamp="2")
    reference = tmp_path / "reference.json"
    args = ["--reference", str(reference), "--golden-set", str(golden)]
    assert main(["write-reference", "--report", str(first), "--report", str(second), *args]) == OK

    code, _ = _compare(golden, reference, capsys, leak)

    assert code == REGRESSION


def test_a_worse_rank_alone_is_for_review(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, text = _compare(golden, reference, capsys, {"a1": {"hit_rank": 3}})

    assert code == REVIEW and "review: a1: rank 1 -> 3" in text


def test_configuration_differences_are_listed_and_the_cases_still_compared(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, text = _compare(
        golden, reference, capsys, top_k=8, threshold=0.5, embedding_model="model-b"
    )

    assert code == OK
    assert "differs: top_k 5 -> 8" in text
    assert "differs: threshold 0.3 -> 0.5" in text
    assert "differs: embedding_model model-a -> model-b" in text


@pytest.mark.parametrize(
    "header",
    [{"golden_set_digest": "0" * 64}, {"embedder": "fake"}, {"mode": "answers"}],
    ids=["another golden set", "another embedder kind", "not a retrieval report"],
)
def test_reports_that_cannot_be_compared_are_refused(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str], header: dict[str, Any]
) -> None:
    code, text = _compare(golden, reference, capsys, **header)

    assert code == REFUSED and "refused:" in text and "result:" not in text


@pytest.mark.parametrize(
    "content",
    ["not json", "[]", "{}", '{"header": {}, "outcomes": []}', "[" * 100_000],
    ids=["text", "list", "empty", "no header", "deeply nested"],
)
def test_a_file_that_is_not_a_report_is_refused(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    broken = reference.parent / "broken.json"
    broken.write_text(content, encoding="utf-8")
    args = ["--reference", str(reference), "--golden-set", str(golden)]

    assert main(["compare", "--report", str(broken), *args]) == REFUSED


def test_a_case_without_outcome_makes_the_run_incomplete_not_a_regression(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, text = _compare(golden, reference, capsys, drop=("a1",))

    assert code == INCOMPLETE
    assert "missing: a1" in text and "regression:" not in text


def test_a_golden_case_that_neither_side_has_is_missing(
    golden: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _write_reference(golden, tmp_path) == OK
    reference = tmp_path / "reference.json"
    stored = json.loads(reference.read_text(encoding="utf-8"))
    stored["outcomes"] = [o for o in stored["outcomes"] if o["case_id"] != "u1"]
    reference.write_text(json.dumps(stored), encoding="utf-8")

    code, text = _compare(golden, reference, capsys, drop=("u1",))

    assert code == INCOMPLETE and "missing: u1" in text


def test_an_observed_loss_beside_a_missing_case_reports_both(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, text = _compare(golden, reference, capsys, {"a1": {"hit_rank": None}}, drop=("u1",))

    assert code == REGRESSION
    assert "result: regression (also incomplete)" in text
    assert "regression: a1:" in text and "missing: u1" in text


def test_a_reference_without_the_repetition_record_is_uncalibrated(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    stored = json.loads(reference.read_text(encoding="utf-8"))
    del stored["repeated"]
    reference.write_text(json.dumps(stored), encoding="utf-8")

    code, text = _compare(golden, reference, capsys)

    assert code == UNCALIBRATED and text.startswith("result: uncalibrated")


def test_unstable_reports_write_no_reference_and_name_the_cases(
    golden: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = _write_reference(golden, tmp_path, changes={"a1": {"hit_rank": 2}})

    assert code == REFUSED
    assert "a1" in capsys.readouterr().err
    assert not (tmp_path / "reference.json").exists()


@pytest.mark.parametrize(
    "second",
    [{"top_k": 8}, {"embedding_model": "model-b"}, {"drop": ("a1",)}],
    ids=["other top-k", "other model", "a case missing"],
)
def test_a_reference_needs_two_complete_runs_of_one_configuration(
    golden: Path, tmp_path: Path, second: dict[str, Any]
) -> None:
    assert _write_reference(golden, tmp_path, **second) == REFUSED
    assert not (tmp_path / "reference.json").exists()


def test_one_report_given_twice_is_not_two_runs(golden: Path, tmp_path: Path) -> None:
    report = _report(golden, tmp_path / "r1.json")
    copy = tmp_path / "copy.json"
    copy.write_bytes(report.read_bytes())
    args = ["--reference", str(tmp_path / "reference.json"), "--golden-set", str(golden)]

    assert main(["write-reference", "--report", str(report), "--report", str(copy), *args]) == 2


def test_a_reference_is_replaced_only_on_request(golden: Path, reference: Path) -> None:
    before = reference.read_bytes()

    assert _write_reference(golden, reference.parent) == REFUSED
    assert reference.read_bytes() == before
    assert _write_reference(golden, reference.parent, "--replace") == OK


@pytest.mark.parametrize(
    ("case_id", "changes"),
    [("a1", {"refused": None, "hit_rank": None}), ("u1", {"passed": None})],
)
def test_a_null_outcome_is_a_gap_and_never_ok(
    golden: Path,
    reference: Path,
    capsys: pytest.CaptureFixture[str],
    case_id: str,
    changes: dict[str, Any],
) -> None:
    code, text = _compare(golden, reference, capsys, {case_id: changes})

    assert code == INCOMPLETE and f"missing: {case_id}" in text


def test_a_leak_in_a_case_nobody_expects_is_a_regression(
    golden: Path, reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report = _report(golden, reference.parent / "new.json")
    body = json.loads(report.read_text(encoding="utf-8"))
    body["outcomes"].append({**body["outcomes"][0], "case_id": "extra", "leaked": True})
    report.write_text(json.dumps(body), encoding="utf-8")
    capsys.readouterr()
    arguments = ["compare", "--report", str(report), "--reference", str(reference)]

    code = main([*arguments, "--golden-set", str(golden)])

    assert code == REGRESSION and "extra: the isolation check failed" in capsys.readouterr().out


def test_a_reference_that_cannot_be_written_is_refused(golden: Path, tmp_path: Path) -> None:
    first = _report(golden, tmp_path / "r1.json")
    other = _report(golden, tmp_path / "r2.json", stamp="2")
    arguments = ["write-reference", "--report", str(first), "--report", str(other)]
    target = tmp_path / "no-such-folder" / "reference.json"

    code = main([*arguments, "--reference", str(target), "--golden-set", str(golden)])

    assert code == REFUSED
