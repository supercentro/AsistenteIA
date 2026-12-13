"""The wrapper around one model call (change `llm-usage-metering`): one record per call, the same
answer or error as without it, and a failure to record that changes nothing."""

import asyncio
import dataclasses
import logging
import uuid
from types import SimpleNamespace

import pytest

from app.core.errors import LLMBlockedError, LLMUnavailableError
from app.services.llm_usage import CallReport, UsageRecord, metered

SECRET = "contenido-del-estudiante-41c9"


def run(
    result: object, report: CallReport | None = None, sink_error: bool = False
) -> tuple[object, list[UsageRecord]]:
    saved: list[UsageRecord] = []

    def sink(record: UsageRecord) -> None:
        if sink_error:
            raise RuntimeError(f"INSERT failed {SECRET}")
        saved.append(record)

    async def generate() -> str:
        if isinstance(result, BaseException):
            raise result
        return str(result)

    llm = SimpleNamespace(report=report)
    try:
        answer = asyncio.run(
            metered(generate, llm=llm, sink=sink, model="configured-model", backend="gemini")
        )
    except Exception as error:  # noqa: BLE001
        return error, saved
    return answer, saved


def test_a_success_is_recorded_once_and_the_answer_is_untouched() -> None:
    report = CallReport(model="answered-model", outcome="success", input_tokens=9, output_tokens=2)

    answer, saved = run("respuesta", report)

    assert answer == "respuesta" and len(saved) == 1
    record = saved[0]
    assert (record.model, record.outcome, record.backend) == ("answered-model", "success", "gemini")
    assert (record.input_tokens, record.output_tokens) == (9, 2)
    assert isinstance(record.id, uuid.UUID) and record.latency_ms >= 0
    assert (record.occurred_at.minute, record.occurred_at.second) == (0, 0)
    assert record.occurred_at.microsecond == 0 and record.occurred_at.tzinfo is not None


def test_the_record_has_no_field_for_content_or_identity() -> None:
    names = {field.name for field in dataclasses.fields(UsageRecord)}

    assert names == {
        "id",
        "occurred_at",
        "model",
        "backend",
        "outcome",
        "http_status",
        "attempts",
        "latency_ms",
        "input_tokens",
        "output_tokens",
        "reasoning_tokens",
        "cached_tokens",
        "purpose",
    }


@pytest.mark.parametrize("error", [LLMUnavailableError(), LLMBlockedError()])
def test_an_error_is_recorded_and_raised_unchanged(error: Exception) -> None:
    got, saved = run(error)

    assert got is error and len(saved) == 1
    assert saved[0].outcome in ("provider_error", "blocked")
    assert saved[0].model == "configured-model" and saved[0].input_tokens is None


def test_a_model_without_a_report_is_still_counted() -> None:
    answer, saved = run("texto")

    assert answer == "texto" and saved[0].outcome == "success" and saved[0].attempts is None


def test_a_failure_to_record_changes_nothing_and_logs_no_detail(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.DEBUG):
        answer, _ = run("respuesta", sink_error=True)

    assert answer == "respuesta"
    assert "llm usage not recorded" in caplog.text
    assert SECRET not in caplog.text and "INSERT" not in caplog.text


def test_a_failure_to_record_keeps_the_original_error() -> None:
    error = LLMUnavailableError()

    got, _ = run(error, sink_error=True)

    assert got is error
