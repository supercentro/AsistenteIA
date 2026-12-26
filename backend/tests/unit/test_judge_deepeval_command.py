"""`evaluation_deepeval/score.py` with a fake adapter: what it refuses, records and reuses."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, write_input
from tests.evaluation.judge.results import convert
from tests.unit.correctness_support import IDS, PLAN, Judge, thirty_two

SCRIPT = Path(__file__).resolve().parents[2] / "evaluation_deepeval" / "score.py"
STUB = "http://127.0.0.1:9"


class Adapter(Judge):
    """What `score.py` expects of the DeepEval adapter, without the library."""

    def __init__(
        self, *, model: str, api_key: str, gate: RequestGate, stub_url: str | None = None
    ) -> None:
        super().__init__()
        self.model, self.gate = model, gate
        self.trace: list[dict[str, Any]] = []
        self.trace_path: Path | None = None

    def save_trace(self) -> None:
        if self.trace_path is not None:
            self.trace_path.write_text(json.dumps(self.trace), encoding="utf-8")

    async def score(self, metric: str, case: ScoringCase) -> float:
        entry: dict[str, Any] = {"run": self.label, "case_id": case.case_id, "metric": metric}
        self.trace.append(entry)
        entry["score"] = await super().score(metric, case)
        return float(entry["score"])

    async def classify(self, case: ScoringCase) -> list[str]:
        entry: dict[str, Any] = {
            "run": self.label, "case_id": case.case_id, "metric": "error_types",
        }  # fmt: skip
        self.trace.append(entry)
        entry["types"] = await super().classify(case)
        return list(entry["types"])

    def settled(self, outcome: str) -> None:
        self.trace[-1]["outcome"] = outcome
        self.save_trace()


@pytest.fixture
def command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ModuleType:
    adapter = ModuleType("deepeval_judge")
    adapter.DeepEvalJudge = Adapter  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "deepeval_judge", adapter)
    spec = importlib.util.spec_from_file_location("deepeval_score_command", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(PLAN), encoding="utf-8")
    monkeypatch.setattr(module, "PLAN", plan)
    monkeypatch.setattr(module, "LABELS", tmp_path / "labels.json")
    return module


def call(command: ModuleType, monkeypatch: pytest.MonkeyPatch, work: Path, *extra: str) -> int:
    write_input(thirty_two(), work / "input.json")
    argv = [
        "score.py", "--input", str(work / "input.json"), "--out", str(work / "out"),
        "--max-requests", "200", *extra,
    ]  # fmt: skip
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.setenv("GOOGLE_API_KEY", "not-a-real-key-123456")
    return int(command.main())


def test_a_stand_in_trial_writes_report_trace_and_manifest(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert call(command, monkeypatch, tmp_path, "--stub-url", STUB) == 0
    (run,) = (tmp_path / "out").glob("run-*")
    names = sorted(p.name for p in run.iterdir())
    assert "run.json" in names and "trace.json" in names
    (report,) = run.glob("*rag-quality-trial-deepeval.json")
    body = json.loads(report.read_text(encoding="utf-8"))
    assert body["endpoint"] == "stand-in" and body["gates"]["E6"]["passed"]
    assert list(run.glob("*rag-quality-trial-deepeval.md"))


def real_args(tmp_path: Path) -> list[str]:
    ledger = tmp_path / "ledger.json"
    ledger.write_text('{"authorised_total": 200, "spent": 0, "entries": []}', encoding="utf-8")
    return [
        "--allow-real-judge", "--ledger", str(ledger), "--revision", "abc", "--pause-seconds", "0",
    ]  # fmt: skip


@pytest.mark.parametrize("broken", ["no labels", "draft plan", "control not correct"])
def test_a_real_run_is_refused_before_the_authorisation(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, broken: str
) -> None:
    monkeypatch.setattr(command, "check_provenance", lambda *args: None)
    labels = {key: "correct" for key in IDS}
    if broken == "control not correct":
        labels[IDS[0]] = "partial"
    if broken != "no labels":
        command.LABELS.write_text(
            json.dumps({"origin": "ai_assisted", "labels": labels}), encoding="utf-8"
        )
    if broken == "draft plan":
        command.PLAN.write_text(json.dumps({**PLAN, "status": "draft"}), encoding="utf-8")
    args = real_args(tmp_path)
    assert call(command, monkeypatch, tmp_path, *args) == 2
    assert '"spent": 0' in (tmp_path / "ledger.json").read_text(encoding="utf-8")
    assert not list((tmp_path / "out").glob("run-*"))


def test_a_cap_above_the_ceiling_is_refused(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_input(thirty_two(), tmp_path / "input.json")
    argv = [
        "score.py", "--input", str(tmp_path / "input.json"), "--out", str(tmp_path / "out"),
        "--max-requests", "201", "--stub-url", STUB,
    ]  # fmt: skip
    monkeypatch.setattr(sys, "argv", argv)
    assert command.main() == 2


def approved(command: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """Everything a real run needs, with the committed-input check off."""
    monkeypatch.setattr(command, "check_provenance", lambda *args: None)
    labels = {key: "correct" for key in IDS}
    command.LABELS.write_text(
        json.dumps({"origin": "ai_assisted", "labels": labels}), encoding="utf-8"
    )


def ledger_of(tmp_path: Path) -> dict[str, Any]:
    body: dict[str, Any] = json.loads((tmp_path / "ledger.json").read_text(encoding="utf-8"))
    return body


def test_an_authorised_run_reserves_and_settles_what_it_sent(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    approved(command, monkeypatch)
    args = real_args(tmp_path)
    assert call(command, monkeypatch, tmp_path, *args) == 0
    ledger = ledger_of(tmp_path)
    assert ledger["spent"] == 88 and len(ledger["entries"]) == 1
    # The same authorisation cannot be used again.
    assert call(command, monkeypatch, tmp_path, *args) == 2
    assert ledger_of(tmp_path) == ledger


@pytest.mark.parametrize("missing", ["--allow-real-judge", "--ledger"])
def test_a_real_run_without_the_flag_or_the_ledger_sends_nothing(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, missing: str
) -> None:
    approved(command, monkeypatch)
    args = real_args(tmp_path)
    at = args.index(missing)
    del args[at : at + (2 if missing == "--ledger" else 1)]
    assert call(command, monkeypatch, tmp_path, *args) == 2
    assert not list((tmp_path / "out").glob("run-*"))


@pytest.mark.parametrize("field", ["source_report", "source_sha256", "cases"])
def test_a_plan_of_another_input_is_refused(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, field: str
) -> None:
    approved(command, monkeypatch)
    command.PLAN.write_text(
        json.dumps({**PLAN, field: 31 if field == "cases" else "other"}), encoding="utf-8"
    )
    assert call(command, monkeypatch, tmp_path, *real_args(tmp_path)) == 2
    assert ledger_of(tmp_path)["spent"] == 0


def test_a_real_run_checks_the_provenance_of_the_input(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    command.LABELS.write_text(
        json.dumps({"origin": "ai_assisted", "labels": dict.fromkeys(IDS, "correct")}),
        encoding="utf-8",
    )
    # The fixture input is not the committed golden set, and nothing is stubbed here.
    assert call(command, monkeypatch, tmp_path, *real_args(tmp_path)) == 2
    assert ledger_of(tmp_path)["spent"] == 0


# --- change `rag-evaluation-pipeline`: one pass over new answers, no controls, no labels ----


def regression_report(tmp_path: Path) -> dict[str, Any]:
    (run,) = (tmp_path / "out").glob("run-*")
    (report,) = run.glob("*-rag-quality-*.json")
    body: dict[str, Any] = json.loads(report.read_text(encoding="utf-8"))
    return body


def test_the_regression_mode_scores_each_case_once(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    command.PLAN.unlink()  # neither the plan nor the labels are read

    assert call(command, monkeypatch, tmp_path, "--regression", "--stub-url", STUB) == 0

    body = regression_report(tmp_path)
    assert body["header"]["endpoint"] == "stand-in" and "passes" not in body
    assert body["requests"] == 32  # every case once, none scored low
    assert body["header"]["metric_settings"]["error_below"] == 0.8
    converted = convert((json.dumps(body)).encode("utf-8"))
    assert (converted["engine"], converted["trial_passed"]) == ("fake", None)


def test_a_real_regression_run_checks_provenance_and_uses_the_ledger(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    args = real_args(tmp_path)
    assert call(command, monkeypatch, tmp_path, "--regression", *args) == 2  # other golden set
    assert ledger_of(tmp_path)["spent"] == 0

    monkeypatch.setattr(command, "check_provenance", lambda *found: None)

    assert call(command, monkeypatch, tmp_path, "--regression", *args) == 0
    assert ledger_of(tmp_path)["spent"] == 32


def test_a_regression_plan_above_the_cap_is_refused_before_the_authorisation(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    approved(command, monkeypatch)
    args = [*real_args(tmp_path), "--regression"]
    write_input(thirty_two(), tmp_path / "input.json")
    argv = [
        "score.py", "--input", str(tmp_path / "input.json"), "--out", str(tmp_path / "out"),
        "--max-requests", "40", *args,
    ]  # fmt: skip
    monkeypatch.setattr(sys, "argv", argv)

    assert command.main() == 2  # 32 scores and up to 32 classifications
    assert ledger_of(tmp_path)["spent"] == 0
