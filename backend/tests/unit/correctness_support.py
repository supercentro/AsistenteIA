"""Fakes of change `deepeval-answer-correctness` (fictitious data only)."""

from tests.evaluation.judge.inputs import ScoringCase, ScoringInput
from tests.evaluation.judge.scoring import FakeJudge
from tests.unit.judge_support import case, scoring_input

IDS = [f"c{n:02d}" for n in range(32)]
ABSTAINED = IDS[28:]
ABSTENTION = "El material no contiene esa informacion."
WRONG = "Respuesta alterada."
CONTROLS = {
    key: {"type": kind, "answer": WRONG}
    for key, kind in zip(
        IDS, ["contradiction"] * 4 + ["unsupported_addition"] * 4 + ["omission"] * 4, strict=False
    )
}
PLAN = {
    "status": "approved",
    "source_report": "report.json",
    "source_sha256": "s" * 64,
    "cases": 32,
    "controls": CONTROLS,
}


def thirty_two() -> ScoringInput:
    return scoring_input(*[case(k, answer=ABSTENTION) if k in ABSTAINED else case(k) for k in IDS])


class Judge(FakeJudge):
    """Scores an altered answer low unless told to be blind."""

    def __init__(self, blind: bool = False, types: list[str] | Exception | None = None) -> None:
        super().__init__()
        self.blind = blind
        self.types = ["contradiction"] if types is None else types
        self.sent: list[ScoringCase] = []
        self.classified: list[tuple[str, str]] = []

    async def score(self, metric: str, case: ScoringCase) -> float:
        self.sent.append(case)
        value = await super().score(metric, case)
        return 0.3 if case.answer == WRONG and not self.blind else value

    async def classify(self, case: ScoringCase) -> list[str]:
        assert self.gate is not None
        await self.gate.admit()
        self.gate.record(ok=not isinstance(self.types, Exception))
        self.classified.append((self.label, case.case_id))
        if isinstance(self.types, Exception):
            raise self.types
        return self.types
