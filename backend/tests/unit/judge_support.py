"""Builders shared by the tests of change `rag-evaluation-framework` (fictitious data only)."""

from typing import Any

from tests.evaluation.judge.inputs import ScoringCase, ScoringInput


def case(case_id: str = "a1", **more: Any) -> ScoringCase:
    values: dict[str, Any] = {
        "case_id": case_id,
        "kind": "answerable",
        "question": "Que es una clave primaria?",
        "history": [],
        "answer": "Identifica cada fila [1].",
        "blocks": ["La clave primaria identifica cada fila."],
        "reference": "Identifica de forma unica cada fila.",
        "cited_ranks": [1],
        "fallback": False,
    }
    values.update(more)
    return ScoringCase(**values)


def scoring_input(*cases: ScoringCase, **more: Any) -> ScoringInput:
    values: dict[str, Any] = {
        "golden_set_version": "fixture-1",
        "golden_set_digest": "d" * 64,
        "reference_version": "v1",
        "reference_digest": "r" * 64,
        "source_report": "report.json",
        "source_sha256": "s" * 64,
        "generator_model": "generator-x",
        "source_revision": "abc1234",
        "embedder": "local",
        "citation": {"answerable": {"n": 2, "supported": 0.5, "fallback": 0.0}},
        "retrieval": {"answerable": {"hit1": 0.5, "mrr": 0.6, "refused": 0.0}},
        "cases": list(cases),
        "excluded": [],
    }
    values.update(more)
    return ScoringInput(**values)
