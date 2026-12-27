"""Noise and mean threshold from repeated runs (change `rag-evaluation-pipeline`). Synthetic."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.judge.calibration import calibrate, verify_shipped
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.quality_support import result, write

METRIC = "ragas.faithfulness"


def made(run_id: str, one: float, two: float, **changes: Any) -> dict[str, Any]:
    body = result(run_id=run_id * 16, configuration="c" * 64, **changes)
    body["cases"][0]["metrics"][0]["score"] = one
    body["cases"][1]["metrics"][0]["score"] = two
    return body


def files(folder: Path, *bodies: dict[str, Any]) -> list[Path]:
    paths = []
    for at, body in enumerate(bodies):
        path = folder / f"r{at}.json"
        path.write_text(json.dumps(body), encoding="utf-8")
        paths.append(path)
    return paths


def three() -> list[dict[str, Any]]:
    return [made("a", 1.0, 0.5), made("b", 0.9, 0.5), made("c", 1.0, 0.3)]


def test_noise_is_the_widest_case_and_threshold_the_widest_mean(tmp_path: Path) -> None:
    (entry,) = calibrate(files(tmp_path, *three())).entries

    assert (entry["metric"], entry["noise"]) == (METRIC, pytest.approx(0.2))
    # means 0.75, 0.70, 0.65: the widest pair differs by 0.10
    assert entry["mean_drop_threshold"] == pytest.approx(0.1)
    assert entry["run_ids"] == ["a" * 16, "b" * 16, "c" * 16]


def test_answers_that_change_between_runs_are_listed(tmp_path: Path) -> None:
    bodies = three()
    bodies[2]["cases"][0]["abstention"] = True

    assert calibrate(files(tmp_path, *bodies)).changed_answers == ["one"]


def broken(name: str) -> list[dict[str, Any]]:
    bodies = three()
    if name == "two runs":
        return bodies[:2]
    if name == "a run twice":
        return [bodies[0], bodies[1], bodies[1]]
    last = bodies[2]
    if name == "another revision":
        last["revision"] = "other"
    elif name == "another generator":
        last["generator_model"] = "other"
    elif name == "another series":
        last["judge_model"] = "other"
    elif name == "another configuration":
        last["configuration"] = "d" * 64
    elif name == "no configuration":
        for body in bodies:
            del body["configuration"]
    elif name == "a stand-in":
        for body in bodies:
            body["endpoint"] = "stand-in"
    elif name == "an absent case":
        del last["cases"][2]
        last["absent"] = [{"case_id": "abs", "reason": "answer_call_failed"}]
    elif name == "a lost score":
        last["cases"][0]["metrics"][0]["score"] = None
    elif name == "other cases":
        del last["cases"][2]
    return bodies


@pytest.mark.parametrize(
    "name",
    [
        "two runs", "a run twice", "another revision", "another generator", "another series",
        "another configuration", "no configuration", "a stand-in", "an absent case",
        "a lost score", "other cases",
    ],
)  # fmt: skip
def test_runs_that_are_not_equivalent_and_whole_give_no_entry(tmp_path: Path, name: str) -> None:
    with pytest.raises(HarnessRefusedError):
        calibrate(files(tmp_path, *broken(name)))


def record(folder: Path, bodies: list[dict[str, Any]], *more: dict[str, Any]) -> None:
    """What the pipeline writes after each real run."""
    runs = [
        {
            "run": f"run-{at}",
            "date": body.get("date", "2026-01-02"),
            "configuration": body["configuration"],
            "results": {"ragas": {"run_id": body["run_id"], "whole": True}},
        }
        for at, body in enumerate([*bodies, *more])
    ]
    (folder / "pipeline-runs.json").write_text(json.dumps(runs), encoding="utf-8")


def shipped(folder: Path, noise: float) -> Path:
    # Separate days, as real runs are: the first one is the reference.
    bodies = [dict(body, date=f"2026-01-0{at + 2}") for at, body in enumerate(three())]
    entry = dict(calibrate(files(folder, *bodies)).entries[0], noise=noise)
    runs = {f"s{at}.json": body for at, body in enumerate(bodies)}
    record(folder, bodies)
    return write(folder, runs, calibrations=[entry])


def test_a_shipped_entry_must_follow_from_its_runs(tmp_path: Path) -> None:
    exact, tampered = tmp_path / "exact", tmp_path / "tampered"
    exact.mkdir()
    tampered.mkdir()

    assert verify_shipped(shipped(exact, noise=0.2), exact / "pipeline-runs.json") == []
    assert verify_shipped(shipped(tampered, noise=0.5), tampered / "pipeline-runs.json") != []


def test_an_entry_whose_runs_are_not_shipped_is_wrong(tmp_path: Path) -> None:
    folder = shipped(tmp_path, noise=0.2)
    manifest = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    manifest["runs"] = manifest["runs"][:2]
    (folder / "index.json").write_text(json.dumps(manifest), encoding="utf-8")

    assert verify_shipped(folder, folder / "pipeline-runs.json") != []


def test_a_case_of_another_class_does_not_widen_the_noise(tmp_path: Path) -> None:
    bodies = three()
    bodies[2]["cases"][1]["partial_refusal"] = True  # its score differs by 0.2

    found = calibrate(files(tmp_path, *bodies))

    assert found.entries[0]["noise"] == pytest.approx(0.1)
    assert found.changed_answers == ["two"]


def dated(folder: Path, baseline: str, dates: tuple[str, str, str]) -> Path:
    bodies = [dict(body, date=date) for body, date in zip(three(), dates, strict=True)]
    entry = calibrate(files(folder, *bodies)).entries[0]
    runs = {f"s{at}.json": body for at, body in enumerate(bodies)}
    record(folder, bodies)
    return write(folder, runs, calibrations=[entry], baselines={baseline})


ORDERED = ("2026-01-02", "2026-01-03", "2026-01-04")


@pytest.mark.parametrize(
    ("name", "baseline", "dates", "wrong"),
    [
        ("earliest", "s0.json", ORDERED, False),
        ("a-later-one", "s1.json", ORDERED, True),
        ("unordered", "s0.json", ("2026-01-02", "2026-01-02", "2026-01-04"), True),
    ],
)
def test_the_reference_of_a_calibrated_series_is_its_earliest_run(
    tmp_path: Path, name: str, baseline: str, dates: tuple[str, str, str], wrong: bool
) -> None:
    assert (
        bool(verify_shipped(dated(tmp_path, baseline, dates), tmp_path / "pipeline-runs.json"))
        is wrong
    )


def test_a_whole_run_that_was_left_out_fails_the_publication(tmp_path: Path) -> None:
    folder = shipped(tmp_path, noise=0.2)
    bodies = [dict(body, date=f"2026-01-0{at + 2}") for at, body in enumerate(three())]
    left_out = made("d", 0.1, 0.1, date="2026-01-01")
    record(folder, bodies, left_out)

    assert any(
        "left out" in found for found in verify_shipped(folder, folder / "pipeline-runs.json")
    )


def test_a_calibration_without_a_run_record_fails(tmp_path: Path) -> None:
    folder = shipped(tmp_path, noise=0.2)

    assert verify_shipped(folder, folder / "absent.json") != []


def test_every_metric_of_a_series_uses_the_same_runs(tmp_path: Path) -> None:
    bodies = [*three(), made("d", 1.0, 0.5)]
    for body in bodies:
        for case in body["cases"]:
            case["metrics"].append(dict(case["metrics"][0], metric="ragas.other"))
        body["aggregates"]["ragas.other"] = body["aggregates"][METRIC]
    first = calibrate(files(tmp_path, *bodies[:3])).entries[0]
    second = calibrate(files(tmp_path, *bodies[1:])).entries[1]
    record(tmp_path, bodies)
    runs = {f"s{at}.json": body for at, body in enumerate(bodies)}
    folder = write(tmp_path, runs, calibrations=[first, second])

    assert any("same runs" in f for f in verify_shipped(folder, folder / "pipeline-runs.json"))
