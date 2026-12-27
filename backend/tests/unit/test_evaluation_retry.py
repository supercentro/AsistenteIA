"""One more attempt for an answer call that failed for a passing reason, and a record of each."""

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.core.errors import LLMBlockedError, LLMUnavailableError
from app.services.llm_service import FakeLLMService
from tests.evaluation.__main__ import with_error_kinds
from tests.evaluation.llm import HarnessGeminiService, RecordingModel
from tests.evaluation.records import Records, is_transient
from tests.evaluation.report import Header, Report
from tests.evaluation.runner import _CountingLLM


class _Status(Exception):
    def __init__(self, code: int) -> None:
        super().__init__("key AIzaSySECRET")
        self.code = code


@pytest.mark.parametrize(
    "error",
    [
        httpx.ReadTimeout("x"),
        httpx.ConnectError("x"),
        TimeoutError(),
        asyncio.CancelledError(),
        *[_Status(code) for code in (429, 500, 502, 503, 504)],
    ],
)
def test_a_passing_failure_is_worth_another_attempt(error: BaseException) -> None:
    assert is_transient(error)


@pytest.mark.parametrize(
    "error",
    [LLMBlockedError(), LLMUnavailableError(), _Status(400), _Status(403), ValueError("x")],
)
def test_anything_else_is_not(error: BaseException) -> None:
    assert not is_transient(error)


class _Failing(FakeLLMService):
    def __init__(self, error: BaseException) -> None:
        super().__init__()
        self._error = error

    async def generate(self, *args: Any, **kwargs: Any) -> str:
        raise self._error


def _call(llm: _CountingLLM) -> str:
    return asyncio.run(llm.generate("system prompt words", [{"role": "user", "content": "q"}]))


def test_every_request_is_recorded_without_the_prompt_or_the_message(tmp_path: Path) -> None:
    path = tmp_path / "requests.json"
    good = _CountingLLM(FakeLLMService(), 5, records=Records(path))
    good.tag("a1", 1)
    _call(good)
    bad = _CountingLLM(_Failing(_Status(503)), 5, records=Records(path))
    bad.tag("a2", 2)
    with pytest.raises(_Status):
        _call(bad)

    first, second = json.loads(path.read_text(encoding="utf-8"))

    assert (first["case_id"], first["attempt"], first["outcome"]) == ("a1", 1, "ok")
    assert (second["case_id"], second["attempt"], second["outcome"]) == ("a2", 2, "_Status:503")
    for record in (first, second):
        assert record["stage"] == "answers" and record["duration_ms"] >= 0
        assert record["started_at"].endswith("+00:00")
    text = path.read_text(encoding="utf-8")
    assert "AIzaSySECRET" not in text and "system prompt words" not in text


def test_a_cancelled_call_is_recorded_as_the_deadline(tmp_path: Path) -> None:
    llm = _CountingLLM(_Failing(asyncio.CancelledError()), 5, records=Records(tmp_path / "r.json"))
    llm.tag("a1", 1)

    with pytest.raises(asyncio.CancelledError):
        _call(llm)

    assert json.loads((tmp_path / "r.json").read_text("utf-8"))[0]["outcome"] == "deadline"


def test_a_retry_may_go_over_the_planned_cap_by_what_was_set_aside() -> None:
    llm = _CountingLLM(FakeLLMService(), 1, retries=1)

    _call(llm)
    _call(llm)

    with pytest.raises(Exception, match="cap"):
        _call(llm)


def _report(failed: list[str]) -> Report:
    header = Header("v", "abc", "answers", "local", "m", "2026-12-27", 5, 0.3, 1, 1)
    return Report(
        header=header,
        rows=[],
        isolation_violations=[],
        attribution={},
        fallback_cases=[],
        unsupported_cases=[],
        review=[],
        problems=[],
        failed_cases=failed,
    )


def test_an_error_recovered_by_the_second_attempt_is_not_a_problem() -> None:
    kinds = {"ReadTimeout:None": 1}

    recovered = with_error_kinds(_report([]), kinds)
    lost = with_error_kinds(_report(["a1"]), kinds)

    assert recovered.problems == [] and "ReadTimeout" in recovered.notes[0]
    assert "ReadTimeout" in lost.problems[0]


def test_a_record_that_cannot_be_written_does_not_lose_the_answer(tmp_path: Path) -> None:
    good = _CountingLLM(FakeLLMService(), 2, records=Records(tmp_path))  # a folder, not a file
    bad = _CountingLLM(_Failing(_Status(503)), 2, records=Records(tmp_path))

    assert _call(good)
    with pytest.raises(_Status):  # the failure of the provider, not of the record
        _call(bad)


@pytest.mark.parametrize(
    ("raised", "retried"),
    [(httpx.ReadTimeout("x"), True), (_Status(429), True), (_Status(400), False)],
)
def test_the_real_service_shows_what_the_library_raised(raised: Exception, retried: bool) -> None:
    class Provider:
        async def ainvoke(self, messages: Any) -> Any:
            raise raised

    service = HarnessGeminiService(RecordingModel(Provider()), 5)
    llm = _CountingLLM(service, 2)

    with pytest.raises(LLMUnavailableError) as wrapped:  # what the application turns it into
        _call(llm)

    assert not is_transient(wrapped.value) and llm.failure is raised
    assert is_transient(llm.failure) is retried
