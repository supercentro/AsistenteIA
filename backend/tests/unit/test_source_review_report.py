"""The summaries of the review: the preparation summary and the final report (design D7)."""

from typing import Any

from tests.evaluation.source_review import report
from tests.evaluation.source_review.evidence import HISTORICAL, RunEvidence


def run(label: str, unsupported: list[str], answers: list[dict[str, Any]]) -> RunEvidence:
    return RunEvidence(label, f"{label}.json", "0" * 64, {}, answers, unsupported, [], [])


def answer(case_id: str, kind: str, ranks: list[int]) -> dict[str, Any]:
    return {"case_id": case_id, "kind": kind, "cited_ranks": ranks, "fallback": not ranks}


def test_the_historical_checks_stop_on_a_difference_in_either_check() -> None:
    runs = [run("baseline", ["a"] * 6, []), run("brief", ["a"] * 5, [])]

    table, problems = report.historical_checks(
        runs, recomputed={"baseline": 6, "brief": 5}, restricted={"baseline": 6, "brief": 4}
    )

    assert table["baseline"]["stored_figure"] == HISTORICAL["baseline"]
    assert problems == [
        "brief: the stored file lists 5, the figure is 6",
        "brief: the recomputed count 5 differs from the stored one restricted to the "
        "reproducible cases 4",
    ]


def test_the_final_report_counts_per_run_group_and_accepted_flag_and_issues_no_verdict() -> None:
    runs = [
        run("brief", [], [answer("c1", "answerable", [1, 2]), answer("c2", "unanswerable", [1])])
    ]
    mapping = {
        "x1": {
            "kind": "real",
            "pair": "brief/c1/1",
            "group": "answerable",
            "accepted": True,
            "filename": "a.md",
            "expected_files": ["a.md"],
        },
        "x2": {
            "kind": "real",
            "pair": "brief/c1/2",
            "group": "answerable",
            "accepted": False,
            "filename": "a.md",
            "expected_files": ["a.md"],
        },
    }

    result = report.final_report(
        runs,
        mapping,
        {"brief/c2/1": "no_claim"},
        final={"x1": "supports_alone"},
        queue={"x2": "disagreement"},
        pending=[],
        historical={},
        confirmation={"supports_alone": "pending_owner"},
        controls={},
        digests={},
    )

    assert result["counts"]["brief"]["answerable"] == {"supports_alone": 1, "ambiguous": 1}
    assert result["counts"]["brief"]["unanswerable"] == {"no_claim": 1}
    assert result["accepted_flag_by_category"]["accepted"] == {"supports_alone": 1}
    assert result["extra_sources"] == [
        {
            "run": "brief",
            "case": "c1",
            "group": "answerable",
            "rank": 2,
            "file_relation": "same file",
            "category": "ambiguous",
        }
    ]
    assert result["verdict"] is None
    assert any("E2" in item for item in result["limits"])


def test_the_markdown_carries_the_limits_and_says_no_verdict_is_issued() -> None:
    result = report.final_report(
        [run("brief", [], [])],
        {},
        {},
        {},
        {},
        [],
        historical={
            "brief": {
                "stored_figure": 6,
                "from_stored_file": 6,
                "recomputed_on_reproducible_cases": 6,
                "stored_restricted_to_them": 6,
            }
        },
        confirmation={},
        controls={},
        digests={},
    )

    text = report.render_markdown(result)

    assert "No verdict is issued" in text
    assert "one family" in text


def test_a_provisional_report_says_so_and_does_not_present_ai_decisions_as_human() -> None:
    result = report.final_report(
        [run("brief", [], [])],
        {},
        {},
        {},
        {},
        [],
        historical={},
        confirmation={"supports_alone": "ai_cross_check_agrees"},
        controls={},
        digests={},
        provenance={
            "decisions_source": "chatgpt (AI-generated, not the owner)",
            "human_validated": False,
        },
    )

    text = report.render_markdown(result)

    assert result["provenance"]["human_validated"] is False
    assert "PROVISIONAL" in text
    assert "not a human validation" in text
    assert "Owner confirmation" not in text


def test_a_report_without_provenance_is_provisional_not_human() -> None:
    result = report.final_report(
        [run("brief", [], [])],
        {},
        {},
        {},
        {},
        [],
        historical={},
        confirmation={},
        controls={},
        digests={},
    )

    assert result["provenance"] == {"decisions_source": "unspecified", "human_validated": False}
    assert "PROVISIONAL" in report.render_markdown(result)
