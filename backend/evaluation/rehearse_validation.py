"""The stand-in of the format validation rehearsal, and the marks its statements stand for.

`expected` answers the listed claims of the case it is asked about with the expected verdicts;
`accepting` answers the same claims and finds every one supported. Offline only. Run on a
rehearsed directory, `python rehearse_validation.py <directory>` writes the marks of its sheet,
also for a rehearsed stage of the model comparison (in stage 1 every claim is marked covered:
the stand-in states none of them, so only the outcomes are rehearsed).
"""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tests.evaluation.judge import formats
from tests.evaluation.judge.answers import strip_citation_markers, strip_source_footer
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.validation_cases import ADDED_SENTENCE, CLAIMS, NONCOMMITTAL
from tests.evaluation.safety import HarnessRefusedError

SNIPPET = 50  # characters of an answer or reference that name a case


def _says(text: str, value: str) -> bool:
    return strip_citation_markers(value.split("\n")[0], 5)[:SNIPPET] in text


def _case(text: str, cases: dict[str, ScoringCase], metric: str) -> str:
    """The case the request is about: coverage is split from the reference, the rest by answer."""
    if ADDED_SENTENCE in text:
        return "C1"
    for case_id in NONCOMMITTAL:
        case = cases[case_id]
        value = case.reference if metric == "reference_coverage" else case.answer
        assert value is not None  # noqa: S101 - every case of the validation has a reference
        if _says(text, strip_source_footer(value)):
            return case_id
    raise HarnessRefusedError("the stand-in does not recognise the request")


def _verdicts(text: str, accepting: bool) -> dict[str, Any]:
    found: dict[str, set[bool | None]] = {}
    for claims in CLAIMS.values():
        for claim, supported in claims.values():
            if claim in text:
                found.setdefault(claim, set()).add(supported)
    items = []
    for claim in sorted(found, key=text.index):
        values = found[claim]
        # The same claim of coverage is found in `follow-04` and not in C2, its answer without it.
        # A claim without an expected verdict is answered as supported.
        supported = values != {False} if len(values) == 1 else "clave foránea" in text
        items.append({"statement": claim, "reason": "ok", "verdict": int(accepting or supported)})
    return {"statements": items}


def answer(text: str, schema: str, cases: dict[str, ScoringCase], oracle: str) -> dict[str, Any]:
    accepting = oracle == "accepting"
    if "noncommittal" in schema:
        case_id = _case(text, cases, "answer_relevancy")
        case = cases[case_id]
        question = case.standalone or case.question
        said = int(not accepting and NONCOMMITTAL[case_id])
        return {"question": question, "noncommittal": said}
    if "verdict" in schema:
        return _verdicts(text, accepting)
    metric = "reference_coverage" if "claims" in schema else "faithfulness"
    claims = CLAIMS[(_case(text, cases, metric), metric)]
    key = "claims" if metric == "reference_coverage" else "statements"
    return {key: [claim for claim, _ in claims.values()]}


def marks(sheet: dict[str, Any]) -> dict[str, Any]:
    """Each statement matched to the claim with its text: only a stand-in writes them that way."""
    found: dict[str, Any] = {}
    for item in sheet["items"]:
        if item["metric"] == "answer_relevancy":
            found[item["id"]] = {"same_question": True}
            continue
        claims = CLAIMS[(item["case_id"], item["metric"])]
        ids = {claim: name for name, (claim, _) in claims.items()}
        matched = [[ids[s]] if s in ids else True for s in item["statements"]]
        found[item["id"]] = {"statements": matched, "wrong": []}
    return found


def main(argv: Sequence[str]) -> int:
    directory = Path(argv[0])
    path = directory / "models.json"
    path = path if path.is_file() else directory / "validation.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("endpoint") != "stand-in":
        print("refused: only the marks of a rehearsal are written", file=sys.stderr)
        return 2
    sheet = json.loads((directory / "sheet.json").read_text(encoding="utf-8"))
    if report.get("stage") == 1:
        found = {
            item["id"]: {"covered": list(formats.CLAIMS[item["case_id"]]), "wrong": []}
            for item in sheet["items"]
            if item["statements"]
        }
    else:
        found = marks(sheet)
    text = json.dumps(found, indent=1, ensure_ascii=False) + "\n"
    (directory / "marks.json").write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
