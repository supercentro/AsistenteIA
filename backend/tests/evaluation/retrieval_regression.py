"""Retrieval compared case by case with a committed reference (change `rag-regression-detection`).

    python -m tests.evaluation.retrieval_regression compare --report <report .json>
    python -m tests.evaluation.retrieval_regression write-reference --report <a> --report <b>

It reads files only: no database, no model provider. A lost case is never offset by a gain
elsewhere, and a case without outcome is a gap of the measurement, not a loss.
"""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from tests.evaluation.cases import GoldenSetError, golden_set_digest, load_golden_set

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "retrieval_reference.json"
OK, REGRESSION, REFUSED, REVIEW, INCOMPLETE, UNCALIBRATED = range(6)
# What makes two reports comparable; the rest of the configuration is what is under test.
IDENTITY = ("golden_set_digest", "embedder")
CONFIGURATION = ("top_k", "threshold", "embedding_model")

Text = Annotated[str, Field(min_length=1, max_length=200)]


class RefusedError(Exception):
    """Nothing is compared or written."""


class Outcome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    case_id: Text
    kind: Text
    hit_rank: Annotated[int, Field(ge=1)] | None
    refused: bool | None
    passed: bool | None
    denied: bool
    leaked: bool


class Header(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True, strict=True)

    mode: Literal["retrieval"]
    golden_set_version: Text
    golden_set_digest: Text
    embedder: Literal["local", "fake"]
    embedding_model: Text
    top_k: int
    threshold: float
    revision: Text


class RetrievalReport(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    header: Header
    outcomes: list[Outcome]


class Repeated(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    runs: int
    identical: bool
    revisions: list[str]


class Reference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["retrieval-reference/1"]
    header: Header
    repeated: Repeated | None = None
    outcomes: list[Outcome]


@dataclass
class Findings:
    regressions: list[str] = field(default_factory=list)
    review: list[str] = field(default_factory=list)
    gains: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    differences: list[str] = field(default_factory=list)


def _by_case(outcomes: Sequence[Outcome]) -> dict[str, Outcome]:
    found = {outcome.case_id: outcome for outcome in outcomes}
    if len(found) != len(outcomes):
        raise RefusedError("a case has more than one outcome")
    return found


def _read[Model: BaseModel](model: type[Model], path: Path) -> Model:
    try:
        return model.model_validate_json(path.read_bytes())
    except (OSError, ValueError, RecursionError):
        kind = "reference" if model is Reference else "retrieval report"
        raise RefusedError(f"{path.name!r} is not a readable {kind}") from None


def _golden_ids(root: Path, digest: str) -> list[str]:
    try:
        golden = load_golden_set(root)
    except GoldenSetError as error:
        raise RefusedError(str(error)) from None
    if golden_set_digest(root) != digest:
        raise RefusedError("the report was not measured on this golden set")
    return [case.id for case in golden.cases]


def _worse(before: Outcome, after: Outcome) -> str | None:
    """Why the case is a regression, or None."""
    if after.denied != before.denied:
        return "access is no longer denied" if before.denied else "access is now denied"
    if before.hit_rank is not None and after.hit_rank is None:
        return "no accepted source is reached any more"
    # Every case that is not about missing material is expected to keep finding something.
    if before.passed is None and before.refused is False and after.refused:
        return "it is now refused"
    if before.passed is False and after.passed:
        return "an unanswerable question now passes the threshold"
    return None


def _unmeasured(outcome: Outcome, *, unanswerable: bool) -> bool:
    return not outcome.denied and (
        outcome.refused is None or (unanswerable and outcome.passed is None)
    )


def compare(reference: Reference, report: RetrievalReport, golden_ids: Sequence[str]) -> Findings:
    for name in IDENTITY:
        if getattr(reference.header, name) != getattr(report.header, name):
            raise RefusedError(f"not comparable: the {name} differs from the reference")
    found = Findings(
        differences=[
            f"{name} {getattr(reference.header, name)} -> {getattr(report.header, name)}"
            for name in CONFIGURATION
            if getattr(reference.header, name) != getattr(report.header, name)
        ]
    )
    before, after = _by_case(reference.outcomes), _by_case(report.outcomes)
    for case_id in dict.fromkeys([*golden_ids, *before]):
        old, new = before.get(case_id), after.get(case_id)
        if new is not None and new.leaked:  # absolute: whatever the reference recorded
            found.regressions.append(f"{case_id}: the isolation check failed")
        if old is None or new is None:
            found.missing.append(case_id)
            continue
        if new.leaked:
            continue
        if new.denied == old.denied and _unmeasured(new, unanswerable=old.passed is not None):
            found.missing.append(case_id)
            continue
        reason = _worse(old, new)
        if reason is not None:
            found.regressions.append(f"{case_id}: {reason}")
        elif old.hit_rank is not None and new.hit_rank is not None and new.hit_rank > old.hit_rank:
            found.review.append(f"{case_id}: rank {old.hit_rank} -> {new.hit_rank}")
        elif (old.hit_rank is None and new.hit_rank is not None) or (
            old.passed and new.passed is False
        ):
            found.gains.append(case_id)
    expected = {*golden_ids, *before}
    found.regressions += [
        f"{case_id}: the isolation check failed"
        for case_id, new in after.items()
        if new.leaked and case_id not in expected
    ]
    return found


def verdict(findings: Findings, reference: Reference) -> tuple[int, str]:
    calibrated = (
        reference.repeated is not None
        and reference.repeated.runs >= 2
        and reference.repeated.identical
    )
    if findings.regressions:
        return REGRESSION, "regression (also incomplete)" if findings.missing else "regression"
    if findings.missing:
        return INCOMPLETE, "incomplete"
    if not calibrated:
        return UNCALIBRATED, "uncalibrated"
    if findings.review:
        return REVIEW, "review"
    return OK, "ok"


def _compare(args: argparse.Namespace) -> int:
    if len(args.report) != 1:
        raise RefusedError("compare takes one --report")
    reference = _read(Reference, args.reference)
    report = _read(RetrievalReport, args.report[0])
    ids = _golden_ids(args.golden_set, report.header.golden_set_digest)
    findings = compare(reference, report, ids)
    code, name = verdict(findings, reference)
    print(f"result: {name}")
    for label, items in (
        ("regression", findings.regressions),
        ("review", findings.review),
        ("missing", findings.missing),
        ("gain", findings.gains),
        ("differs", findings.differences),
    ):
        for item in items:
            print(f"{label}: {item}")
    return code


def _write_reference(args: argparse.Namespace) -> int:
    if len(args.report) != 2:
        raise RefusedError("write-reference takes two --report of separate runs")
    if args.reference.exists() and not args.replace:
        raise RefusedError("a reference exists: use --replace to replace it")
    first, second = (_read(RetrievalReport, path) for path in args.report)
    # Two runs differ at least in their timings: identical bytes are one run given twice.
    if args.report[0].read_bytes() == args.report[1].read_bytes():
        raise RefusedError("the two reports are the same run")
    for name in (*IDENTITY, *CONFIGURATION):
        if getattr(first.header, name) != getattr(second.header, name):
            raise RefusedError(f"the two reports differ in the {name}")
    one, two = _by_case(first.outcomes), _by_case(second.outcomes)
    unstable = sorted(case for case in set(one) | set(two) if one.get(case) != two.get(case))
    if unstable:
        raise RefusedError("the measurement is not repeatable: " + ", ".join(unstable))
    absent = sorted(set(_golden_ids(args.golden_set, first.header.golden_set_digest)) - set(one))
    if absent:
        raise RefusedError("the reports lack outcomes: " + ", ".join(absent))
    reference = Reference(
        schema_version="retrieval-reference/1",
        header=first.header,
        repeated=Repeated(
            runs=2,
            identical=True,
            revisions=[first.header.revision, second.header.revision],
        ),
        outcomes=first.outcomes,
    )
    try:
        args.reference.write_text(
            reference.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    except OSError:
        # An unhandled error would exit 1, which means regression.
        raise RefusedError(f"{args.reference.name!r} cannot be written") from None
    leaks = [item.case_id for item in first.outcomes if item.leaked]
    print(f"reference written: {len(first.outcomes)} cases")
    if leaks:
        print("warning, these cases fail the isolation check: " + ", ".join(leaks))
    return OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tests.evaluation.retrieval_regression", description=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("compare", "write-reference"):
        command = sub.add_parser(name)
        command.add_argument("--report", type=Path, action="append", required=True)
        command.add_argument("--reference", type=Path, default=REFERENCE)
        command.add_argument("--golden-set", type=Path, default=HERE / "golden_set")
        if name == "write-reference":
            command.add_argument("--replace", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _compare(args) if args.command == "compare" else _write_reference(args)
    except RefusedError as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    raise SystemExit(main())
