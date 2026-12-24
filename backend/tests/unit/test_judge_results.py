"""The engine-neutral results file."""

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.judge.__main__ import main
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.report import to_dict
from tests.evaluation.judge.results import convert
from tests.evaluation.judge.scoring import FakeJudge, run_scoring
from tests.evaluation.judge.trial import run_trial
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.correctness_support import IDS, PLAN, Judge, thirty_two
from tests.unit.judge_support import case, scoring_input

BASELINE = sorted(
    Path(__file__)
    .resolve()
    .parents[3]
    .glob(
        "openspec/changes/archive/2026-12-23-rag-evaluation-framework/reports/baseline/*/"
        "*rag-quality-ragas*.json"
    )
)


def ragas_report() -> dict[str, Any]:
    judge, gate = FakeJudge(), RequestGate(10)
    judge.gate = gate
    data = scoring_input(case("a1", reference=None, question="TEXTO-PRIVADO"))
    report = asyncio.run(run_scoring(data, judge, gate, date="2026-12-23", revision="abc"))
    report.header["endpoint"] = "stand-in"
    return to_dict(report)


def test_identification_and_figures() -> None:
    out = convert(json.dumps(ragas_report()).encode())
    assert out["schema_version"] == "quality-results/1" and len(out["run_id"]) == 16
    assert (out["engine"], out["endpoint"], out["requests"]) == ("fake", "stand-in", 2)
    assert out["golden_set"] == {"version": "fixture-1", "digest": "d" * 64}
    metrics = {m["metric"]: m for m in out["cases"][0]["metrics"]}
    assert metrics["fake.reference_coverage"] == {
        "metric": "fake.reference_coverage", "score": None,
        "not_scored_reason": "no approved reference",
    }  # fmt: skip
    assert out["aggregates"]["fake.faithfulness"] == {"mean": 1.0, "scored": 1, "total": 1}
    assert "TEXTO-PRIVADO" not in json.dumps(out)


def test_a_trial_exports_its_first_pass_with_error_types() -> None:
    judge = Judge()
    judge.gate = RequestGate(200)
    body = asyncio.run(
        run_trial(thirty_two(), PLAN, judge, judge.gate, date="2026-12-23", revision="abc")
    )
    body["endpoint"] = "stand-in"
    out = convert(json.dumps(body).encode())
    by_id = {c["case_id"]: c for c in out["cases"]}
    assert len(by_id) == 32 and out["requests"] == body["requests"]
    assert by_id[IDS[-1]]["error_types"] == ["wrong_abstention"] and by_id[IDS[-1]]["abstention"]


@pytest.mark.parametrize("field", ["judge_model", "golden_set_digest", "tool"])
def test_a_report_missing_a_field_is_refused(field: str) -> None:
    body = ragas_report()
    del body["header"][field]
    with pytest.raises(HarnessRefusedError, match=field):
        convert(json.dumps(body).encode())


def test_the_command_writes_only_on_success(tmp_path: Path) -> None:
    source, out = tmp_path / "r.json", tmp_path / "out.json"
    source.write_text("{}", encoding="utf-8")
    assert main(["export-results", "--report", str(source), "--out", str(out)], {}) == 2
    assert not out.exists()
    source.write_text(json.dumps(ragas_report()), encoding="utf-8")
    assert main(["export-results", "--report", str(source), "--out", str(out)], {}) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["engine"] == "fake"


def test_the_archived_ragas_baseline_converts_unchanged() -> None:
    assert BASELINE, "the archived RAGAS baseline is missing"
    before = BASELINE[0].read_bytes()
    out = convert(before)
    assert out["engine"] == "ragas" and len(out["cases"]) == 32
    assert BASELINE[0].read_bytes() == before


def test_compare_reads_a_trial_by_its_first_pass(tmp_path: Path) -> None:
    judge = Judge()
    judge.gate = RequestGate(200)
    body = asyncio.run(
        run_trial(thirty_two(), PLAN, judge, judge.gate, date="2026-12-23", revision="abc")
    )
    base, new = tmp_path / "base.json", tmp_path / "new.json"
    base.write_text(json.dumps(body), encoding="utf-8")
    body["passes"][0]["cases"][0]["scores"]["correctness"] = 0.2
    new.write_text(json.dumps(body), encoding="utf-8")
    assert main(["compare", "--baseline", str(base), "--report", str(base)], {}) == 0
    assert main(["compare", "--baseline", str(base), "--report", str(new)], {}) == 1


def test_a_trial_that_did_not_pass_is_not_a_baseline(tmp_path: Path) -> None:
    judge = Judge(blind=True)
    judge.gate = RequestGate(200)
    body = asyncio.run(
        run_trial(thirty_two(), PLAN, judge, judge.gate, date="2026-12-23", revision="abc")
    )
    body["endpoint"] = "stand-in"
    assert convert(json.dumps(body).encode())["trial_passed"] is False
    base = tmp_path / "base.json"
    base.write_text(json.dumps(body), encoding="utf-8")
    assert main(["compare", "--baseline", str(base), "--report", str(base)], {}) == 2
