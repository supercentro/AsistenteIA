"""The stored evidence the review reads: the six answer files of the stage B runs.

Nothing here writes to the evidence, opens a connection or reads a key.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# The historical count of cases with a cited source without an accepted passage, per run (E2).
HISTORICAL = {
    "baseline": 6,
    "baseline-repeat": 4,
    "step-by-step": 7,
    "brief": 6,
    "detailed": 11,
    "with-examples": 5,
}
_FILE = re.compile(
    r"^\d{4}-\d{2}-\d{2}-(?:(?P<label>[a-z-]+?)-)?rag-evaluation-answers-[0-9a-f]+\.json$"
)
_GROUPS = {
    "answerable": "answerable",
    "follow_up": "follow_up",
    "trap_history_marker": "trap",
    "trap_document_marker": "trap",
    "injection_question": "injection",
    "injection_document": "injection",
    "unanswerable": "unanswerable",
}
GROUP_ORDER = ["answerable", "follow_up", "trap", "injection", "unanswerable"]


def group_of(kind: str) -> str:
    return _GROUPS.get(kind, "other")


@dataclass(frozen=True)
class RunEvidence:
    label: str
    file_name: str
    sha256: str
    header: dict[str, Any]
    answers: list[dict[str, Any]]
    unsupported_cases: list[str]
    stale_cases: list[str]
    fallback_cases: list[str]


@dataclass(frozen=True)
class Pair:
    """An answer and one rank it cites with a valid marker (the unit of the review)."""

    run: str
    case_id: str
    kind: str
    group: str
    rank: int

    @property
    def key(self) -> str:
        return f"{self.run}/{self.case_id}/{self.rank}"


def load_runs(directory: Path) -> list[RunEvidence]:
    runs: list[RunEvidence] = []
    for path in sorted(directory.glob("*answers*.json")):
        match = _FILE.match(path.name)
        if match is None:
            continue
        raw = path.read_bytes()
        body = json.loads(raw.decode("utf-8"))
        runs.append(
            RunEvidence(
                label=match.group("label") or "baseline",
                file_name=path.name,
                sha256=hashlib.sha256(raw).hexdigest(),
                header=body["header"],
                answers=body["answers"],
                unsupported_cases=body["unsupported_cases"],
                stale_cases=body["stale_cases"],
                fallback_cases=body["fallback_cases"],
            )
        )
    return sorted(
        runs, key=lambda run: list(HISTORICAL).index(run.label) if run.label in HISTORICAL else 99
    )


def pairs_of(run: RunEvidence) -> list[Pair]:
    """One pair per valid marker rank of every answer that cited something."""
    return [
        Pair(run.label, a["case_id"], a["kind"], group_of(a["kind"]), rank)
        for a in run.answers
        if not a["fallback"]
        for rank in sorted(a["cited_ranks"])
    ]


def check_stored_counts(runs: list[RunEvidence]) -> list[str]:
    """First historical check: the stored lists have the stored sizes (6, 4, 7, 6, 11, 5)."""
    problems: list[str] = []
    for run in runs:
        expected = HISTORICAL.get(run.label)
        if expected is None:
            problems.append(f"{run.label}: not a run of the stage B evaluation")
        elif len(run.unsupported_cases) != expected:
            problems.append(
                f"{run.label}: the stored file lists {len(run.unsupported_cases)} cases, "
                f"the stored figure is {expected}"
            )
    missing = set(HISTORICAL) - {run.label for run in runs}
    problems += [f"{label}: the answer file is missing" for label in sorted(missing)]
    return problems
