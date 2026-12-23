"""Faithfulness scores against the owner's labels of the source-attribution review."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

SUPPORTING = {"supports_alone", "supports_jointly"}
NOT_SUPPORTING = {"does_not_support"}
BASE_LIMITS = (
    "The owner's 49 decisions are identical to earlier AI proposals, so they are not an "
    "independent measurement.",
    "A label judges one cited block against its statements; faithfulness judges the whole answer "
    "against every retrieved block.",
)


@dataclass(frozen=True)
class ContrastRow:
    case_id: str
    faithfulness: float
    human_supported: bool
    agrees: bool


@dataclass
class Contrast:
    rows: list[ContrastRow] = field(default_factory=list)
    negatives: int = 0  # answers the owner labelled as not supported
    limits: list[str] = field(default_factory=list)


def contrast(
    faithfulness: Mapping[str, float | None],
    decisions: Sequence[Mapping[str, Any]],
    mapping: Mapping[str, Mapping[str, Any]],
    *,
    run: str,
    faithful_at: float,
) -> Contrast:
    """Only answers that both cover; `ambiguous` and `no_claim` decide nothing."""
    human: dict[str, bool] = {}
    for decision in decisions:
        pair = mapping.get(decision["id"], {})
        if pair.get("kind") != "real" or pair.get("run") != run:
            continue
        label = decision["label"]
        if label in SUPPORTING | NOT_SUPPORTING:
            case_id = pair["case_id"]
            human[case_id] = human.get(case_id, True) and label in SUPPORTING
    result = Contrast(limits=list(BASE_LIMITS))
    for case_id, supported in sorted(human.items()):
        value = faithfulness.get(case_id)
        if value is None:
            continue
        agrees = (value >= faithful_at) == supported
        result.rows.append(ContrastRow(case_id, value, supported, agrees))
    result.negatives = sum(1 for row in result.rows if not row.human_supported)
    if not result.negatives:
        result.limits.append(
            "The labels cover no answer labelled as not supported: the contrast cannot show "
            "whether the judge detects unfaithful answers."
        )
    return result
