"""The harness run reports latency and tokens without changing what it measures."""

from pathlib import Path
from typing import Any

from app.rag.embedder import FakeEmbedder
from app.services.llm_service import FakeLLMService
from app.services.llm_usage import CallReport
from tests.evaluation.cases import load_golden_set
from tests.evaluation.report import render_markdown
from tests.evaluation.runner import RunSettings, run_evaluation
from tests.integration import test_evaluation_harness as harness
from tests.integration.helpers import build_settings

golden_dir = harness.golden_dir  # the fixture of the harness tests, reused


class UsageLLM(FakeLLMService):
    """Fails on the second call; reports usage on the others."""

    def __init__(self) -> None:
        super().__init__()
        self.calls_seen = 0
        self.report: CallReport | None = None

    async def generate(self, *args: Any, **kwargs: Any) -> str:
        self.calls_seen += 1
        self.report = CallReport(input_tokens=11, output_tokens=3)
        if self.calls_seen == 2:
            raise OSError("boom")
        return await super().generate(*args, **kwargs)


def test_retrieval_mode_times_every_retrieval_and_has_no_generation(
    clean_db: str, golden_dir: Path
) -> None:
    report = harness.run(clean_db, golden_dir, mode="retrieval")
    assert report.performance is not None
    assert report.performance.aggregates["retrieval_ms"].n > 0
    assert report.performance.aggregates["generation_ms"].n == 0
    assert "Latency and tokens" in render_markdown(report)


def test_answers_mode_counts_only_the_calls_that_answered(clean_db: str, golden_dir: Path) -> None:
    report = run_evaluation(
        clean_db,
        build_settings(clean_db, chat_top_k=5, chat_relevance_threshold=0.1),
        load_golden_set(golden_dir),
        FakeEmbedder(),
        UsageLLM(),
        RunSettings(
            mode="answers",
            top_ks=[5],
            thresholds=[0.1],
            default_top_k=5,
            default_threshold=0.1,
            max_calls=10,
            revision="test",
            embedder_name="fake",
            model_name="fake",
        ),
    )
    assert report.performance is not None
    aggregates = report.performance.aggregates
    assert aggregates["generation_ms"].n == len(report.answers) == 1
    assert aggregates["input_tokens"].n == 1 and aggregates["input_tokens"].max == 11
    assert aggregates["reasoning_tokens"].n == 0
    assert any("the model call failed (OSError)" in p for p in report.problems)
