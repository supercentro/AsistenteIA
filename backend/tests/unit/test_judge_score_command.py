"""`evaluation/score.py` with a fake adapter: what it refuses, records and reuses."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, write_input
from tests.evaluation.judge.scoring import FakeJudge
from tests.unit.judge_support import case, scoring_input

SCRIPT = Path(__file__).resolve().parents[2] / "evaluation" / "score.py"
STUB = "http://127.0.0.1:9"


class Adapter(FakeJudge):
    """What `score.py` expects of the RAGAS adapter, without the library."""

    unusable: set[str] = set()
    asked: list[str] = []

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
        self.asked.append(metric)
        entry: dict[str, Any] = {"run": self.label, "case_id": case.case_id, "metric": metric}
        self.trace.append(entry)
        value = await super().score(metric, case)
        entry["score"] = 2.0 if metric in self.unusable else value
        return float(entry["score"])

    def settled(self, outcome: str) -> None:
        self.trace[-1]["outcome"] = outcome
        self.save_trace()


@pytest.fixture
def command(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    adapter = ModuleType("ragas_judge")
    adapter.RagasJudge = Adapter  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ragas_judge", adapter)
    monkeypatch.setattr(Adapter, "unusable", set())
    monkeypatch.setattr(Adapter, "asked", [])
    spec = importlib.util.spec_from_file_location("score_command", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call(command: ModuleType, monkeypatch: pytest.MonkeyPatch, work: Path, *extra: str) -> int:
    source = work / "input.json"
    write_input(scoring_input(case("a1")), source)
    argv = ["score.py", "full", "--input", str(source), "--max-requests", "10", *extra]
    monkeypatch.setattr(sys, "argv", argv)
    return int(command.main())


def runs(out: Path) -> list[Path]:
    return sorted(out.glob("run-*")) if out.exists() else []


def real(command: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """The provider path up to the authorisation, with the committed-input check off."""
    monkeypatch.setattr(command, "check_provenance", lambda *args: None)
    monkeypatch.setenv("GOOGLE_API_KEY", "dummy-not-a-secret")


def test_a_run_records_what_made_it_and_the_outcome_of_each_metric(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    out = tmp_path / "out"
    assert call(command, monkeypatch, tmp_path, "--out", str(out), "--stub-url", STUB) == 0
    (run,) = runs(out)
    assert json.loads((run / "run.json").read_text(encoding="utf-8"))["endpoint"] == "stand-in"
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert [e["outcome"] for e in trace] == ["scored"] * 3


def test_resuming_does_not_ask_again_for_an_unusable_result(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    Adapter.unusable = {"faithfulness"}
    first, second, third = (tmp_path / name for name in ("one", "two", "three"))
    stub = ("--stub-url", STUB)
    call(command, monkeypatch, tmp_path, "--out", str(first), *stub)
    Adapter.unusable = set()
    Adapter.asked.clear()
    call(command, monkeypatch, tmp_path, "--out", str(second), "--resume", str(*runs(first)), *stub)
    call(command, monkeypatch, tmp_path, "--out", str(third), "--resume", str(*runs(second)), *stub)
    assert Adapter.asked == []
    report = next(runs(third)[0].glob("2*.json"))
    body = json.loads(report.read_text(encoding="utf-8"))
    assert body["header"]["reused_unusable"] == 1
    assert body["cases"][0]["scores"]["faithfulness"] is None


def test_a_stand_in_run_cannot_be_resumed_by_a_real_one(
    command: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    first, second = tmp_path / "one", tmp_path / "two"
    stand_in = ("--out", str(first), "--stub-url", STUB, "--revision", "r")
    call(command, monkeypatch, tmp_path, *stand_in)
    real(command, monkeypatch)
    resumed = ("--out", str(second), "--revision", "r", "--resume", str(*runs(first)))
    assert call(command, monkeypatch, tmp_path, *resumed, "--allow-real-judge") == 2
    assert "endpoint differs" in capsys.readouterr().err
    assert runs(second) == []


def test_a_real_run_without_a_revision_is_refused(
    command: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    real(command, monkeypatch)
    out = tmp_path / "out"
    assert call(command, monkeypatch, tmp_path, "--out", str(out), "--allow-real-judge") == 2
    assert "revision" in capsys.readouterr().err
    assert runs(out) == []


def test_a_refused_authorisation_leaves_no_run_directory(
    command: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    real(command, monkeypatch)
    out = tmp_path / "out"
    assert call(command, monkeypatch, tmp_path, "--out", str(out), "--revision", "r") == 2
    assert "--allow-real-judge" in capsys.readouterr().err
    assert runs(out) == []


def test_a_report_says_whether_the_judge_was_real_or_a_stand_in(
    command: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    full, spike = tmp_path / "full", tmp_path / "spike"
    call(command, monkeypatch, tmp_path, "--out", str(full), "--stub-url", STUB)
    report = next(runs(full)[0].glob("2*.json"))
    header = json.loads(report.read_text(encoding="utf-8"))["header"]
    assert header["endpoint"] == "stand-in"
    assert header["evaluation"] == "simulated judge (local stand-in): these are not results"
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"cases": ["a1"], "controls": {}}), encoding="utf-8")
    source = str(tmp_path / "input.json")
    argv = ["score.py", "spike", "--plan", str(plan), "--input", source, "--out", str(spike)]
    monkeypatch.setattr(sys, "argv", [*argv, "--max-requests", "20", "--stub-url", STUB])
    command.main()
    body = json.loads(next(runs(spike)[0].glob("2*.json")).read_text(encoding="utf-8"))
    assert body["endpoint"] == "stand-in"
    assert body["evaluation"] == "simulated judge (local stand-in): these are not results"
    assert command.EVALUATION["provider"] == "real judge (provider API)"
