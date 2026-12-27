"""What the RAGAS run produces, pinned before scoring was made engine aware."""

import asyncio

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.preflight import preflight
from tests.evaluation.judge.scoring import FakeJudge, run_scoring
from tests.unit.judge_support import case, scoring_input


def test_the_ragas_header_metrics_and_requests_do_not_change() -> None:
    judge, gate = FakeJudge(), RequestGate(10)
    judge.gate = gate
    data = scoring_input(case("a1"))
    report = asyncio.run(run_scoring(data, judge, gate, date="2026-12-23", revision="abc"))
    assert list(report.aggregates) == ["faithfulness", "answer_relevancy", "reference_coverage"]
    assert report.header["metric_settings"] == {
        "source_footer": "removed",
        "abstentions": "apart",
        "citation_markers": "removed for relevancy and coverage",
        "abstention_rule": "refusal-2",
        "unusable_retries": 1,
    }
    assert list(report.header) == [
        "source_report", "source_sha256", "generator_model", "source_revision", "embedder",
        "golden_set_version", "golden_set_digest", "reference_version", "reference_digest",
        "judge_model", "tool", "tool_version", "metric_settings", "reused_scores",
        "reused_unusable", "date", "revision",
    ]  # fmt: skip
    assert report.requests == 3
    assert preflight(data, None, 10) == 5
