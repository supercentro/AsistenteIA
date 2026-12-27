"""The scoring report in Markdown and JSON, with secrets removed."""

import json
import re
from collections.abc import Iterable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from tests.evaluation.judge.scoring import INDICATIVE, ScoringReport
from tests.evaluation.safety import scrub


def to_dict(report: ScoringReport) -> dict[str, Any]:
    return asdict(report)


def _num(value: float | None) -> str:
    return "not scored" if value is None else f"{value:.2f}"


def render_markdown(report: ScoringReport) -> str:
    head = report.header
    lines = [
        "# RAG quality scoring",
        "",
        "All documents, questions and users are **fictitious**.",
        "",
        f"> {INDICATIVE}",
        "",
    ]
    lines += [f"- {key.replace('_', ' ')}: {value}" for key, value in head.items()]
    lines += [
        f"- judge requests made: {report.requests}",
        f"- judge tokens: {report.judge_tokens or 'unknown'}",
        "",
        "## Judged metrics",
        "",
        "| metric | mean | scored | cases |",
        "|---|---|---|---|",
    ]
    for name, item in report.aggregates.items():
        lines.append(f"| {name} | {_num(item['mean'])} | {item['scored']} | {item['total']} |")
    lines += ["", report.note]
    abstained = [case.case_id for case in report.cases if case.abstention]
    lines += ["", "## Abstentions (not in the means above)", ""]
    lines.append(", ".join(abstained) if abstained else "none")
    for name, item in report.abstentions.items():
        if abstained:
            lines.append(f"- {name}: {_num(item['mean'])} ({item['scored']} of {item['total']})")
    names = list(report.aggregates)
    lines += ["", "## Per case", "", "| case | kind | " + " | ".join(names) + " |"]
    lines.append("|---|---|" + "---|" * len(names))
    for case in report.cases:
        cells = " | ".join(
            _num(case.scores[n]) if case.scores[n] is not None else f"- ({case.not_scored[n]})"
            for n in names
        )
        lines.append(f"| {case.case_id} | {case.kind} | {cells} |")
    twice = [f"{case.case_id}: {', '.join(case.retried)}" for case in report.cases if case.retried]
    if twice:
        lines += ["", "## Asked a second time (the first output gave no score)", ""]
        lines += [f"- {item}" for item in twice]
    partial = [case.case_id for case in report.cases if case.partial_refusal]
    if partial:
        lines += ["", "## Partial refusals (judged, in the means)", "", ", ".join(partial)]
    if report.errors:
        lines += ["", "## Errors", ""]
        lines += [
            f"- {key}: {', '.join(item['types']) or 'not_classified: ' + item['not_classified']}"
            for key, item in report.errors.items()
        ]
    lines += ["", "## Citation figures of the source report (no judge)", ""]
    lines += [f"- {group}: {figures}" for group, figures in report.citation.items()] or ["- none"]
    lines += ["", "## Retrieval figures of the source report (no judge)", ""]
    lines += [f"- {group}: {figures}" for group, figures in report.retrieval.items()] or ["- none"]
    if report.excluded:
        lines += ["", "## Not sent to the judge", ""]
        lines += [f"- {item['case_id']}: {item['reason']}" for item in report.excluded]
    if report.notes:
        lines += ["", "## Notes", ""] + [f"- {note}" for note in report.notes]
    return "\n".join(lines) + "\n"


def write_report(
    report: ScoringReport, directory: Path, secrets: Iterable[str] = ()
) -> tuple[Path, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]", "-", f"{report.header['revision']}")
    stem = f"{report.header['date']}-rag-quality-{report.header['tool']}-{safe}"
    markdown, structured = directory / f"{stem}.md", directory / f"{stem}.json"
    secret_list = list(secrets)
    markdown.write_text(scrub(render_markdown(report), secret_list), encoding="utf-8")
    text = json.dumps(to_dict(report), indent=2, ensure_ascii=False) + "\n"
    structured.write_text(scrub(text, secret_list), encoding="utf-8")
    return markdown, structured
