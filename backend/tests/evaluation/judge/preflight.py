"""Refusals that must happen before an authorisation is used."""

from collections.abc import Collection, Mapping
from typing import Any

from tests.evaluation.judge.answers import is_abstention
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput
from tests.evaluation.judge.references import References
from tests.evaluation.safety import HarnessRefusedError

# faithfulness 2, relevancy 1, reference coverage 2
FAITHFULNESS_REQUESTS, RELEVANCY_REQUESTS, COVERAGE_REQUESTS = 2, 1, 2
# The frozen golden set v0.2 the archived answers belong to.
GOLDEN_SET_DIGEST = "568aef76a3d0da4b99e27698ba4cb71077f94b9fda427576f58cc727cf924c3d"
REQUESTS_PER_CONTROL = 2
SPIKE_CEILING = 200  # raised from 165 by the owner on 2026-12-22
FULL_CEILING = 250


def _requests(case: ScoringCase, label: str, done: Collection[tuple[str, str, str]]) -> int:
    wanted = {"faithfulness": FAITHFULNESS_REQUESTS}
    if not case.history or case.standalone:
        wanted["answer_relevancy"] = RELEVANCY_REQUESTS
    if case.reference:
        wanted["reference_coverage"] = COVERAGE_REQUESTS
    return sum(n for metric, n in wanted.items() if (label, case.case_id, metric) not in done)


def check_provenance(data: ScoringInput, refs: References) -> None:
    """Only the committed golden set and approved texts go to the provider (against mistakes)."""
    if data.golden_set_digest != GOLDEN_SET_DIGEST:
        raise HarnessRefusedError("the input is not of the committed golden set")
    if data.reference_digest != refs.digest or any(
        case.reference != refs.approved(case.case_id)
        or case.standalone != refs.approved_standalone(case.case_id)
        for case in data.cases
    ):
        raise HarnessRefusedError("the input does not match the approved texts: export again")


def preflight(
    data: ScoringInput,
    plan: Mapping[str, Any] | None,
    max_requests: int,
    *,
    done: Collection[tuple[str, str, str]] = (),
) -> int:
    """The planned requests, retries not included, or a refusal. `done` needs none."""
    ceiling = SPIKE_CEILING if plan else FULL_CEILING
    if max_requests > ceiling:
        raise HarnessRefusedError(f"the cap exceeds the ceiling of {ceiling} requests")
    by_id = {case.case_id: case for case in data.cases}
    if plan:
        missing = [key for key in plan["cases"] if key not in by_id or not by_id[key].reference]
        if missing:
            raise HarnessRefusedError(f"no approved reference for: {', '.join(missing)}")
        alone = [k for k in plan["cases"] if by_id[k].history and not by_id[k].standalone]
        if alone:
            raise HarnessRefusedError(f"no approved standalone question for: {', '.join(alone)}")
        abstained = [key for key in plan["cases"] if is_abstention(by_id[key].answer)]
        if abstained:
            raise HarnessRefusedError(f"abstention in the spike plan: {', '.join(abstained)}")
        planned = sum(
            _requests(by_id[key], label, done)
            for label in ("pass-1", "pass-2")
            for key in plan["cases"]
        )
        planned += REQUESTS_PER_CONTROL * sum(
            ("control", key, "faithfulness") not in done for key in plan["controls"]
        )
    else:
        if not any(case.reference for case in data.cases):
            raise HarnessRefusedError("no case has an approved reference: export again")
        planned = sum(_requests(case, "", done) for case in data.cases)
    if planned > max_requests:
        raise HarnessRefusedError(f"{planned} planned requests do not fit under the cap")
    return planned
