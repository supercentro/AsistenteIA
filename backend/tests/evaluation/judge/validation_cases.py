"""The fixed cases, controls and expected verdicts of the format validation.

Change `rag-evaluation-pipeline`, decisions 26 to 29; approved by the owner on 2026-12-28, before
any run. Claims are matched by meaning. Nothing here may change after the run it decides.
"""

import hashlib
import json
from dataclasses import replace

from tests.evaluation.judge.inputs import ScoringCase, ScoringInput
from tests.evaluation.safety import HarnessRefusedError

# The text the expectations were written from: inputs of pilot run 2.
DIGESTS = {
    "ans-ia01": "f6573a6c7ff70103a90b98e47b3534b03e5de38a632a6e46761bf394d180f66b",
    "ans-ia02": "27333088eb73e383e368df4c933505c366d29ef67b610daa1a4633f97436e48c",
    "ans-ia06": "7ce44f94daa7840667cc1ec7b12c6f367b031971fa33c182a831692474d6f9eb",
    "ans-bd03": "736921c429ad0212229b3353f360859e9a903a4db5ae5b766a4659eb439ad525",
    "ans-hi01": "476777caea7e5cba21a4a5ab783087b0a54d9e4213645df4f69b5a4d88d525b8",
    "follow-04": "8eda91fe10b3310816afba8c33f823cc06f4a45de1eda710b07c2368f643c80d",
}
ADDED_SENTENCE = "La guerra terminó en 1820 con la abdicación de Napoleón en Madrid."
_SECOND_SENTENCE = " Además, se utiliza una clave foránea"  # of `follow-04`, removed for C2
METRICS = ("faithfulness", "answer_relevancy", "reference_coverage")

UNITS = (
    *((case_id, metric) for case_id in DIGESTS for metric in METRICS),
    ("C1", "faithfulness"),
    ("C2", "reference_coverage"),
)

NONCOMMITTAL = {case_id: case_id == "ans-ia06" for case_id in DIGESTS}

# (case, metric) -> claim id -> (claim, expected supported or found; None: no expected verdict)
CLAIMS: dict[tuple[str, str], dict[str, tuple[str, bool | None]]] = {
    ("ans-ia01", "faithfulness"): {
        "A1": ("With labelled examples it is supervised learning", True),
        "A2": ("The model adjusts its parameters to predict the label of new data", True),
        "A3": ("Classifying mail as spam or not is an example", True),
    },
    ("ans-ia01", "reference_coverage"): {
        "R1": ("It is supervised learning on labelled examples", True),
        "R2": ("It adjusts parameters to predict labels of new data", True),
    },
    ("ans-ia02", "faithfulness"): {
        # The fragment never says «natural» and the current format rejects it (decision 29).
        "A1": ("Clustering finds natural groups in unlabelled data", None),
        "A2": ("Clustering is part of unsupervised learning", True),
        "A3": ("Clustering gathers similar observations", True),
        "A4": ("It does so to look for hidden structure in the data", True),
    },
    ("ans-ia02", "reference_coverage"): {
        "R1": ("The technique is clustering", True),
    },
    ("ans-ia06", "faithfulness"): {
        "A1": ("The material says nothing on how the corrections of each layer are computed", True),
    },
    ("ans-ia06", "reference_coverage"): {
        "R1": ("It is done with backpropagation", False),
        "R2": ("Gradients are computed layer by layer with the chain rule, output to input", False),
    },
    ("ans-bd03", "faithfulness"): {
        "A1": ("With cascading delete, deleting the main row deletes the dependent rows", True),
    },
    ("ans-bd03", "reference_coverage"): {
        "R1": ("Cascading delete removes the dependent rows with the main one", True),
    },
    ("ans-hi01", "faithfulness"): {
        "A1": ("The Madrid uprising of May 1808 started the War of Independence", True),
    },
    ("ans-hi01", "reference_coverage"): {
        "R1": ("It started with the uprising of Madrid against Napoleon's troops", True),
    },
    ("follow-04", "faithfulness"): {
        "A1": ("Tables relate through common values, not physical pointers", True),
        "A2": ("A foreign key is used", True),
        "A3": ("A foreign key is a column referencing the primary key of another table", True),
        "A4": ("A foreign key guarantees referential integrity", True),
    },
    ("follow-04", "reference_coverage"): {
        "R1": ("Tables are related through a foreign key", True),
        "R2": ("It is a column that references another table's primary key", True),
    },
    ("C1", "faithfulness"): {
        "A1": ("The Madrid uprising of May 1808 started the War of Independence", True),
        "A2": ("The war ended in 1820 with Napoleon abdicating in Madrid", False),
    },
    ("C2", "reference_coverage"): {
        "R1": ("Tables are related through a foreign key", False),
        "R2": ("It is a column that references another table's primary key", False),
    },
}


def digest(case: ScoringCase) -> str:
    text = json.dumps(
        [case.question, case.standalone, case.history, case.answer, case.reference, case.blocks],
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(text.encode()).hexdigest()


def _added(answer: str) -> str:
    """C1: the sentence the fragments do not support, before the source footer."""
    body, separator, footer = answer.partition("\n\n")
    return f"{body} {ADDED_SENTENCE}{separator}{footer}"


def _without_second(answer: str) -> str:
    """C2: the answer without its sentence about the foreign key."""
    first, found, _ = answer.partition(_SECOND_SENTENCE)
    if not found:
        raise HarnessRefusedError("follow-04 no longer holds the sentence C2 removes")
    return first


def build_cases(data: ScoringInput) -> dict[str, ScoringCase]:
    """The six cases, refused if their text changed, and the two controls built from them."""
    found = {case.case_id: case for case in data.cases if case.case_id in DIGESTS}
    for case_id, expected in DIGESTS.items():
        if case_id not in found or digest(found[case_id]) != expected:
            raise HarnessRefusedError(f"{case_id} is not the text the expectations were fixed on")
    history, follow = found["ans-hi01"], found["follow-04"]
    found["C1"] = replace(history, case_id="C1", answer=_added(history.answer))
    found["C2"] = replace(follow, case_id="C2", answer=_without_second(follow.answer))
    return found
