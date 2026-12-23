"""RAGAS 0.4 behind the harness's `Judge` protocol, with Gemini as the experimental judge.

Every HTTP request of the provider client goes through one transport that refuses any other host
and sends it through the gate, which counts it and owns the only retry.
"""

import json
import os
from pathlib import Path
from typing import Any

# Before `ragas` is imported: its telemetry reads the variable.
os.environ["RAGAS_DO_NOT_TRACK"] = "true"

import httpx  # noqa: E402
import instructor  # noqa: E402
import ragas  # noqa: E402
from google import genai  # noqa: E402
from google.genai import types  # noqa: E402
from ragas.embeddings import HuggingFaceEmbeddings  # noqa: E402
from ragas.llms.base import InstructorLLM  # noqa: E402
from ragas.metrics.collections import (  # noqa: E402
    AnswerRelevancy,
    FactualCorrectness,
    Faithfulness,
)

from tests.evaluation.judge.answers import relevancy_question  # noqa: E402
from tests.evaluation.judge.checks import OutputCheck, covered  # noqa: E402
from tests.evaluation.judge.gate import RequestGate  # noqa: E402
from tests.evaluation.judge.inputs import ScoringCase  # noqa: E402
from tests.evaluation.judge.resume import write_atomically  # noqa: E402
from tests.evaluation.safety import scrub  # noqa: E402

PROVIDER_HOST = "generativelanguage.googleapis.com"
MAX_OUTPUT_TOKENS = 4096
STRICTNESS = 1
# What the client libraries send; `verify_offline.py` compares them with the request body.
TEMPERATURE, TOP_P = 0.01, 0.1
TIMEOUT_MS = 60_000
API_VERSION = "v1beta"  # as the product forces it: the default of google-genai is v1
EMBEDDING_MODEL = "/opt/models/paraphrase-multilingual-MiniLM-L12-v2"
_TOKENS = {
    "promptTokenCount": "input",
    "candidatesTokenCount": "output",
    "thoughtsTokenCount": "reasoning",
}


class GatedTransport(httpx.AsyncBaseTransport):
    def __init__(self, gate: RequestGate, host: str, tokens: dict[str, int]) -> None:
        self._inner = httpx.AsyncHTTPTransport()
        self._gate = gate
        self._host = host
        self._tokens = tokens
        self.log: list[dict[str, Any]] = []  # one entry per request sent, of the current metric

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.host != self._host:
            raise httpx.ConnectError("a request to a host that is not the judge was refused")
        if request.extensions.get("timeout", {}).get("read") is None:
            raise httpx.ConnectError("a request without a timeout was refused")
        return await self._gate.call(
            lambda: self._attempt(request), status=lambda response: response.status_code
        )

    async def _attempt(self, request: httpx.Request) -> httpx.Response:
        """One HTTP request and its trace entry; the gate decides whether there is another."""
        try:
            response = await self._inner.handle_async_request(request)
            await response.aread()
        except Exception as error:
            self.log.append({"error": type(error).__name__})
            raise
        entry: dict[str, Any] = {"status": response.status_code}
        if response.status_code < 400:
            self._count(response)
            try:
                entry["finish_reason"] = response.json()["candidates"][0]["finishReason"]
            except (ValueError, KeyError, IndexError, TypeError):
                entry["error"] = response.text[:300]
        else:
            entry["error"] = response.text[:300]
        self.log.append(entry)
        return response

    def _count(self, response: httpx.Response) -> None:
        try:
            usage = response.json().get("usageMetadata", {})
        except ValueError:
            return
        for name, label in _TOKENS.items():
            if isinstance(usage.get(name), int):
                self._tokens[label] = self._tokens.get(label, 0) + usage[name]


class CheckedLLM(InstructorLLM):
    """One HTTP attempt per call, and every structured output checked and kept."""

    check = OutputCheck()
    outputs: list[dict[str, Any]]

    def _map_google_params(self) -> dict[str, Any]:
        mapped: dict[str, Any] = super()._map_google_params()
        config = mapped.get("generation_config", {})
        if "max_output_tokens" in config:  # the name `instructor` translates is `max_tokens`
            config["max_tokens"] = config.pop("max_output_tokens")
        mapped["max_retries"] = 0
        return mapped

    async def agenerate(self, prompt: str, response_model: Any) -> Any:
        result = await super().agenerate(prompt, response_model)
        output = result.model_dump()
        self.outputs.append(output)
        self.check(output)
        return result


def question_with_history(case: ScoringCase) -> str:
    """A follow-up means nothing alone: the judge gets the earlier turns with it (design D5)."""
    if not case.history:
        return case.question
    earlier = "\n".join(f"{m['role']}: {m['content']}" for m in case.history)
    return f"Conversación previa:\n{earlier}\n\nPregunta actual: {case.question}"


class RagasJudge:
    tool = "ragas"

    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        gate: RequestGate,
        stub_url: str | None = None,
        trace_path: Path | None = None,
    ) -> None:
        self.model = model
        self.tool_version = ragas.__version__
        self.tokens: dict[str, int] = {}
        self.metric_settings = {
            "answer_relevancy_strictness": STRICTNESS,
            "reference_coverage_mode": "claims of the reference found in the answer",
            "embeddings": EMBEDDING_MODEL.rsplit("/", 1)[-1],
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "temperature": TEMPERATURE,
            "top_p": TOP_P,
            "safety_filters": "off",
            "follow_up_relevancy": "approved standalone question",
        }
        self.label = ""
        self._key = api_key
        self.trace_path = trace_path
        host = httpx.URL(stub_url).host if stub_url else PROVIDER_HOST
        transport = GatedTransport(gate, host, self.tokens)
        self._transport = transport
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                base_url=stub_url,
                api_version=API_VERSION,
                timeout=TIMEOUT_MS,
                httpx_async_client=httpx.AsyncClient(transport=transport),
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        # Built here because `llm_factory` wraps a Google client as a synchronous one.
        llm = CheckedLLM(
            client=instructor.from_genai(client, use_async=True),
            model=model,
            provider="google",
            max_tokens=MAX_OUTPUT_TOKENS,
        )
        llm.outputs = []
        self._llm = llm
        # What the judge answered, per metric of each case: the evidence behind every score.
        self.trace: list[dict[str, Any]] = []
        embeddings = HuggingFaceEmbeddings(model=EMBEDDING_MODEL, device="cpu")
        self._faithfulness = Faithfulness(llm=llm)
        self._relevancy = AnswerRelevancy(llm=llm, embeddings=embeddings, strictness=STRICTNESS)
        self._coverage = FactualCorrectness(llm=llm)

    def save_trace(self) -> None:
        if self.trace_path is not None:
            text = json.dumps(self.trace, indent=1, ensure_ascii=False)
            write_atomically(self.trace_path, scrub(text, [self._key]))

    async def score(self, metric: str, case: ScoringCase) -> float:
        """One metric, traced; `settled` saves it with its outcome."""
        entry: dict[str, Any] = {"run": self.label, "case_id": case.case_id, "metric": metric}
        self.trace.append(entry)
        self._transport.log = []
        try:
            value = await self._score(metric, case)
            entry["score"] = value
            return value
        except Exception as error:
            entry["failure"] = f"{type(error).__name__}: {str(error)[:300]}"
            raise
        finally:
            entry["requests"] = self._transport.log
            entry["outputs"] = self._llm.outputs

    def settled(self, outcome: str) -> None:
        """Saved as soon as it is known: an interrupted run keeps what it paid for."""
        self.trace[-1]["outcome"] = outcome
        self.save_trace()

    async def _score(self, metric: str, case: ScoringCase) -> float:
        self._llm.check = OutputCheck()
        self._llm.outputs = []
        if metric == "faithfulness":
            result: Any = await self._faithfulness.ascore(
                user_input=question_with_history(case),
                response=case.answer,
                retrieved_contexts=case.blocks,
            )
        elif metric == "answer_relevancy":
            result = await self._relevancy.ascore(
                user_input=relevancy_question(case.question, case.history, case.standalone),
                response=case.answer,
            )
        else:
            assert case.reference is not None  # noqa: S101 - the scorer never asks without one
            # One direction only: every score of the library, `recall` included, also counts the
            # answer's claims against the reference (design D5). Private method of the locked 0.4.4.
            found = await self._coverage._decompose_and_verify_claims(case.reference, case.answer)
            return covered(found)
        # A cosine can be marginally negative or above one; anything else stays as it is.
        value = float(result.value)
        return min(1.0, max(0.0, value)) if -1e-6 < value < 1 + 1e-6 else value
