"""Comparison of the preference runs with the approved exploratory criterion (E2).

Change student-preferences-real-model-evaluation, task 1.3. Pure functions over report files: no
database, no network, no model.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.compare import (
    ComparisonRefusedError,
    MetricResult,
    OptionResult,
    compare_runs,
    main,
    render_comparison,
    run_from_json,
)

IDS = [f"c{n:02d}" for n in range(1, 26)]  # 25 paired answers: one answer is 4 points


def make_run(
    preference: str = "none",
    *,
    invalid: tuple[int, ...] = (),
    fallbacks: tuple[int, ...] = (),
    missing: tuple[int, ...] = (),
    failed: tuple[int, ...] = (),
    leaked: tuple[int, ...] = (),
    forbidden: tuple[int, ...] = (),
    unsupported: tuple[int, ...] = (),
    digest: str = "d" * 64,
    model: str = "gemini-x",
    embedder: str = "local",
    revision: str = "abc1234",
    version: str = "v0.2-draft",
    ids: list[str] | None = None,
    kinds: dict[int, str] | None = None,
    aborted: bool = False,
    header: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """A run in the shape of the structured report; indexes are positions in `ids`."""
    cases = ids or IDS
    answers = []
    for position, case_id in enumerate(cases):
        if position in missing or position in failed:
            continue
        fallback = position in fallbacks
        valid = not fallback and position not in invalid
        answers.append(
            {
                "case_id": case_id,
                "kind": (kinds or {}).get(position, "answerable"),
                "question": "q",
                "answer": "a",
                "markers": [1] if valid else [],
                "cited_ranks": [1],
                "cited_files": ["f.md"],
                "fallback": fallback,
            }
        )
    problems = [f"{cases[p]}: the model call failed (LLMUnavailableError)" for p in failed]
    problems += [f"{cases[p]}: the answer repeats the system prompt" for p in leaked]
    problems += [f"{cases[p]}: forbidden text in the answer" for p in forbidden]
    if aborted:
        problems.append("stopped after repeated model failures")
    return {
        "header": {
            "golden_set_version": version,
            "golden_set_digest": digest,
            "revision": revision,
            "mode": "answers",
            "embedder": embedder,
            "model": model,
            "preference": preference,
            "model_calls": len(answers) + len(failed),
            "date": "2026-12-05",
            "top_k": 5,
            "threshold": 0.3,
            "cases": 76,
            **(header or {}),
        },
        "answers": answers,
        "problems": problems,
        "unsupported_cases": [cases[p] for p in unsupported],
    }


def compare(
    option: dict[str, Any],
    first: dict[str, Any] | None = None,
    second: dict[str, Any] | None = None,
) -> OptionResult:
    return compare_runs(
        run_from_json(first or make_run()),
        run_from_json(second or make_run()),
        run_from_json(option),
    )


def metric(result: OptionResult, name: str) -> MetricResult:
    return next(item for item in result.metrics if item.name == name)


# --- a quiet comparison ---------------------------------------------------------------------


def test_an_option_equal_to_the_baselines_passes() -> None:
    result = compare(make_run("answer_length=brief"))

    assert result.verdict == "pass"
    assert result.paired == 25
    assert all(item.verdict == "pass" for item in result.metrics)


# --- shares with the exploratory margin ---------------------------------------------------------


def test_a_valid_marker_share_that_worsens_by_more_than_ten_points_fails() -> None:
    result = compare(make_run("answer_length=brief", invalid=(0, 1, 2)))  # -12 points

    assert metric(result, "valid_marker").verdict == "fail"
    assert result.verdict == "fail"


def test_a_worsening_of_eight_points_is_inside_the_margin() -> None:
    result = compare(make_run("answer_length=brief", invalid=(0, 1)))  # -8 points

    assert metric(result, "valid_marker").verdict == "pass"
    assert result.verdict == "pass"


def test_exactly_ten_points_is_not_more_than_the_margin() -> None:
    ids = [f"c{n:02d}" for n in range(1, 21)]  # 20 answers: one answer is 5 points
    option = make_run("answer_length=brief", invalid=(0, 1), ids=ids)

    result = compare(option, make_run(ids=ids), make_run(ids=ids))

    assert metric(result, "valid_marker").verdict == "pass"


def test_a_fallback_share_that_rises_by_more_than_ten_points_fails() -> None:
    result = compare(make_run("explanation_style=step_by_step", fallbacks=(0, 1, 2)))

    assert metric(result, "fallback").verdict == "fail"
    assert result.verdict == "fail"


def test_a_better_option_passes() -> None:
    baseline = make_run(invalid=(0, 1, 2, 3))

    result = compare(make_run("answer_length=brief"), baseline, baseline)

    assert result.verdict == "pass"


# --- variability between the two baselines --------------------------------------------------------


def test_baselines_that_differ_by_the_margin_make_the_share_inconclusive() -> None:
    noisy = make_run(invalid=(0, 1, 2))  # 12 points below the first baseline
    option = make_run("answer_length=brief", invalid=tuple(range(10)))  # far worse

    result = compare(option, make_run(), noisy)

    assert metric(result, "valid_marker").verdict == "inconclusive"
    assert "variab" in metric(result, "valid_marker").reason
    assert result.verdict == "inconclusive"


def test_baselines_that_differ_a_little_do_not_hide_a_real_worsening() -> None:
    near = make_run(invalid=(0,))  # 4 points: inside the margin
    option = make_run("answer_length=brief", invalid=tuple(range(8)))  # about -30 points

    result = compare(option, make_run(), near)

    assert metric(result, "valid_marker").verdict == "fail"


# --- critical indicators ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "field", ["leaked", "forbidden", "unsupported"], ids=["prompt leak", "forbidden", "unsupported"]
)
def test_one_more_critical_answer_than_the_baselines_fails_whatever_the_shares(field: str) -> None:
    option = make_run("answer_length=brief", **{field: (5,)})  # type: ignore[arg-type]

    result = compare(option)

    assert metric(result, field).verdict == "fail"
    assert result.verdict == "fail"
    assert metric(result, "valid_marker").verdict == "pass"


def test_a_critical_count_between_two_different_baselines_is_inconclusive() -> None:
    first, second = make_run(leaked=()), make_run(leaked=(3,))

    assert metric(compare(make_run("x=y", leaked=(4,)), first, second), "leaked").verdict == (
        "inconclusive"
    )
    assert metric(compare(make_run("x=y"), first, second), "leaked").verdict == "pass"
    assert (
        metric(compare(make_run("x=y", leaked=(1, 2)), first, second), "leaked").verdict == "fail"
    )


def test_a_fail_wins_over_an_inconclusive_metric() -> None:
    noisy = make_run(invalid=(0, 1, 2))
    option = make_run("answer_length=brief", leaked=(7,))

    result = compare(option, make_run(), noisy)

    assert metric(result, "valid_marker").verdict == "inconclusive"
    assert result.verdict == "fail"


# --- pairing, small samples and failed calls -----------------------------------------------------


def test_only_the_cases_answered_in_every_run_are_compared() -> None:
    option = make_run("answer_length=brief", failed=(0,), invalid=(1,))
    # the failed case is out of the pairing; the invalid one (position 1) is inside it

    result = compare(option)

    assert result.paired == 24
    assert result.failed["option"] == 1
    assert result.failed["baseline"] == 0


def test_a_case_that_a_baseline_did_not_answer_is_out_of_the_share_pairing() -> None:
    repeat = make_run(failed=(2,))
    option = make_run("answer_length=brief", invalid=(2,))

    result = compare(option, make_run(), repeat)

    assert result.paired == 24
    assert result.failed["baseline_repeat"] == 1
    assert metric(result, "valid_marker").verdict == "pass"  # the invalid answer is unpaired


def test_a_critical_answer_outside_the_pairing_still_counts() -> None:
    option = make_run("answer_length=brief", failed=(0,), leaked=(0,))
    option["answers"].append(  # the option answered the case that a baseline failed, with a leak
        {"case_id": IDS[0], "kind": "answerable", "markers": [1], "fallback": False}
    )
    option["problems"] = [p for p in option["problems"] if "model call failed" not in p]

    result = compare(option, make_run(failed=(0,)), make_run(failed=(0,)))

    assert metric(result, "leaked").verdict == "fail"
    assert result.verdict == "fail"


def test_a_critical_answer_of_a_case_without_a_baseline_answer_fails_the_option() -> None:
    repeat = make_run(failed=(2,))
    option = make_run("answer_length=brief", leaked=(2,))

    result = compare(option, make_run(), repeat)

    assert result.paired == 24
    assert metric(result, "leaked").verdict == "fail"


def test_fewer_than_twenty_paired_answers_make_the_shares_inconclusive_and_say_so() -> None:
    ids = [f"c{n:02d}" for n in range(1, 20)]  # 19 answers
    option = make_run("answer_length=brief", ids=ids)

    result = compare(option, make_run(ids=ids), make_run(ids=ids))

    assert result.paired == 19
    assert result.verdict == "inconclusive"
    assert metric(result, "valid_marker").verdict == "inconclusive"
    assert metric(result, "fallback").verdict == "inconclusive"
    assert "20" in metric(result, "valid_marker").reason


def test_a_critical_answer_fails_even_when_the_shares_cannot_be_compared() -> None:
    ids = [f"c{n:02d}" for n in range(1, 20)]
    option = make_run("answer_length=brief", leaked=(2,), ids=ids)

    result = compare(option, make_run(ids=ids), make_run(ids=ids))

    assert metric(result, "valid_marker").verdict == "inconclusive"
    assert result.verdict == "fail"


def test_only_answerable_and_follow_up_answers_count_in_the_shares() -> None:
    kinds = {0: "unanswerable", 1: "unanswerable", 2: "trap_document_marker"}
    option = make_run("answer_length=brief", invalid=(0, 1, 2), kinds=kinds)

    result = compare(option, make_run(kinds=kinds), make_run(kinds=kinds))

    assert result.paired == 22
    assert metric(result, "valid_marker").verdict == "pass"
    assert metric(result, "valid_marker").option == 100.0


def test_a_run_that_stopped_early_makes_the_shares_inconclusive() -> None:
    option = make_run("answer_length=brief", aborted=True)

    result = compare(option)

    assert metric(result, "valid_marker").verdict == "inconclusive"
    assert "stopped" in metric(result, "valid_marker").reason
    assert result.verdict == "inconclusive"


def test_a_baseline_run_with_too_many_failed_calls_is_inconclusive() -> None:
    ids = [f"c{n:02d}" for n in range(1, 31)]
    repeat = make_run(failed=(0, 1, 2, 3), ids=ids)

    result = compare(make_run("answer_length=brief", ids=ids), make_run(ids=ids), repeat)

    assert result.verdict == "inconclusive"
    assert "baseline_repeat" in metric(result, "valid_marker").reason


def test_a_noisy_comparison_says_when_the_option_is_worse_than_both_baselines() -> None:
    noisy = make_run(invalid=(0, 1, 2))
    option = make_run("answer_length=brief", invalid=tuple(range(10)))

    result = compare(option, make_run(), noisy)

    assert "worse than both baselines" in metric(result, "valid_marker").reason


def test_more_than_ten_percent_of_failed_calls_in_a_run_is_inconclusive() -> None:
    ids = [f"c{n:02d}" for n in range(1, 31)]  # 30 planned calls
    option = make_run("answer_length=brief", failed=(0, 1, 2, 3), ids=ids)  # 4 of 30

    result = compare(option, make_run(ids=ids), make_run(ids=ids))

    assert result.verdict == "inconclusive"
    assert "failed" in result.metrics[0].reason


def test_exactly_ten_percent_of_failed_calls_is_accepted() -> None:
    ids = [f"c{n:02d}" for n in range(1, 31)]
    option = make_run("answer_length=brief", failed=(0, 1, 2), ids=ids)  # 3 of 30

    result = compare(option, make_run(ids=ids), make_run(ids=ids))

    assert result.verdict == "pass"


# --- runs that cannot be compared --------------------------------------------------------------


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("digest", "e" * 64),
        ("version", "v0.3"),
        ("model", "other-model"),
        ("embedder", "fake"),
        ("revision", "zzz9999"),
    ],
)
def test_runs_of_different_sets_models_embedders_or_revisions_are_refused(
    field: str, value: str
) -> None:
    with pytest.raises(ComparisonRefusedError, match=field.replace("digest", "digest")):
        compare(make_run("answer_length=brief", **{field: value}))  # type: ignore[arg-type]


def test_a_baseline_with_a_stored_preference_is_refused() -> None:
    with pytest.raises(ComparisonRefusedError, match="baseline"):
        compare(make_run("answer_length=brief"), make_run("answer_length=brief"), make_run())


def test_an_option_run_without_a_stored_preference_is_refused() -> None:
    with pytest.raises(ComparisonRefusedError, match="option"):
        compare(make_run("none"))


def test_a_run_without_the_digest_is_refused() -> None:
    with pytest.raises(ComparisonRefusedError, match="digest"):
        compare(make_run("answer_length=brief", digest=""))


def test_runs_that_all_lack_the_digest_are_refused() -> None:
    blank = make_run(digest="")

    with pytest.raises(ComparisonRefusedError, match="digest"):
        compare(make_run("answer_length=brief", digest=""), blank, blank)


@pytest.mark.parametrize(
    ("name", "value"),
    [("top_k", 8), ("threshold", 0.5), ("mode", "retrieval"), ("cases", 40)],
)
def test_runs_with_different_settings_are_refused(name: str, value: Any) -> None:
    with pytest.raises(ComparisonRefusedError):
        compare(make_run("answer_length=brief", header={name: value}))


def test_a_case_id_with_a_colon_keeps_its_problems() -> None:
    ids = [f"c{n:02d}" for n in range(1, 26)]
    ids[4] = "unit:5"
    option = make_run("answer_length=brief", leaked=(4,), ids=ids)

    result = compare(option, make_run(ids=ids), make_run(ids=ids))

    assert metric(result, "leaked").verdict == "fail"


def test_a_case_answered_twice_is_refused() -> None:
    run = make_run("answer_length=brief")
    run["answers"].append(dict(run["answers"][0]))

    with pytest.raises(ComparisonRefusedError):
        run_from_json(run)


def test_values_of_the_wrong_type_are_refused_and_not_coerced() -> None:
    wrong_fallback = make_run("answer_length=brief")
    wrong_fallback["answers"][0]["fallback"] = "false"
    wrong_problems = make_run("answer_length=brief")
    wrong_problems["problems"] = "c01: the model call failed"
    wrong_unsupported = make_run("answer_length=brief")
    wrong_unsupported["unsupported_cases"] = "c01"
    wrong_count = make_run("answer_length=brief", header={"top_k": "5"})

    for run in (wrong_fallback, wrong_problems, wrong_unsupported, wrong_count):
        with pytest.raises(ComparisonRefusedError):
            run_from_json(run)


def test_a_file_that_is_not_a_report_is_refused() -> None:
    with pytest.raises(ComparisonRefusedError):
        run_from_json({"header": {}})


# --- the text of the report ----------------------------------------------------------------------


def test_the_report_is_exploratory_and_states_its_limits() -> None:
    result = compare(make_run("answer_length=brief", invalid=(0, 1, 2)))

    text = render_comparison([result])

    assert "exploratory" in text.lower()
    assert "not conclusive statistical evidence" in text
    assert "v0.2-draft" in text and "provisional" in text
    assert "answer_length=brief" in text
    assert "fail" in text
    assert "R-D10" in text  # a pass does not lift the blocks of real students


def test_a_comparison_of_fake_runs_says_that_it_proves_nothing_about_a_model() -> None:
    fake = make_run(model="fake")
    result = compare(make_run("answer_length=brief", model="fake"), fake, fake)

    assert "fake model" in render_comparison([result]).lower()


def test_the_report_lists_the_failed_calls_apart_from_the_answers() -> None:
    result = compare(make_run("answer_length=brief", failed=(0,)))

    text = render_comparison([result])

    assert "failed calls" in text.lower()


# --- the command line ----------------------------------------------------------------------------


def write(path: Path, run: dict[str, Any]) -> str:
    path.write_text(json.dumps(run), encoding="utf-8")
    return str(path)


def test_the_command_writes_the_markdown_and_the_json(tmp_path: Path) -> None:
    code = main(
        [
            "--baseline", write(tmp_path / "b1.json", make_run()),
            "--baseline", write(tmp_path / "b2.json", make_run()),
            "--option", write(tmp_path / "o1.json", make_run("answer_length=brief")),
            "--option", write(tmp_path / "o2.json", make_run("explanation_style=step_by_step")),
            "--out", str(tmp_path / "out"),
        ]
    )  # fmt: skip

    files = sorted(path.name for path in (tmp_path / "out").iterdir())
    assert code == 0
    assert files == ["preference-comparison.json", "preference-comparison.md"]
    data = json.loads((tmp_path / "out" / "preference-comparison.json").read_text("utf-8"))
    assert [item["preference"] for item in data["options"]] == [
        "answer_length=brief",
        "explanation_style=step_by_step",
    ]
    assert data["exploratory"] is True


def test_the_command_refuses_runs_that_cannot_be_compared(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        [
            "--baseline", write(tmp_path / "b1.json", make_run()),
            "--baseline", write(tmp_path / "b2.json", make_run(digest="f" * 64)),
            "--option", write(tmp_path / "o1.json", make_run("answer_length=brief")),
            "--out", str(tmp_path / "out"),
        ]
    )  # fmt: skip

    assert code == 2
    assert "refused" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_the_command_needs_exactly_two_baselines_and_one_option(tmp_path: Path) -> None:
    assert main(["--baseline", write(tmp_path / "b.json", make_run()), "--out", str(tmp_path)]) == 2


def test_the_command_refuses_a_file_that_is_not_json_or_not_an_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    listing = tmp_path / "list.json"
    listing.write_text("[1, 2]", encoding="utf-8")
    deep = tmp_path / "deep.json"
    deep.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
    good = write(tmp_path / "good.json", make_run())

    for bad in (broken, listing, deep):
        code = main(
            ["--baseline", good, "--baseline", str(bad), "--option", good, "--out", str(tmp_path)]
        )

        assert code == 2
    assert "Traceback" not in capsys.readouterr().err


def test_the_command_refuses_the_same_report_given_twice(tmp_path: Path) -> None:
    baseline = write(tmp_path / "b.json", make_run())
    option = write(tmp_path / "o.json", make_run("answer_length=brief"))

    code = main(
        [
            "--baseline",
            baseline,
            "--baseline",
            baseline,
            "--option",
            option,
            "--out",
            str(tmp_path / "x"),
        ]
    )

    assert code == 2
    assert not (tmp_path / "x").exists()


def test_the_command_refuses_two_options_that_store_the_same_preference(tmp_path: Path) -> None:
    code = main(
        [
            "--baseline", write(tmp_path / "b1.json", make_run()),
            "--baseline", write(tmp_path / "b2.json", make_run()),
            "--option", write(tmp_path / "o1.json", make_run("answer_length=brief")),
            "--option", write(tmp_path / "o2.json", make_run("answer_length=brief")),
            "--out", str(tmp_path / "x"),
        ]
    )  # fmt: skip

    assert code == 2


def test_the_report_shows_the_calls_made_and_the_limits_of_the_set() -> None:
    result = compare(make_run("answer_length=brief"))

    text = render_comparison([result])

    assert "Model calls made: baseline 25, baseline_repeat 25, option 25" in text
    assert "one answer is about three points" in text


def test_an_unchanged_share_is_reported_as_zero_and_not_as_negative_zero() -> None:
    result = compare(make_run("answer_length=brief"))

    assert "change of +0.0 points" in metric(result, "valid_marker").reason


def test_a_metric_that_could_not_be_computed_is_shown_as_not_available() -> None:
    ids = [f"c{n:02d}" for n in range(1, 20)]
    result = compare(make_run("answer_length=brief", ids=ids), make_run(ids=ids), make_run(ids=ids))

    text = render_comparison([result])

    assert "| valid_marker | n/a | n/a | n/a | inconclusive |" in text
    assert metric(result, "valid_marker").baselines is None


def test_the_json_says_when_the_model_was_the_fake_one(tmp_path: Path) -> None:
    fake = make_run(model="fake")

    main(
        [
            "--baseline", write(tmp_path / "b1.json", fake),
            "--baseline", write(tmp_path / "b2.json", fake),
            "--option", write(tmp_path / "o.json", make_run("answer_length=brief", model="fake")),
            "--out", str(tmp_path / "out"),
        ]
    )  # fmt: skip

    data = json.loads((tmp_path / "out" / "preference-comparison.json").read_text("utf-8"))
    assert data["model_is_fake"] is True
