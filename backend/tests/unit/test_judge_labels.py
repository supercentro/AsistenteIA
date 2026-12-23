from tests.evaluation.judge.labels import contrast

MAPPING = {
    "p1": {"kind": "real", "run": "baseline", "case_id": "a1"},
    "p2": {"kind": "real", "run": "baseline", "case_id": "a1"},
    "p3": {"kind": "real", "run": "baseline", "case_id": "a2"},
    "p4": {"kind": "real", "run": "other", "case_id": "a3"},
    "p5": {"kind": "real", "run": "baseline", "case_id": "a4"},
}


def decisions(**labels: str) -> list[dict[str, str]]:
    return [{"id": key, "label": value} for key, value in labels.items()]


def test_disagreements_in_both_directions_are_listed() -> None:
    table = contrast(
        {"a1": 1.0, "a2": 0.2},
        decisions(p1="supports_alone", p2="does_not_support", p3="supports_jointly"),
        MAPPING,
        run="baseline",
        faithful_at=0.8,
    )
    assert [(r.case_id, r.human_supported, r.agrees) for r in table.rows] == [
        ("a1", False, False),
        ("a2", True, False),
    ]


def test_other_runs_ambiguous_labels_and_unscored_cases_are_left_out() -> None:
    table = contrast(
        {"a3": 1.0, "a4": None},
        decisions(p4="supports_alone", p5="supports_alone", p1="ambiguous"),
        MAPPING,
        run="baseline",
        faithful_at=0.8,
    )
    assert table.rows == []
    assert table.negatives == 0
    assert any("no answer labelled as not supported" in limit for limit in table.limits)
