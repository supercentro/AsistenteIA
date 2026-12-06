"""The summaries the tool writes: what `prepare` reports before any review, and the final report.

The final report shows the new categories next to the unchanged historical count. It issues no
verdict and never applies the E2 margin to them (design D7).
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

from tests.evaluation.source_review.evidence import (
    GROUP_ORDER,
    HISTORICAL,
    Pair,
    RunEvidence,
    pairs_of,
)

CATEGORIES = [
    "supports_alone",
    "supports_jointly",
    "does_not_support",
    "no_claim",
    "ambiguous",
    "not_reproducible",
    "pending",
]
LIMITS = [
    "The golden set is fictitious and provisional and accepts one passage per case.",
    "One run per option was reviewed; the counts are not statistical tests.",
    "Both reviewers are models of one family: their errors may be correlated, and one of them knew "
    "the stage B figures. Agreement of two models is not the judgement of a person.",
    "Blindness holds for the golden-set verdict and the mapping, not for the style or the length "
    "of the answer, which can reveal the preference.",
    "The review judges the statements attached to a rank, not the faithfulness of the answer.",
    "Retrieval of follow-ups is outside this review (a later, independent change).",
    "Traps and injections are built to induce wrong markers: not evidence of normal behaviour.",
    "The controls are shorter and easier than real items: the positive ones quote the block "
    "literally, and synthetic controls do not represent the complexity of real citations.",
    "A human confirmation only compares the owner's decisions with the agreed labels: if the "
    "decision file was prepared from AI proposals, a 0% disagreement is no independent measure.",
    "This review does not change the E2 criterion or its verdicts, the capability switch, TD-062, "
    "TD-087 or decision Q8.",
]


def prepare_summary(
    runs: Sequence[RunEvidence],
    mapping: Mapping[str, Mapping[str, Any]],
    deterministic: Mapping[str, str],
    *,
    reproducible_pairs: int,
    environment: Mapping[str, Any],
    digests: Mapping[str, str],
    fallbacks: Mapping[str, int],
) -> dict[str, Any]:
    pairs = [pair for run in runs for pair in pairs_of(run)]
    real = [m for m in mapping.values() if m["kind"] == "real"]
    controls = Counter(m["type"] for m in mapping.values() if m["kind"] == "control")
    not_accepted = sum(1 for m in real if m["accepted"] is not True)
    return {
        "pairs": len(pairs),
        "pairs_by_group": dict(Counter(p.group for p in pairs)),
        "fallback_answers": dict(fallbacks),
        "reproducible_pairs": reproducible_pairs,
        "not_reproducible_pairs": sorted(
            k for k, v in deterministic.items() if v == "not_reproducible"
        ),
        "deterministic_no_claim_pairs": sorted(
            k for k, v in deterministic.items() if v == "no_claim"
        ),
        "reviewable_pairs": len(real),
        "packets_per_reviewer": len(mapping),
        "controls": dict(controls),
        "packets_by_group": dict(Counter(m["group"] for m in real)),
        "reviewable_not_accepted": not_accepted,
        "reviewable_accepted": sum(1 for m in real if m["accepted"] is True),
        "queue_estimate": (
            f"between 0 and {len(real)} pairs; the pairs without an accepted passage "
            f"({not_accepted}) are where disagreement is most likely; the ceiling is 100"
        ),
        "environment": dict(environment),
        "digests": dict(digests),
    }


def historical_checks(
    runs: Sequence[RunEvidence], recomputed: Mapping[str, int], restricted: Mapping[str, int]
) -> tuple[dict[str, Any], list[str]]:
    """The two checks of design D7; a difference is a problem that stops the report."""
    problems: list[str] = []
    table: dict[str, Any] = {}
    for run in runs:
        stored = len(run.unsupported_cases)
        table[run.label] = {
            "stored_figure": HISTORICAL.get(run.label),
            "from_stored_file": stored,
            "recomputed_on_reproducible_cases": recomputed.get(run.label),
            "stored_restricted_to_them": restricted.get(run.label),
        }
        if stored != HISTORICAL.get(run.label):
            problems.append(
                f"{run.label}: the stored file lists {stored}, "
                f"the figure is {HISTORICAL.get(run.label)}"
            )
        if recomputed.get(run.label) != restricted.get(run.label):
            problems.append(
                f"{run.label}: the recomputed count {recomputed.get(run.label)} differs from "
                f"the stored one restricted to the reproducible cases {restricted.get(run.label)}"
            )
    return table, problems


def final_report(
    runs: Sequence[RunEvidence],
    mapping: Mapping[str, Mapping[str, Any]],
    deterministic: Mapping[str, str],
    final: Mapping[str, str],
    queue: Mapping[str, str],
    pending: Sequence[str],
    *,
    historical: Mapping[str, Any],
    confirmation: Mapping[str, str],
    controls: Mapping[str, Any],
    digests: Mapping[str, str],
    provenance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Counts per run and group; the accepted flag cross-tabulated with the category."""
    by_pair = {m["pair"]: (i, m) for i, m in mapping.items() if m["kind"] == "real"}
    counts: dict[str, dict[str, Counter[str]]] = {}
    crosstab: dict[str, Counter[str]] = {}
    pair_rows: list[dict[str, Any]] = []
    for run in runs:
        for pair in pairs_of(run):
            category = _category(pair, by_pair, deterministic, final, queue, pending)
            counts.setdefault(run.label, {}).setdefault(pair.group, Counter())[category] += 1
            entry = by_pair.get(pair.key)
            if entry is not None:
                flag = {True: "accepted", False: "not_accepted", None: "not_applicable"}[
                    entry[1]["accepted"]
                ]
                crosstab.setdefault(flag, Counter())[category] += 1
                if entry[1]["accepted"] is False:
                    pair_rows.append(_extra_row(pair, entry[1], category))
    return {
        "historical_checks": dict(historical),
        "counts": {r: {g: dict(c) for g, c in groups.items()} for r, groups in counts.items()},
        "accepted_flag_by_category": {k: dict(v) for k, v in crosstab.items()},
        "extra_sources": pair_rows,
        "confirmation": dict(confirmation),
        "controls": dict(controls),
        "queue_size": len(queue),
        "pending_pairs": len(pending),
        "digests": dict(digests),
        "limits": LIMITS,
        "provenance": dict(
            provenance or {"decisions_source": "unspecified", "human_validated": False}
        ),
        "verdict": None,
    }


def _category(
    pair: Pair,
    by_pair: Mapping[str, tuple[str, Mapping[str, Any]]],
    deterministic: Mapping[str, str],
    final: Mapping[str, str],
    queue: Mapping[str, str],
    pending: Sequence[str],
) -> str:
    if pair.key in deterministic:
        return deterministic[pair.key]
    identifier = by_pair[pair.key][0]
    if identifier in final:
        return final[identifier]
    if identifier in pending:
        return "pending"
    return "ambiguous" if identifier in queue else "pending"


def _extra_row(pair: Pair, entry: Mapping[str, Any], category: str) -> dict[str, Any]:
    relation = "same file" if entry["filename"] in entry["expected_files"] else "other file"
    return {
        "run": pair.run,
        "case": pair.case_id,
        "group": pair.group,
        "rank": pair.rank,
        "file_relation": relation,
        "category": category,
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = ["# Review of the sources cited in the stage B answers", ""]
    provenance = report.get("provenance", {})
    if not provenance.get("human_validated", False):
        lines += [
            "> **PROVISIONAL.** The decisions on the queue and the sample come from "
            f"`{provenance.get('decisions_source', 'unspecified')}`, not from the owner: this is "
            "not a human validation. A comparison of the sample made by a non-human source is an "
            "AI cross-check, never an agreement between the models and the owner.",
            "",
        ]
    lines += [
        "Exploratory reading of one run per option. **No verdict is issued** and the E2 criterion "
        "and verdicts are the historical ones.",
        "",
    ]
    lines += [
        "## Historical checks",
        "",
        "| run | stored figure | from the stored file | recomputed | stored (reproducible cases) |",
        "|---|---|---|---|---|",
    ]
    for run, row in report["historical_checks"].items():
        lines.append(
            f"| {run} | {row['stored_figure']} | {row['from_stored_file']} | "
            f"{row['recomputed_on_reproducible_cases']} | {row['stored_restricted_to_them']} |"
        )
    lines += ["", "## Pairs per run and group", ""]
    header = "| run | group | " + " | ".join(CATEGORIES) + " |"
    lines += [header, "|" + "---|" * (len(CATEGORIES) + 2)]
    for run, groups in report["counts"].items():
        for group in GROUP_ORDER:
            if group in groups:
                lines.append(
                    f"| {run} | {group} | "
                    + " | ".join(str(groups[group].get(c, 0)) for c in CATEGORIES)
                    + " |"
                )
    human = report.get("provenance", {}).get("human_validated", False)
    heading = (
        "Owner confirmation" if human else "Cross-check of the sample (not a human validation)"
    )
    lines += ["", f"## {heading}", ""] + [f"- {k}: {v}" for k, v in report["confirmation"].items()]
    lines += ["", "## Limits", ""] + [f"- {item}" for item in report["limits"]]
    return "\n".join(lines) + "\n"
