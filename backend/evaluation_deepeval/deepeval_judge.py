"""DeepEval behind the harness's `Classifier` protocol, with Gemini as the experimental judge.

The metric talks to a custom model whose every request goes through the shared transport, which
refuses any other host and counts it in the gate. The library never gets a key or an endpoint.
"""

import json
import os
from pathlib import Path
from typing import Any, Literal

# Before `deepeval` is imported: it reads them at import time.
os.environ.update(
    DEEPEVAL_TELEMETRY_OPT_OUT="1",
    DEEPEVAL_DISABLE_DOTENV="1",
    DEEPEVAL_FILE_SYSTEM="READ_ONLY",
    DEEPEVAL_AUTO_TRACE="0",
    DEEPEVAL_RETRY_MAX_ATTEMPTS="1",
)
for _name in ("CONFIDENT_API_KEY", "DEEPEVAL_API_KEY"):
    os.environ.pop(_name, None)

import deepeval  # noqa: E402
import httpx  # noqa: E402
from deepeval.metrics import GEval  # noqa: E402
from deepeval.models import DeepEvalBaseLLM  # noqa: E402
from deepeval.test_case import LLMTestCase, SingleTurnParams  # noqa: E402
from google import genai  # noqa: E402
from google.genai import types  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from tests.evaluation.judge.checks import UnusableOutputError  # noqa: E402
from tests.evaluation.judge.correctness import EVALUATION_STEPS, classification_prompt  # noqa: E402
from tests.evaluation.judge.gate import RequestGate  # noqa: E402
from tests.evaluation.judge.inputs import ScoringCase  # noqa: E402
from tests.evaluation.judge.resume import write_atomically  # noqa: E402
from tests.evaluation.judge.transport import (  # noqa: E402
    PROVIDER_HOST,
    GatedTransport,
    keep_unusable,
)
from tests.evaluation.safety import scrub  # noqa: E402

MAX_OUTPUT_TOKENS = 4096
TEMPERATURE, TOP_P = 0.01, 0.1  # as the RAGAS judge
TIMEOUT_MS = 60_000
API_VERSION = "v1beta"
HARM_CATEGORIES = (
    "HARM_CATEGORY_HARASSMENT",
    "HARM_CATEGORY_HATE_SPEECH",
    "HARM_CATEGORY_SEXUALLY_EXPLICIT",
    "HARM_CATEGORY_DANGEROUS_CONTENT",
)


class ErrorTypes(BaseModel):
    types: list[Literal["contradiction", "unsupported_addition", "omission"]]


class GeminiJudgeModel(DeepEvalBaseLLM):  # type: ignore[misc]
    """One request per call, in the structure asked for. Anything else is an error."""

    def __init__(self, client: genai.Client, model: str) -> None:
        self._client = client
        self._model_name = model
        self.outputs: list[Any] = []
        super().__init__(model)

    def load_model(self) -> genai.Client:
        return self._client

    def get_model_name(self) -> str:
        return self._model_name

    def generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        raise NotImplementedError("only the asynchronous path is used")

    async def a_generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        if schema is None:
            raise UnusableOutputError("a request without a structure is not sent")
        response = await self._client.aio.models.generate_content(
            model=self._model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=TEMPERATURE,
                top_p=TOP_P,
                max_output_tokens=MAX_OUTPUT_TOKENS,
                response_mime_type="application/json",
                response_schema=schema,
                safety_settings=[
                    types.SafetySetting(category=category, threshold="OFF")
                    for category in HARM_CATEGORIES
                ],
            ),
        )
        # A `TypeError` here would make the library ask again without the structure.
        result = schema.model_validate_json(response.text or "")
        self.outputs.append(result.model_dump())
        return result


class DeepEvalJudge:
    tool = "deepeval"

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
        self.tool_version = deepeval.__version__
        self.tokens: dict[str, int] = {}
        self.metric_settings = {
            "metric": "GEval",
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "temperature": TEMPERATURE,
            "top_p": TOP_P,
            "safety_filters": "off",
        }
        self.label = ""
        self._key = api_key
        self.trace_path = trace_path
        self.trace: list[dict[str, Any]] = []
        host = httpx.URL(stub_url).host if stub_url else PROVIDER_HOST
        self._transport = GatedTransport(gate, host, self.tokens)
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                base_url=stub_url,
                api_version=API_VERSION,
                timeout=TIMEOUT_MS,
                httpx_async_client=httpx.AsyncClient(transport=self._transport),
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        self._llm = GeminiJudgeModel(client, model)

    def save_trace(self) -> None:
        if self.trace_path is not None:
            text = json.dumps(self.trace, indent=1, ensure_ascii=False)
            write_atomically(self.trace_path, scrub(text, [self._key]))

    def _open(self, metric: str, case: ScoringCase) -> dict[str, Any]:
        entry: dict[str, Any] = {"run": self.label, "case_id": case.case_id, "metric": metric}
        self.trace.append(entry)
        self._transport.start_metric()
        self._llm.outputs = []
        return entry

    def _close(self, entry: dict[str, Any]) -> None:
        entry["requests"] = self._transport.log
        entry["outputs"] = self._llm.outputs

    async def score(self, metric: str, case: ScoringCase) -> float:
        assert metric == "correctness"  # noqa: S101 - the only metric of the profile
        assert case.reference is not None  # noqa: S101 - the scorer never asks without one
        entry = self._open(metric, case)
        try:
            geval = GEval(
                name="correctness",
                model=self._llm,
                evaluation_steps=list(EVALUATION_STEPS),
                evaluation_params=[
                    SingleTurnParams.INPUT,
                    SingleTurnParams.ACTUAL_OUTPUT,
                    SingleTurnParams.EXPECTED_OUTPUT,
                    SingleTurnParams.RETRIEVAL_CONTEXT,
                ],
            )
            test_case = LLMTestCase(
                input=question_with_history(case),
                actual_output=case.answer,
                expected_output=case.reference,
                retrieval_context=case.blocks,
            )
            value = float(await geval.a_measure(test_case, _show_indicator=False))
            entry["score"], entry["reason"] = value, geval.reason
            return value
        except Exception as error:
            entry["failure"] = f"{type(error).__name__}: {str(error)[:300]}"
            raise
        finally:
            self._close(entry)

    async def classify(self, case: ScoringCase) -> list[str]:
        entry = self._open("error_types", case)
        try:
            result = await self._llm.a_generate(classification_prompt(case), schema=ErrorTypes)
            entry["types"] = sorted(set(result.types))
            return list(entry["types"])
        except Exception as error:
            entry["failure"] = f"{type(error).__name__}: {str(error)[:300]}"
            raise
        finally:
            self._close(entry)

    def settled(self, outcome: str) -> None:
        """Saved as soon as it is known: an interrupted run keeps what it paid for."""
        self.trace[-1]["outcome"] = outcome
        keep_unusable(self.trace[-1], outcome, self._transport)
        self.save_trace()


def question_with_history(case: ScoringCase) -> str:
    """A follow-up means nothing alone: the judge gets the earlier turns with it."""
    if not case.history:
        return case.question
    earlier = "\n".join(f"{m['role']}: {m['content']}" for m in case.history)
    return f"Conversación previa:\n{earlier}\n\nPregunta actual: {case.question}"
