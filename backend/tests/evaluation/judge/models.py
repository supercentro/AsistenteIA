"""Compares two judge models (change `rag-evaluation-pipeline`, decisions 33 to 36).

Same format, prompts, settings and inputs with both: only the model named in the address differs.
Stage 1 is the comparison of `formats` on the two failing inputs and stage 2 the validation of
`validation` on the working cases and controls, each read by the rules already fixed with the
candidate model in the place of the new format. `python -m tests.evaluation.judge.models
<directory>` reads a marked sheet. It adopts nothing and no score of it is used anywhere.
"""

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from random import Random
from typing import Any

from tests.evaluation.judge import formats, validation
from tests.evaluation.judge.formats import TracedJudge
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.safety import HarnessRefusedError

CURRENT = "gemini-3.1-flash-lite"  # the judge of a measurement run: the control
CANDIDATE = "gemini-3.5-flash-lite"
ARMS = ("current", "candidate")  # the control first
MODELS = {"current": CURRENT, "candidate": CANDIDATE}
# stage -> (planned requests, cap with the passing retries)
STAGES = {1: (formats.PLANNED, formats.CAP), 2: (validation.PLANNED, validation.CAP)}
FILES = ("models", "sheet", "key", "marks")
# An answered attempt whose output cannot be used. Every other breach is a matter of judgement.
TECHNICAL = frozenset(
    {
        "no usable output",
        "an answer did not finish with STOP",
        "not one verdict per statement",
        "no statement",
    }
)


async def compare(
    stage: int,
    cases: Mapping[Any, Any],
    judges: Mapping[str, TracedJudge],
    gate: RequestGate,
    *,
    save: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Stage 1 takes the cases by (run, case); stage 2 the fixed cases by identifier."""
    if stage == 1:
        return await formats.compare(cases, judges, gate, arms=ARMS, save=save)
    return await validation.compare(cases, judges, gate, arms=ARMS, save=save)


def sheet(
    stage: int, result: Mapping[str, Any], cases: Mapping[str, Any], random: Random
) -> tuple[dict[str, Any], dict[str, Any]]:
    """What a person marks, without model or score, and apart the key to it."""
    if stage == 1:
        return formats.sheet(result, random)
    return validation.sheet(result, cases, random)


def _reading_breaches(found: Mapping[str, Any]) -> list[dict[str, Any]]:
    """What stage 2 fails on as a whole, not attempt by attempt."""
    breaches: list[dict[str, Any]] = []
    share = found["correct_verdicts"]["candidate"]["share"]
    if share is not None and share < validation.MIN_SHARE:
        breaches.append({"arm": "candidate", "fault": "correct verdicts under 90 %"})
    for item in found["worse_items"]:
        text = f"{item}: wrong in both repetitions, right twice with the current model"
        breaches.append({"arm": "candidate", "fault": text})
    return breaches


def read_stage(
    stage: int,
    result: Mapping[str, Any],
    key: Mapping[str, Any],
    marks: Mapping[str, Any],
) -> dict[str, Any]:
    """The reading of one stage, its failures told apart by kind and arm."""
    if stage == 1:
        # Decisions 31 and 36: a list of the right length that repeats or replaces a statement
        # is not one verdict per statement.
        found = formats.read(result, key, marks, ARMS, by_text=True)
        faults = found["faults"]
    else:
        found = validation.read(result, key, marks, ARMS)
        faults = found["faults"] + _reading_breaches(found)
    breaches: dict[str, dict[str, list[dict[str, Any]]]] = {
        arm: {"technical": [], "semantic": []} for arm in ARMS
    }
    for fault in faults:
        # A fault of the candidate that does not decide stays in `faults` only.
        if fault["arm"] == "candidate" and not fault.get("decides", True):
            continue
        kind = "technical" if fault["fault"] in TECHNICAL else "semantic"
        breaches[fault["arm"]][kind].append(fault)
    unanswered = sum(
        a["arm"] == "candidate" and a["outcome"] in ("lost", "not_sent") for a in result["attempts"]
    )
    found["candidate_unanswered"] = unanswered
    failed = breaches["candidate"]
    kind_of = "technical" if failed["technical"] else "semantic" if failed["semantic"] else None
    return {"stage": stage} | found | {"kind": kind_of, "breaches": breaches}


def _removed(first: Mapping[str, Any]) -> bool:
    """Whether the first stage showed the candidate answering where the current model cannot."""
    reproduced = min(first["control_without_output"].values()) >= formats.CONTROL_FAILURES
    return reproduced and not first["candidate_unanswered"]


def _row(first: Mapping[str, Any], second: Mapping[str, Any] | None) -> str:
    """The table of decision 36, without the rows that need the other provider."""
    nothing = "Nothing is concluded and the other provider is not run"
    if first["reading"] == "inconclusive":
        return nothing
    if first["reading"] != "meets":
        if first["kind"] == "technical":
            return (
                "A technical failure on the known inputs: the other provider was not run, "
                "so no cause is claimed"
            )
        if _removed(first):
            return (
                "The candidate gave usable output in every attempt on the known inputs but broke "
                "the fixed rules: not adopted"
            )
        return (
            "The candidate's answered outputs break the fixed rules: not adopted; nothing is "
            "claimed about removing the failure"
        )
    if second is None:
        return "Stage 2 is pending: nothing is concluded yet"
    if second["reading"] == "meets":
        return (
            "The candidate meets the fixed rules on the known inputs, where the current model gave "
            "unusable output, and on the validation cases and controls; it is a candidate judge"
        )
    if second["reading"] == "inconclusive":
        return nothing
    if second["kind"] == "technical":
        return "The candidate gave an unusable output on a validation case or control: not adopted"
    return (
        "The candidate's answered outputs are usable but break the fixed rules on validation "
        "cases or controls: not adopted"
    )


def _also_current(first: Mapping[str, Any], second: Mapping[str, Any] | None) -> list[str]:
    """Where the current model broke the rules too: the rows compare nothing there."""
    notes = []
    if first["reading"] == "does not meet" and first["breaches"]["current"]["semantic"]:
        notes.append("The current model also broke the fixed rules in stage 1: see its breaches.")
    if second is None:
        return notes
    shares = [second.get("correct_verdicts", {}).get(arm, {}).get("share") for arm in ARMS]
    if all(share is not None and share < validation.MIN_SHARE for share in shares):
        notes.append("The current model was under 90 % of correct verdicts in stage 2 too.")
    if second["unanswered"]:
        notes.append(f"Stage 2: {second['unanswered']} attempts were lost or never sent.")
    items: dict[str, set[str]] = {
        arm: {
            f"{fault['case_id']}/{fault['metric']}"
            for breaches in second["breaches"][arm].values()
            for fault in breaches
            if "case_id" in fault
        }
        for arm in ARMS
    }
    shared = sorted(items["current"] & items["candidate"])
    if shared:
        notes.append(f"The current model also failed on {', '.join(shared)} in stage 2.")
    return notes


def experiment(first: Mapping[str, Any], second: Mapping[str, Any] | None) -> dict[str, str | None]:
    """What the two stages say together, and what that row does not show."""
    if second is not None and first["reading"] != "meets":
        raise HarnessRefusedError("there is no second stage when the first stage is not met")
    notes = []
    if first["reading"] == "does not meet":
        if min(first["control_without_output"].values()) < formats.CONTROL_FAILURES:
            notes.append(
                "The current model did not reproduce the failure on every input: the row does "
                "not show that the candidate removes it."
            )
        if first["unanswered"]:
            notes.append(f"{first['unanswered']} attempts were lost or never sent.")
    notes += _also_current(first, second)
    return {"row": _row(first, second), "note": " ".join(notes) or None}


def _files(directory: Path) -> dict[str, Any]:
    files: dict[str, Any] = {}
    for name in FILES:
        path = directory / f"{name}.json"
        if not path.is_file():
            raise HarnessRefusedError(f"{path} is missing")
        files[name] = json.loads(path.read_text(encoding="utf-8"))
    return files


def _read(directory: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """The report of a directory and its reading, the sheet checked against the key."""
    files = _files(directory)
    report = files["models"]
    try:
        stage = report["stage"]
        if stage == 1:
            formats._same_sheet(files | {"comparison": report}, ARMS)
        else:
            validation._same_sheet(files | {"validation": report}, ARMS)
        return report, read_stage(stage, report, files["key"], files["marks"])
    except (KeyError, TypeError) as fault:
        raise HarnessRefusedError(f"the files of {directory.name} are not whole") from fault


def first_stage(directory: Path) -> dict[str, Any]:
    """The reading that opens stage 2: a marked, real first stage of these two models that meets."""
    report, found = _read(directory)
    if (report.get("stage"), report.get("endpoint")) != (1, "provider"):
        raise HarnessRefusedError("the first stage has to be a stage 1 run against the provider")
    if report.get("judge_model") != MODELS:
        raise HarnessRefusedError("the first stage compared other models")
    if found["reading"] != "meets":
        raise HarnessRefusedError(f"the first stage reads `{found['reading']}`: no second stage")
    return found


def _verdicts(directory: Path) -> dict[str, list[dict[str, Any]]]:
    """Each statement of a stage 1 with its verdict, by attempt: listed, they decide nothing."""
    found: dict[str, list[dict[str, Any]]] = {}
    try:
        for arm in ARMS:
            path = directory / f"trace-{arm}.json"
            for entry in json.loads(path.read_text(encoding="utf-8")):
                if len(outputs := entry.get("outputs") or []) > 1:
                    judged = outputs[1].get("statements", [])
                    found[entry["run"]] = [
                        {"statement": item.get("statement"), "verdict": item.get("verdict")}
                        for item in judged
                    ]
    except (OSError, ValueError, KeyError, AttributeError) as fault:
        raise HarnessRefusedError(f"the trace of {directory.name} is not whole") from fault
    return found


def first_session(directory: Path) -> dict[str, Any]:
    """The first session of stage 1 that allows the one second session (decision 37): real,
    `inconclusive` for lost or unsent attempts alone. It is only read."""
    report, found = _read(directory)
    if (report.get("stage"), report.get("endpoint")) != (1, "provider"):
        raise HarnessRefusedError("the first session has to be a stage 1 run against the provider")
    if report.get("judge_model") != MODELS:
        raise HarnessRefusedError("the first session compared other models")
    if report.get("session") is not None:
        raise HarnessRefusedError("a second session is not the first of another: there is no third")
    if found["reading"] != "inconclusive":
        reading = found["reading"]
        raise HarnessRefusedError(f"the first session reads `{reading}`: no second session")
    if not found["unanswered"]:
        raise HarnessRefusedError("no attempt of the first session was lost or never sent")
    if min(found["control_without_output"].values()) < formats.CONTROL_FAILURES:
        raise HarnessRefusedError("the current model did not reproduce the failure on every input")
    if any(found["breaches"]["candidate"].values()):
        raise HarnessRefusedError("the candidate broke a rule in the first session")
    ran = {"revision": report.get("revision"), "requests": report.get("requests")}
    return found | ran | {"verdicts": _verdicts(directory)}


def _record(path: Path) -> Mapping[str, Any]:
    """A JSON object of a run, the only thing the comparison of two stages reads."""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fault:
        raise HarnessRefusedError(f"the run record {path} cannot be read") from fault
    if not isinstance(record, dict):
        raise HarnessRefusedError(f"the run record {path} cannot be read")
    return record


def _ground(directory: Path) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    """What the host command recorded beside a diagnostic directory, and what its report says."""
    record = _record(directory.resolve().parent / "diagnostic-run.json")
    return record, _record(directory / "models.json")


def check_same_ground(
    first: Path, *, revision: str, code: str, image: str, inputs: Mapping[str, str]
) -> None:
    """Stage 2 runs on what stage 1 ran on. `inputs` are the digests stage 2 uses, by file: each
    has to be the one stage 1 recorded. `revision` is only a name, so the code is compared too."""
    record, report = _ground(first)
    ran = report.get("inputs") or {}
    same = {
        "revision": record.get("revision") == report.get("revision") == revision,
        "code": record.get("code") == code,
        "image": record.get("image_ragas") == image,
        "inputs": bool(inputs) and all(ran.get(name) == found for name, found in inputs.items()),
    }
    differs = [name for name, holds in same.items() if not holds]
    if differs:
        raise HarnessRefusedError(f"stage 1 did not run on the same {', '.join(differs)}")


def check_same_material(first: Path, *, image: str, inputs: Mapping[str, str]) -> None:
    """A second session asks on the judge image and the input files of the first: its code, and
    so its revision, is new."""
    record, report = _ground(first)
    ran = report.get("inputs") or {}
    same = {
        "image": record.get("image_ragas") == image,
        "inputs": bool(inputs) and dict(ran) == dict(inputs),
    }
    differs = [name for name, holds in same.items() if not holds]
    if differs:
        raise HarnessRefusedError(f"the first session did not run on the same {', '.join(differs)}")


def _session(directory: Path) -> object:
    """2 for a second session of stage 1, nothing for any other run."""
    return _record(directory / "models.json").get("session")


def _beside(second: Path, first: Path | None) -> dict[str, Any]:
    """The first session, reported beside a second one that is read on its own."""
    if first is None:
        raise HarnessRefusedError("a second session is read with --first-session")
    found = first_session(first)
    record, report = _ground(second)
    check_same_material(
        first, image=str(record.get("image_ragas")), inputs=report.get("inputs") or {}
    )
    return found


def _decided_after(first: Mapping[str, Any]) -> str:
    return (
        "This is the second session of stage 1, decided after the first was seen: two sessions "
        "give the candidate two chances to be read without losses. The first (revision "
        f"{first['revision']}) stays `inconclusive`, with {first['unanswered']} attempts lost or "
        "never sent."
    )


def _show_first(first: Mapping[str, Any]) -> None:
    print(f"first session: {first['reading']}, {first['unanswered']} attempts lost or never sent")
    for arm, kinds in first["breaches"].items():
        print(f"  {arm}: {', '.join(f'{len(found)} {kind}' for kind, found in kinds.items())}")
    for label, judged in first["verdicts"].items():
        print(f"  {label}: {' '.join(str(item['verdict']) for item in judged)}")


def _check_both(first: Path, second: Path) -> None:
    """The two stages read together ran on the same ground, by their own records."""
    record, report = _ground(second)
    check_same_ground(
        first,
        revision=str(report.get("revision")),
        code=str(record.get("code")),
        image=str(record.get("image_ragas")),
        inputs=report.get("inputs") or {},
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tests.evaluation.judge.models")
    parser.add_argument("directory", type=Path, help="with models, sheet, key and marks")
    parser.add_argument("--first-stage", type=Path, help="of a stage 2: the directory of stage 1")
    parser.add_argument("--first-session", type=Path, help="with a second session of stage 1")
    args = parser.parse_args(argv)
    try:
        _, found = _read(args.directory)
        # The stage 1 this reading is about: its own, or the one a stage 2 follows.
        opening = args.directory if found["stage"] == 1 else args.first_stage
        earlier = None
        if opening is not None and _session(opening) is not None:
            earlier = _beside(opening, args.first_session)
        elif args.first_session is not None:
            raise HarnessRefusedError("--first-session is only for a second session of stage 1")
        if found["stage"] == 1:
            found["experiment"] = experiment(found, None)
        elif args.first_stage is not None:
            first = first_stage(args.first_stage)
            _check_both(args.first_stage, args.directory)
            found["experiment"] = experiment(first, found)
        if earlier is not None:
            found["first_session"] = earlier
            said = found["experiment"]["note"]
            found["experiment"]["note"] = " ".join(filter(None, [_decided_after(earlier), said]))
    except (HarnessRefusedError, ValueError) as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2
    text = json.dumps(found, indent=1, ensure_ascii=False) + "\n"
    (args.directory / "reading.json").write_text(text, encoding="utf-8")
    print(f"reading: {found['reading']}")
    for arm, kinds in found["breaches"].items():
        for kind, breaches in kinds.items():
            print(f"{arm}, {kind}: {len(breaches)}")
    if "experiment" in found:
        print(f"experiment: {found['experiment']['row']}")
        if found["experiment"]["note"]:
            print(f"note: {found['experiment']['note']}")
        if earlier is not None:
            _show_first(earlier)
    else:
        print("experiment: give --first-stage for the reading of both stages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
