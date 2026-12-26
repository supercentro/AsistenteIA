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


def shipped(folder: Path, noise: float) -> Path:
    bodies = three()
    entry = dict(calibrate(files(folder, *bodies)).entries[0], noise=noise)
    runs = {f"s{at}.json": body for at, body in enumerate(bodies)}
    return write(folder, runs, calibrations=[entry])


def test_a_shipped_entry_must_follow_from_its_runs(tmp_path: Path) -> None:
    exact, tampered = tmp_path / "exact", tmp_path / "tampered"
    exact.mkdir()
    tampered.mkdir()

    assert verify_shipped(shipped(exact, noise=0.2)) == []
    assert verify_shipped(shipped(tampered, noise=0.5)) != []


def test_an_entry_whose_runs_are_not_shipped_is_wrong(tmp_path: Path) -> None:
    folder = shipped(tmp_path, noise=0.2)
    manifest = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    manifest["runs"] = manifest["runs"][:2]
    (folder / "index.json").write_text(json.dumps(manifest), encoding="utf-8")

    assert verify_shipped(folder) != []
