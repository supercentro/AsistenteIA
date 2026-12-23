import asyncio
import json
from pathlib import Path

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput, load_input, write_input
from tests.evaluation.judge.report import render_markdown, to_dict, write_report
from tests.evaluation.judge.scoring import METRICS, FakeJudge, ScoringReport, run_scoring
from tests.unit.judge_support import case, scoring_input


def score(data: ScoringInput, judge: FakeJudge, cap: int = 100) -> ScoringReport:
    gate = RequestGate(cap)
    judge.gate = gate
    return asyncio.run(run_scoring(data, judge, gate, date="2026-12-21", revision="abc"))


def test_every_case_gets_every_metric_and_the_means_say_how_many() -> None:
    report = score(scoring_input(case("a1"), case("a2")), FakeJudge({"faithfulness": 0.5}))
    assert [m for m in report.cases[0].scores] == list(METRICS)
    assert report.aggregates["faithfulness"] == {"mean": 0.5, "scored": 2, "total": 2}
    assert report.requests == 6


def test_a_case_without_approved_reference_is_not_scored_and_costs_no_request() -> None:
    report = score(scoring_input(case(reference=None)), FakeJudge())
    assert report.cases[0].scores["reference_coverage"] is None
    assert report.cases[0].not_scored["reference_coverage"] == "no approved reference"
    assert report.aggregates["reference_coverage"] == {"mean": None, "scored": 0, "total": 1}
    assert report.requests == 2


def test_a_failure_is_never_zero_and_only_its_kind_is_kept() -> None:
    judge = FakeJudge(fail={("a1", "faithfulness"): ValueError("secret text of the provider")})
    report = score(scoring_input(case("a1")), judge)
    assert report.cases[0].scores["faithfulness"] is None
    assert report.cases[0].not_scored["faithfulness"] == "ValueError"
    assert "secret text" not in json.dumps(to_dict(report))


def test_a_result_outside_zero_and_one_is_unusable() -> None:
    for bad in (float("nan"), 1.5, -0.1):
        report = score(scoring_input(case()), FakeJudge({"faithfulness": bad}))
        assert report.cases[0].scores["faithfulness"] is None
        assert report.cases[0].not_scored["faithfulness"] == "unusable result"


def test_reaching_the_cap_leaves_the_rest_not_scored_with_the_reason() -> None:
    report = score(scoring_input(case("a1"), case("a2")), FakeJudge(), cap=4)
    assert report.requests == 4
    assert report.cases[1].scores == {
        "faithfulness": 1.0,
        "answer_relevancy": None,
        "reference_coverage": None,
    }
    assert report.cases[1].not_scored["answer_relevancy"] == "cap of 4 requests reached"
    assert any("cap of 4" in note for note in report.notes)


def test_three_failed_calls_in_a_row_stop_the_run() -> None:
    fail = {("a1", metric): OSError() for metric in METRICS}
    report = score(scoring_input(case("a1"), case("a2")), FakeJudge(fail=fail))
    assert report.requests == 3
    assert all(value is None for value in report.cases[1].scores.values())


def test_the_report_names_what_produced_it_and_says_it_is_indicative(tmp_path: Path) -> None:
    report = score(scoring_input(case()), FakeJudge())
    head = report.header
    assert head["generator_model"] == "generator-x" and head["judge_model"] == "fake-judge"
    for key in (
        "source_report",
        "source_sha256",
        "golden_set_version",
        "golden_set_digest",
        "reference_version",
        "reference_digest",
        "tool",
        "tool_version",
        "metric_settings",
        "date",
        "revision",
    ):
        assert key in head
    text = render_markdown(report)
    assert "indicative" in text and "generator-x" in text and "fake-judge" in text
    assert report.citation == {"answerable": {"n": 2, "supported": 0.5, "fallback": 0.0}}
    markdown, structured = write_report(report, tmp_path, ["Identifica"])
    assert "Identifica" not in markdown.read_text(encoding="utf-8")
    assert "Identifica" not in structured.read_text(encoding="utf-8")


def test_excluded_cases_are_listed_and_never_sent() -> None:
    data = scoring_input(excluded=[{"case_id": "a9", "reason": "no retrieved block"}])
    report = score(data, FakeJudge())
    assert report.requests == 0
    assert "a9" in render_markdown(report)


def test_the_input_file_round_trips(tmp_path: Path) -> None:
    data = scoring_input(case("a1"), ScoringCase(**{**case("a2").__dict__, "reference": None}))
    write_input(data, tmp_path / "in.json")
    assert load_input(tmp_path / "in.json") == data


def test_the_footer_is_not_judged_and_abstentions_are_averaged_apart() -> None:
    seen: list[str] = []

    class Spy(FakeJudge):
        async def score(self, metric: str, case: ScoringCase) -> float:
            seen.append(case.answer)
            value = await super().score(metric, case)
            return 0.0 if case.case_id == "b" else value

    data = scoring_input(
        case("a", answer="Identifica cada fila [1].\n\nFuente: bd.md, página 1."),
        case("b", answer="El material no contiene información sobre eso."),
    )
    gate = RequestGate(100)
    judge = Spy()
    judge.gate = gate
    report = asyncio.run(run_scoring(data, judge, gate, date="d", revision="r"))
    assert "Identifica cada fila [1]." in seen and not any("Fuente" in text for text in seen)
    assert report.aggregates["faithfulness"] == {"mean": 1.0, "scored": 1, "total": 1}
    assert report.abstentions["faithfulness"] == {"mean": 0.0, "scored": 1, "total": 1}
    assert [c.abstention for c in report.cases] == [False, True]
    assert report.header["metric_settings"]["source_footer"] == "removed"
    assert "## Abstentions" in render_markdown(report)


def test_follow_up_relevancy_needs_a_standalone_question() -> None:
    history = [{"role": "user", "content": "Que es una clave?"}]
    report = score(
        scoring_input(
            case("a", history=history), case("b", history=history, standalone="¿Qué es B?")
        ),
        FakeJudge(),
    )
    assert report.cases[0].scores["answer_relevancy"] is None
    assert report.cases[0].not_scored == {"answer_relevancy": "no approved standalone question"}
    assert report.cases[1].scores["answer_relevancy"] == 1.0
    assert report.requests == 5


class Spy(FakeJudge):
    def __init__(self) -> None:
        super().__init__()
        self.seen: dict[str, str] = {}

    async def score(self, metric: str, case: ScoringCase) -> float:
        self.seen[metric] = case.answer
        return await super().score(metric, case)


def test_citation_markers_are_judged_for_faithfulness_only() -> None:
    answer = "Cada fila [1] se guarda[2] en a[1] y en 1, 2 [1, 2][3]; ver [9] y [ia.md]."
    judge = Spy()
    blocks = ["uno", "dos", "tres"]
    report = score(scoring_input(case(answer=answer, blocks=blocks)), judge)
    cleaned = "Cada fila se guarda[2] en a[1] y en 1, 2; ver [9] y [ia.md]."
    assert judge.seen["faithfulness"] == answer
    assert judge.seen["answer_relevancy"] == cleaned
    assert judge.seen["reference_coverage"] == cleaned
    assert report.header["metric_settings"]["citation_markers"] == (
        "removed for relevancy and coverage"
    )


def test_scores_of_an_earlier_run_are_reused_without_requests() -> None:
    judge = FakeJudge()
    judge.label = "pass-1"
    gate = RequestGate(100)
    judge.gate = gate
    earlier = {("pass-1", "a1", "faithfulness"): 0.25, ("pass-2", "a1", "answer_relevancy"): 0.5}
    report = asyncio.run(
        run_scoring(scoring_input(case("a1")), judge, gate, date="d", revision="r", earlier=earlier)
    )
    assert report.cases[0].scores["faithfulness"] == 0.25
    assert report.requests == 2
    assert report.header["reused_scores"] == 1


def test_a_score_lost_to_a_failed_request_is_told_apart() -> None:
    class Unusable(FakeJudge):
        async def score(self, metric: str, case: ScoringCase) -> float:
            if metric == "faithfulness":
                raise ValueError("bad output")
            return await super().score(metric, case)

    judge = Unusable(fail={("a1", "answer_relevancy"): OSError()})
    report = score(scoring_input(case("a1")), judge)
    assert report.cases[0].lost_to_provider == ["answer_relevancy"]


def test_an_unusable_result_of_an_earlier_run_is_kept_and_not_asked_again() -> None:
    judge = FakeJudge()
    judge.label = "pass-1"
    gate = RequestGate(100)
    judge.gate = gate
    earlier = {("pass-1", "a1", "faithfulness"): None}
    report = asyncio.run(
        run_scoring(scoring_input(case("a1")), judge, gate, date="d", revision="r", earlier=earlier)
    )
    assert report.cases[0].scores["faithfulness"] is None
    assert report.cases[0].not_scored == {"faithfulness": "unusable result in an earlier run"}
    assert report.cases[0].lost_to_provider == []
    assert report.requests == 2
    assert (report.header["reused_scores"], report.header["reused_unusable"]) == (0, 1)


class Scripted(FakeJudge):
    """Per metric: `lost` to the provider, `unusable`, or a value."""

    def __init__(self, script: dict[tuple[str, str], str]) -> None:
        super().__init__(fail={key: OSError() for key, what in script.items() if what == "lost"})
        self._unusable = {key for key, what in script.items() if what == "unusable"}

    async def score(self, metric: str, case: ScoringCase) -> float:
        value = await super().score(metric, case)
        return 2.0 if (case.case_id, metric) in self._unusable else value


def test_every_requested_metric_is_told_its_outcome() -> None:
    judge = Scripted({("a1", "faithfulness"): "unusable", ("a1", "answer_relevancy"): "lost"})
    score(scoring_input(case("a1")), judge)
    assert judge.outcomes == ["unusable", "lost", "scored"]


def test_a_metric_cut_by_the_cap_is_neither_lost_nor_unusable() -> None:
    class Two(FakeJudge):
        async def score(self, metric: str, case: ScoringCase) -> float:
            await super().score(metric, case)
            return await super().score(metric, case)

    judge = Two()
    report = score(scoring_input(case("a1")), judge, cap=3)
    assert judge.outcomes == ["scored", "not_sent"]
    assert report.cases[0].lost_to_provider == []


def test_metrics_lost_to_the_provider_do_not_count_as_unusable() -> None:
    # Two lost, one unusable, one lost: a run of four without a result, but only one unusable.
    script = {
        ("a1", "faithfulness"): "lost",
        ("a1", "answer_relevancy"): "lost",
        ("a1", "reference_coverage"): "unusable",
        ("a2", "faithfulness"): "lost",
    }
    report = score(scoring_input(case("a1"), case("a2")), Scripted(script))
    assert report.cases[1].scores["answer_relevancy"] == 1.0
    assert report.notes == []


def test_the_report_calls_it_coverage_and_says_what_it_does_not_detect() -> None:
    assert METRICS[2] == "reference_coverage"
    text = render_markdown(score(scoring_input(case()), FakeJudge()))
    assert "Cobertura de la respuesta de referencia" in text
    assert "not accuracy" in text and "added or wrong statements" in text
    assert "correctness" not in text


def test_partial_material_coverage_is_named_and_still_scored() -> None:
    data = scoring_input(case("a1", material_note="Only part of it."), case("a2"))
    report = score(data, FakeJudge({"reference_coverage": 0.5}))
    assert report.notes == ["a1: the material covers this question only partly. Only part of it."]
    assert report.aggregates["reference_coverage"] == {"mean": 0.5, "scored": 2, "total": 2}
    assert "a1: the material covers this question only partly" in render_markdown(report)
