"""Label files, controls, the agreement rule, the owner queue and sample (design D4, D6).

Pure functions over plain data: nothing here reads a file, opens a connection or calls a model.
"""

import math
import random
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from tests.evaluation.source_review.untrusted import repeats_a_payload

LABELS = {"supports_alone", "supports_jointly", "does_not_support", "no_claim", "ambiguous"}
SUPPORTING = {"supports_alone", "supports_jointly"}
QUEUE_CEILING = 100
OVERALL_ERROR_LIMIT = 0.10
KIND_ERROR_LIMIT = 0.25
AMBIGUOUS_LIMIT = 0.25
DISAGREEMENT_LIMIT = 0.20
SAMPLE_SHARE = 0.10
SAMPLE_MINIMUM = 20
SMALL_CATEGORY = 10
MAX_REASON = 300
_FILE_KEYS = {"reviewer", "prompt_sha256", "read_only", "labels"}
_ENTRY_KEYS = {"id", "label", "reason"}


class LabelFileError(ValueError):
    """The label file cannot be used as a whole."""


class QueueTooLargeError(RuntimeError):
    """The owner queue is over the ceiling: the owner decides before anything is labelled."""


@dataclass
class ReviewerLabels:
    reviewer: str
    labels: dict[str, str] = field(default_factory=dict)
    flagged: set[str] = field(default_factory=set)
    rejected: list[str] = field(default_factory=list)


def validate_label_file(body: Any, packet_ids: set[str], prompt_sha256: str) -> ReviewerLabels:
    """Strict schema: a bad file is refused, a bad entry is rejected and its pair stays pending."""
    if not isinstance(body, dict) or set(body) != _FILE_KEYS:
        raise LabelFileError("the label file does not have exactly the expected fields")
    if body["reviewer"] not in {"A", "B"}:
        raise LabelFileError("the reviewer must be A or B")
    if body["prompt_sha256"] != prompt_sha256:
        raise LabelFileError("the prompt digest is not the one of the fixed reviewer prompt")
    if not isinstance(body["read_only"], str) or not body["read_only"].strip():
        raise LabelFileError("the attestation of reading only the packet file is missing")
    if not isinstance(body["labels"], list):
        raise LabelFileError("labels must be a list")
    result = ReviewerLabels(body["reviewer"])
    counts = Counter(
        e["id"] for e in body["labels"] if isinstance(e, dict) and isinstance(e.get("id"), str)
    )
    for index, item in enumerate(body["labels"]):
        if not isinstance(item, dict) or set(item) != _ENTRY_KEYS:
            result.rejected.append(f"entry {index}: wrong fields")
            continue
        identifier, label, reason = item["id"], item["label"], item["reason"]
        if not isinstance(identifier, str) or not isinstance(label, str):
            result.rejected.append(f"entry {index}: id and label must be text")
        elif identifier not in packet_ids:
            result.rejected.append(f"entry {index}: unknown identifier")
        elif counts[identifier] > 1:
            result.rejected.append(f"{identifier}: duplicated")
        elif label not in LABELS:
            result.rejected.append(f"{identifier}: label outside the set")
        elif not isinstance(reason, str) or len(reason) > MAX_REASON:
            result.rejected.append(f"{identifier}: reason missing or too long")
        elif label in {"does_not_support", "ambiguous"} and not reason.strip():
            result.rejected.append(f"{identifier}: a reason is required for {label}")
        else:
            result.labels[identifier] = label
            if repeats_a_payload(reason):
                result.flagged.add(identifier)
    return result


@dataclass(frozen=True)
class ControlStats:
    errors: dict[str, int]
    total: dict[str, int]
    ambiguous: int
    missing: int = 0

    @property
    def reliable(self) -> bool:
        """Every control answered, at most 10% wrong overall, 25% in a kind, 25% ambiguous."""
        answered = sum(self.total.values())
        if answered == 0 or self.missing:
            return False
        if self.ambiguous / answered > AMBIGUOUS_LIMIT:
            return False
        if sum(self.errors.values()) / answered > OVERALL_ERROR_LIMIT:
            return False
        return all(
            self.total[kind] == 0 or self.errors[kind] / self.total[kind] <= KIND_ERROR_LIMIT
            for kind in self.total
        )


def control_stats(
    labels: Mapping[str, str], mapping: Mapping[str, Mapping[str, Any]]
) -> ControlStats:
    errors = {"positive": 0, "easy_negative": 0, "hard_negative": 0}
    total = dict.fromkeys(errors, 0)
    ambiguous = 0
    missing = 0
    for identifier, entry in mapping.items():
        if entry["kind"] != "control":
            continue
        if identifier not in labels:
            missing += 1
            continue
        kind, label = entry["type"], labels[identifier]
        total[kind] += 1
        if label == "ambiguous":
            ambiguous += 1
        elif kind == "positive":
            errors[kind] += label not in SUPPORTING
        else:
            errors[kind] += label != "does_not_support"
    return ControlStats(errors, total, ambiguous, missing)


@dataclass
class Outcome:
    agreed: dict[str, str] = field(default_factory=dict)
    queue: dict[str, str] = field(default_factory=dict)
    pending: list[str] = field(default_factory=list)


def agree(
    mapping: Mapping[str, Mapping[str, Any]],
    a: Mapping[str, str],
    b: Mapping[str, str],
    *,
    reliable: tuple[bool, bool],
    flagged: set[str],
) -> Outcome:
    outcome = Outcome()
    for identifier, entry in mapping.items():
        if entry["kind"] != "real":
            continue
        if identifier not in a or identifier not in b:
            outcome.pending.append(identifier)
        elif not all(reliable):
            outcome.queue[identifier] = "unreliable reviewer"
        elif identifier in flagged:
            outcome.queue[identifier] = "label repeats an injected payload"
        elif a[identifier] == b[identifier] and a[identifier] != "ambiguous":
            outcome.agreed[identifier] = a[identifier]
        elif "ambiguous" in (a[identifier], b[identifier]):
            outcome.queue[identifier] = "ambiguous"
        else:
            outcome.queue[identifier] = "disagreement"
    return outcome


def require_queue_within_ceiling(queue: Mapping[str, str]) -> None:
    if len(queue) > QUEUE_CEILING:
        raise QueueTooLargeError(
            f"the owner queue has {len(queue)} pairs, over the ceiling of {QUEUE_CEILING}: "
            "the owner decides whether to repeat the review, change the prompt or reduce the scope"
        )


def owner_sample(agreed: Mapping[str, str], *, seed: int) -> set[str]:
    """Stratified sample of the agreed pairs; categories with fewer than 10 are taken whole."""
    by_category: dict[str, list[str]] = {}
    for identifier, category in sorted(agreed.items()):
        by_category.setdefault(category, []).append(identifier)
    target = max(SAMPLE_MINIMUM, math.ceil(SAMPLE_SHARE * len(agreed)))
    rng = random.Random(seed)  # noqa: S311 - a reproducible sample, not a secret
    chosen: set[str] = set()
    for _category, ids in sorted(by_category.items()):
        if len(ids) < SMALL_CATEGORY:
            chosen.update(ids)
        else:
            share = max(1, round(target * len(ids) / len(agreed)))
            chosen.update(rng.sample(ids, min(share, len(ids))))
    return chosen


@dataclass(frozen=True)
class Confirmation:
    status: dict[str, str]
    rates: dict[str, float]
    overall_rate: float


def confirm(
    agreed: Mapping[str, str],
    sample: set[str],
    owner: Mapping[str, str],
    *,
    human: bool = True,
) -> Confirmation:
    """Compare the labels of the sample with the agreed ones; 20% not confirms.

    Only a human decision file can confirm. When `human` is false (decisions written by an AI)
    the same comparison is reported as an AI cross-check and never as a confirmation.
    """
    answered = {i for i in sample if i in owner}
    disagreements = {i for i in answered if owner[i] != agreed[i]}
    overall = len(disagreements) / len(answered) if answered else 0.0
    status: dict[str, str] = {}
    rates: dict[str, float] = {}
    for category in sorted(set(agreed.values())):
        in_sample = [i for i in sample if agreed[i] == category]
        done = [i for i in in_sample if i in owner]
        if not done or len(done) < len(in_sample):
            status[category] = "pending_owner"
            continue
        rate = sum(owner[i] != agreed[i] for i in done) / len(done)
        rates[category] = rate
        over = rate >= DISAGREEMENT_LIMIT or overall >= DISAGREEMENT_LIMIT
        if human:
            status[category] = "not_confirmed" if over else "confirmed"
        else:
            status[category] = "ai_cross_check_disagrees" if over else "ai_cross_check_agrees"
    return Confirmation(status, rates, overall)


def settle(queue: Mapping[str, str], owner: Mapping[str, str]) -> dict[str, str]:
    """The owner's decision for every queued pair they have decided; the rest stay queued."""
    return {identifier: owner[identifier] for identifier in queue if identifier in owner}


def validate_owner_decisions(body: Any, mapping: Mapping[str, Mapping[str, Any]]) -> dict[str, str]:
    """The owner's decisions: only real pairs of the packets and labels of the closed set."""
    if (
        not isinstance(body, dict)
        or not isinstance(body.get("decisions"), list)
        or not set(body) <= {"decisions", "source"}
        or ("source" in body and not isinstance(body["source"], str))
    ):
        raise LabelFileError("the decision file needs a list of decisions and an optional source")
    decisions: dict[str, str] = {}
    for item in body["decisions"]:
        if not isinstance(item, dict) or set(item) != {"id", "label", "date"}:
            raise LabelFileError("each owner decision needs exactly id, label and date")
        identifier, label = item["id"], item["label"]
        real = isinstance(identifier, str) and mapping.get(identifier, {}).get("kind") == "real"
        if not real or not isinstance(label, str) or label not in LABELS:
            raise LabelFileError(
                "an owner decision names an unknown pair or a label outside the set"
            )
        decisions[identifier] = label
    return decisions


def decisions_source(body: Any) -> str:
    """Who wrote the decision file: `owner` or the name given; `unspecified` when absent."""
    source = body.get("source") if isinstance(body, dict) else None
    return source if isinstance(source, str) and source.strip() else "unspecified"
