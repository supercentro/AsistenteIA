"""Latency and token figures of the harness (change `rag-evaluation-framework`)."""

import asyncio
from typing import Any

from tests.evaluation.llm import HarnessGeminiService, RecordingModel
from tests.evaluation.performance import CaseTiming, Summary, performance, summarize


class Response:
    def __init__(self, usage: object) -> None:
        self.content = "respuesta [1]"
        self.response_metadata: dict[str, Any] = {}
        self.usage_metadata = usage


class Model:
    def __init__(self, *responses: object) -> None:
        self._responses = list(responses)

    async def ainvoke(self, messages: Any) -> Any:
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def call(service: HarnessGeminiService) -> None:
    asyncio.run(service.generate("s", [{"role": "user", "content": "q"}]))


def test_usage_of_the_provider_is_read_per_call() -> None:
    usage = {"input_tokens": 10, "output_tokens": 4, "output_token_details": {"reasoning": 2}}
    service = HarnessGeminiService(RecordingModel(Model(Response(usage), Response(None))), 5)
    call(service)
    assert service.report is not None
    assert (service.report.input_tokens, service.report.output_tokens) == (10, 4)
    assert service.report.reasoning_tokens == 2
    call(service)  # no usage: nothing of the previous call is kept
    assert service.report.input_tokens is None


def test_malformed_usage_is_unknown() -> None:
    usage = {"input_tokens": "10", "output_tokens": -1}
    service = HarnessGeminiService(RecordingModel(Model(Response(usage))), 5)
    call(service)
    assert service.report is not None
    assert service.report.input_tokens is None and service.report.output_tokens is None


def test_percentiles_are_nearest_rank_and_unknown_values_are_not_counted() -> None:
    assert summarize([None, 1.0, 2.0, 3.0, 4.0]) == Summary(n=4, p50=2.0, p95=4.0, max=4.0)
    assert summarize([None]) == Summary(n=0, p50=None, p95=None, max=None)


def test_the_block_keeps_cases_and_aggregates_each_figure_apart() -> None:
    cases = [
        CaseTiming("a", retrieval_ms=10.0, generation_ms=100.0, input_tokens=7),
        CaseTiming("b", retrieval_ms=30.0),
    ]
    block = performance(cases)
    assert block.cases == cases
    assert block.aggregates["retrieval_ms"].n == 2
    assert block.aggregates["generation_ms"].n == 1
    assert block.aggregates["input_tokens"].max == 7
    assert block.aggregates["output_tokens"].n == 0
