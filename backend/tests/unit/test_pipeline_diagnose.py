"""The host command of the diagnostic: one container, one authorisation, nothing else."""

import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

from tests.evaluation.pipeline import diagnose as command
from tests.evaluation.pipeline.__main__ import IMAGES
from tests.evaluation.pipeline.diagnose import main
from tests.evaluation.pipeline.docker import Result
from tests.evaluation.pipeline.plan import code_digest
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.test_judge_models import lost, written
from tests.unit.test_pipeline import KEY, FakeDocker


class DiagnosticDocker(FakeDocker):
    requests = 12

    def _stage(self, stage: str, command: list[str]) -> Result:
        self.ran.append(stage)
        report = "comparison" if "--compare-formats" in command else "diagnostic"
        report = "validation" if "--validate-format" in command else report
        report = "models" if "--compare-models" in command else report
        out = self._host(command, f"/run/diagnostic/{report}.json")
        self._spend(command, self.requests)
        self._write(out, {"requests": self.requests, "targets": []})
        return Result(0, f"echo {KEY}")


def ledger(tmp_path: Path, authorised: int = 20, spent: int = 0) -> Path:
    path = tmp_path / "ledger.json"
    body = {"authorised_total": authorised, "spent": spent, "entries": []}
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def argv(tmp_path: Path, *extra: str) -> list[str]:
    return [
        "--run-dir", str(tmp_path / "diag"), "--revision", "abc", "--allow-real-provider",
        "--ledger", str(tmp_path / "ledger.json"), "--daily-limit", "500", "--used-today", "0",
        *extra,
    ]  # fmt: skip


def test_it_reserves_the_cap_records_its_mode_and_settles(tmp_path: Path) -> None:
    path, docker = ledger(tmp_path), DiagnosticDocker()

    assert main(argv(tmp_path), {"GOOGLE_API_KEY": KEY}, docker) == 0

    body = json.loads(path.read_text("utf-8"))
    assert body["spent"] == 12 and body["entries"][0]["mode"] == "diagnostic"
    assert not (tmp_path / "pipeline-runs.json").exists()
    assert not docker.alive and docker.ran == ["diagnose"]
    assert not any(KEY in part for command in docker.commands for part in command)
    for file in (tmp_path / "diag").rglob("*"):
        assert not file.is_file() or KEY not in file.read_text("utf-8")


@pytest.mark.parametrize(
    ("authorised", "spent", "extra"),
    [(489, 489, []), (19, 0, []), (20, 0, ["--used-today", "481"])],
)
def test_without_authorisation_or_room_nothing_is_created(
    tmp_path: Path, authorised: int, spent: int, extra: list[str]
) -> None:
    ledger(tmp_path, authorised, spent)
    docker = DiagnosticDocker()

    assert main(argv(tmp_path, *extra), {"GOOGLE_API_KEY": KEY}, docker) == 2

    assert not docker.ran and not any(c[1:3] == ["network", "create"] for c in docker.commands)


def test_the_plan_sends_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path, docker = ledger(tmp_path, 489, 489), DiagnosticDocker()
    before = path.read_text("utf-8")

    assert main(argv(tmp_path, "--plan"), {}, docker) == 0

    shown = capsys.readouterr().out
    assert "12 requests" in shown and "cap 20" in shown and "would be refused" in shown
    assert path.read_text("utf-8") == before and not (tmp_path / "diag").exists()
    assert not docker.ran


def test_a_rehearsal_needs_no_key_no_ledger_and_no_outside_network(tmp_path: Path) -> None:
    docker = DiagnosticDocker()

    code = main(["--run-dir", str(tmp_path / "diag"), "--rehearse"], {}, docker)

    assert code == 0
    created = next(c for c in docker.commands if c[1:3] == ["network", "create"])
    assert "--internal" in created
    assert any("rehearse.py" in command for command in docker.commands)


def test_an_output_the_console_cannot_show_does_not_break_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Bars(DiagnosticDocker):
        def _stage(self, stage: str, command: list[str]) -> Result:
            done = super()._stage(stage, command)
            return Result(done.code, "Loading \u2588\u2588\nrun-2 follow-02: not reproduced\n")

    console = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)
    ledger(tmp_path)

    code = main(argv(tmp_path), {"GOOGLE_API_KEY": KEY}, Bars())

    console.flush()
    assert code == 0 and b"follow-02: not reproduced" in console.buffer.getvalue()


@pytest.mark.parametrize("code", [1, 125, 137])
def test_a_failed_container_says_where_to_look(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], code: int
) -> None:
    class Dies(DiagnosticDocker):
        def _stage(self, stage: str, command: list[str]) -> Result:
            return Result(code, f"docker: Error response from daemon {KEY}")

    ledger(tmp_path)

    assert main(argv(tmp_path), {"GOOGLE_API_KEY": KEY}, Dies()) == 2

    shown = capsys.readouterr()
    assert f"exit {code}" in shown.err and "diagnose.log" in shown.err
    assert KEY not in shown.out + shown.err


def test_the_comparison_reserves_its_own_cap_and_names_itself(tmp_path: Path) -> None:
    path, docker = ledger(tmp_path, 50), DiagnosticDocker()

    assert main(argv(tmp_path, "--compare-formats"), {"GOOGLE_API_KEY": KEY}, docker) == 0

    body = json.loads(path.read_text("utf-8"))
    assert body["spent"] == 12 and body["entries"][0]["mode"] == "diagnostic"
    assert body["entries"][0]["note"].startswith("format comparison ")
    staged = next(c for c in docker.commands if "diagnose.py" in c)
    assert "--compare-formats" in staged


@pytest.mark.parametrize(("authorised", "extra"), [(49, []), (50, ["--used-today", "451"])])
def test_the_comparison_is_refused_without_room_for_its_cap(
    tmp_path: Path, authorised: int, extra: list[str]
) -> None:
    ledger(tmp_path, authorised)
    docker = DiagnosticDocker()

    code = main(argv(tmp_path, "--compare-formats", *extra), {"GOOGLE_API_KEY": KEY}, docker)

    assert code == 2 and not docker.ran


def test_the_plan_of_the_comparison_shows_its_cost(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger(tmp_path, 509, 497)

    assert main(argv(tmp_path, "--compare-formats", "--plan"), {}, DiagnosticDocker()) == 0

    shown = capsys.readouterr().out
    assert "40 requests" in shown and "cap 50" in shown and "12 left of 509" in shown


def test_a_rehearsal_can_cut_and_lose_answers(tmp_path: Path) -> None:
    docker = DiagnosticDocker()
    words = ["--compare-formats", "--rehearse", "--cut", "2", "--fail-after", "7"]

    assert main(["--run-dir", str(tmp_path / "diag"), *words], {}, docker) == 0

    staged = next(c for c in docker.commands if "rehearse.py" in c)
    assert staged[staged.index("--cut") + 1] == "2"
    assert staged[staged.index("--fail-after") + 1] == "7"


def test_the_validation_reserves_its_own_cap_and_takes_only_pilot_run_two(tmp_path: Path) -> None:
    path, docker = ledger(tmp_path, 160), DiagnosticDocker()

    assert main(argv(tmp_path, "--validate-format"), {"GOOGLE_API_KEY": KEY}, docker) == 0

    body = json.loads(path.read_text("utf-8"))
    assert body["spent"] == 12 and body["entries"][0]["mode"] == "diagnostic"
    assert body["entries"][0]["note"].startswith("format validation ")
    staged = next(c for c in docker.commands if "diagnose.py" in c)
    assert "--validate-format" in staged
    assert [p.name for p in (tmp_path / "diag" / "inputs").iterdir()] == ["run-2.json"]


@pytest.mark.parametrize(("authorised", "extra"), [(159, []), (160, ["--used-today", "341"])])
def test_the_validation_is_refused_without_room_for_its_cap(
    tmp_path: Path, authorised: int, extra: list[str]
) -> None:
    ledger(tmp_path, authorised)
    docker = DiagnosticDocker()

    code = main(argv(tmp_path, "--validate-format", *extra), {"GOOGLE_API_KEY": KEY}, docker)

    assert code == 2 and not docker.ran


def test_the_plan_of_the_validation_shows_its_cost(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger(tmp_path, 547, 527)

    assert main(argv(tmp_path, "--validate-format", "--plan"), {}, DiagnosticDocker()) == 0

    shown = capsys.readouterr().out
    assert "136 requests" in shown and "cap 160" in shown and "20 left of 547" in shown
    assert "ans-ia06" in shown and "C2" in shown and "would be refused" in shown


def test_only_one_of_the_two_formats_commands_at_a_time(tmp_path: Path) -> None:
    ledger(tmp_path, 547)
    docker = DiagnosticDocker()

    words = argv(tmp_path, "--validate-format", "--compare-formats")

    assert main(words, {"GOOGLE_API_KEY": KEY}, docker) == 2 and not docker.ran


@pytest.mark.parametrize("oracle", ["expected", "accepting"])
def test_a_rehearsal_of_the_validation_can_choose_what_the_stand_in_answers(
    tmp_path: Path, oracle: str
) -> None:
    docker = DiagnosticDocker()
    words = ["--validate-format", "--rehearse", "--oracle", oracle]

    assert main(["--run-dir", str(tmp_path / "diag"), *words], {}, docker) == 0

    staged = next(c for c in docker.commands if "rehearse.py" in c)
    assert staged[staged.index("--oracle") + 1] == oracle


def test_the_stand_in_answers_are_only_for_a_rehearsal(tmp_path: Path) -> None:
    ledger(tmp_path, 547)
    docker = DiagnosticDocker()
    words = argv(tmp_path, "--validate-format", "--oracle", "expected")

    assert main(words, {"GOOGLE_API_KEY": KEY}, docker) == 2 and not docker.ran


def stage_one(tmp_path: Path, **changes: str) -> Path:
    """The files of a first stage that ran on what this run would use."""
    runs = {
        f"run-{n}": hashlib.sha256(command._pilot_input(n).read_bytes()).hexdigest() for n in (1, 2)
    }
    record = {
        "revision": "abc",
        "code": code_digest(),
        "image_ragas": "sha256:" + str(len(IMAGES["ragas"])) * 8,  # as `FakeDocker` answers
    }
    record |= {k: v for k, v in changes.items() if k in record}
    inputs = runs | {k: v for k, v in changes.items() if k in runs}
    directory = tmp_path / "one" / "diagnostic"
    directory.mkdir(parents=True)
    report = {"revision": record["revision"], "inputs": inputs}
    (directory / "models.json").write_text(json.dumps(report), encoding="utf-8")
    path = directory.parent / "diagnostic-run.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return directory


def stage_argv(tmp_path: Path, stage: str, *extra: str) -> list[str]:
    quota = ["--candidate-daily-limit", "500", "--candidate-used-today", "0"]
    return argv(tmp_path, "--compare-models", "--stage", stage, *quota, *extra)


@pytest.fixture()
def met(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """The first stage reads `meets`; the directories asked are kept."""
    asked: list[Path] = []
    monkeypatch.setattr(command, "first_stage", lambda path: asked.append(path))
    return asked


def test_the_first_stage_of_the_models_reserves_its_cap_and_names_itself(tmp_path: Path) -> None:
    path, docker = ledger(tmp_path, 50), DiagnosticDocker()

    assert main(stage_argv(tmp_path, "1"), {"GOOGLE_API_KEY": KEY}, docker) == 0

    body = json.loads(path.read_text("utf-8"))
    assert body["spent"] == 12
    assert body["entries"][0]["note"].startswith("model comparison stage 1 ")
    staged = next(c for c in docker.commands if "diagnose.py" in c)
    assert staged[staged.index("--compare-models") + 1] == "1"
    assert staged[staged.index("--model") + 1] == "gemini-3.1-flash-lite"
    record = json.loads((tmp_path / "diag" / "diagnostic-run.json").read_text("utf-8"))
    assert record["judge_model"] == "gemini-3.1-flash-lite and gemini-3.5-flash-lite"


@pytest.mark.parametrize(
    "words",
    [
        ["--compare-models"],
        ["--stage", "1"],
        ["--compare-models", "--stage", "1", "--judge-model", "gemini-3.5-flash-lite"],
        ["--compare-models", "--stage", "1", "--first-stage", "x"],
        ["--compare-models", "--stage", "1", "--compare-formats"],
        ["--compare-formats", "--cut-current"],
    ],
)
def test_the_options_of_the_models_are_checked(tmp_path: Path, words: list[str]) -> None:
    ledger(tmp_path, 160)
    docker = DiagnosticDocker()

    assert main(argv(tmp_path, *words), {"GOOGLE_API_KEY": KEY}, docker) == 2

    assert not docker.ran


@pytest.mark.parametrize(
    "extra", [[], ["--candidate-daily-limit", "500", "--candidate-used-today", "451"]]
)
def test_a_stage_needs_the_quota_of_the_candidate(tmp_path: Path, extra: list[str]) -> None:
    ledger(tmp_path, 50)
    docker = DiagnosticDocker()
    words = argv(tmp_path, "--compare-models", "--stage", "1", *extra)

    assert main(words, {"GOOGLE_API_KEY": KEY}, docker) == 2

    assert not docker.ran


def test_the_second_stage_needs_the_first_one(tmp_path: Path) -> None:
    ledger(tmp_path, 160)
    docker = DiagnosticDocker()

    assert main(stage_argv(tmp_path, "2"), {"GOOGLE_API_KEY": KEY}, docker) == 2
    other = stage_argv(tmp_path, "2", "--first-stage", str(tmp_path / "absent"))
    assert main(other, {"GOOGLE_API_KEY": KEY}, docker) == 2

    assert not docker.ran


def test_the_second_stage_reserves_its_own_cap(tmp_path: Path, met: list[Path]) -> None:
    path, docker = ledger(tmp_path, 160), DiagnosticDocker()
    one = stage_one(tmp_path)
    words = stage_argv(tmp_path, "2", "--first-stage", str(one))

    assert main(words, {"GOOGLE_API_KEY": KEY}, docker) == 0

    assert met == [one]
    body = json.loads(path.read_text("utf-8"))
    assert body["entries"][0]["note"].startswith("model comparison stage 2 ")
    assert [p.name for p in (tmp_path / "diag" / "inputs").iterdir()] == ["run-2.json"]


@pytest.mark.parametrize(
    "change",
    [{"revision": "abd"}, {"code": "c2"}, {"image_ragas": "sha256:i2"}, {"run-2": "other"}],
)
def test_the_second_stage_is_refused_on_another_ground(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    met: list[Path],
    change: dict[str, str],
) -> None:
    path, docker = ledger(tmp_path, 160), DiagnosticDocker()
    before = path.read_text("utf-8")
    words = stage_argv(tmp_path, "2", "--first-stage", str(stage_one(tmp_path, **change)))

    assert main(words, {"GOOGLE_API_KEY": KEY}, docker) == 2

    assert "did not run on the same" in capsys.readouterr().err
    assert path.read_text("utf-8") == before and not docker.ran
    assert not (tmp_path / "diag").exists()
    assert not any(c[1:3] == ["network", "create"] for c in docker.commands)


def test_the_plan_of_stage_two_names_another_ground(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], met: list[Path]
) -> None:
    ledger(tmp_path, 160)
    one = stage_one(tmp_path, image_ragas="sha256:i2")
    words = stage_argv(tmp_path, "2", "--plan", "--first-stage", str(one))

    assert main(words, {"GOOGLE_API_KEY": KEY}, DiagnosticDocker()) == 0

    assert "did not run on the same image" in capsys.readouterr().out


@pytest.mark.parametrize(("calls", "code"), [(5, 2), (0, 0)])
def test_a_stage_that_sent_requests_is_not_run_again(tmp_path: Path, calls: int, code: int) -> None:
    path = ledger(tmp_path, 100, 0)
    body = json.loads(path.read_text("utf-8"))
    note = "model comparison stage 1 other; gemini-3.1-flash-lite"
    body["entries"] = [{"calls": calls, "note": note}]
    path.write_text(json.dumps(body), encoding="utf-8")
    docker = DiagnosticDocker()

    assert main(stage_argv(tmp_path, "1"), {"GOOGLE_API_KEY": KEY}, docker) == code

    assert bool(docker.ran) is (code == 0)


@pytest.mark.parametrize(
    ("stage", "cost", "cap"), [("1", "40 requests", "cap 50"), ("2", "136 requests", "cap 160")]
)
def test_the_plan_of_a_stage_shows_its_models_and_cost(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], stage: str, cost: str, cap: str
) -> None:
    ledger(tmp_path, 687, 680)

    assert main(stage_argv(tmp_path, stage, "--plan"), {}, DiagnosticDocker()) == 0

    shown = capsys.readouterr().out
    assert cost in shown and cap in shown and "7 left of 687" in shown
    assert "gemini-3.1-flash-lite" in shown and "gemini-3.5-flash-lite" in shown
    assert "would be refused" in shown


def test_a_stage_can_be_rehearsed_with_a_current_model_that_fails(tmp_path: Path) -> None:
    docker = DiagnosticDocker()
    words = ["--compare-models", "--stage", "1", "--rehearse", "--cut-current"]

    assert main(["--run-dir", str(tmp_path / "diag"), *words], {}, docker) == 0

    staged = next(c for c in docker.commands if "rehearse.py" in c)
    assert staged[staged.index("--cut-model") + 1] == "gemini-3.1-flash-lite"


SECOND = "model comparison stage 1 second session"


def session_one(tmp_path: Path, **changes: str) -> Path:
    """A first session that lost attempts, on the image and inputs this run would use."""
    runs = {
        f"run-{n}": hashlib.sha256(command._pilot_input(n).read_bytes()).hexdigest() for n in (1, 2)
    }
    runs |= {k: v for k, v in changes.items() if k in runs}
    directory = written(tmp_path / "one" / "diagnostic", lost(), requests=19, inputs=runs)
    image = "sha256:" + str(len(IMAGES["ragas"])) * 8
    record = {"revision": "abc", "code": "old", "image_ragas": image} | {
        k: v for k, v in changes.items() if k == "image_ragas"
    }
    path = directory.parent / "diagnostic-run.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    pin(tmp_path / "evidence", directory)
    return directory


def pin(evidence: Path, directory: Path) -> None:
    """The committed manifest of the first session, here that of the fabricated one."""
    listed = [directory.parent / "diagnostic-run.json", *sorted(directory.iterdir())]
    names = [f.relative_to(directory.parent).as_posix() for f in listed]
    lines = [
        f"{hashlib.sha256(f.read_bytes()).hexdigest()} *{name}"
        for f, name in zip(listed, names, strict=True)
    ]
    evidence.mkdir(exist_ok=True)
    (evidence / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.fixture(autouse=True)
def here(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The committed ledger, evidence and claim of a second session, all of the test."""
    monkeypatch.setattr(command, "LEDGER", tmp_path / "ledger.json")
    monkeypatch.setattr(command, "_first_evidence", lambda: tmp_path / "evidence")
    monkeypatch.setattr(command, "_claim", lambda: tmp_path / "claim")


def entry(name: str, calls: int = 19, revision: str = "abc") -> dict[str, object]:
    return {"calls": calls, "revision": revision, "note": f"{name} dir; models"}


def holding(tmp_path: Path, *entries: dict[str, object]) -> Path:
    path = ledger(tmp_path, 100)
    body = json.loads(path.read_text("utf-8"))
    body["entries"] = list(entries)
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


FIRST = entry("model comparison stage 1")


def again(tmp_path: Path, one: Path, *extra: str) -> list[str]:
    return stage_argv(tmp_path, "1", "--first-session", str(one), *extra)


def test_the_second_session_reserves_its_cap_under_its_own_name(tmp_path: Path) -> None:
    path, docker = holding(tmp_path, FIRST), DiagnosticDocker()
    one = session_one(tmp_path)

    assert main(again(tmp_path, one), {"GOOGLE_API_KEY": KEY}, docker) == 0

    body = json.loads(path.read_text("utf-8"))
    assert body["spent"] == 12 and body["entries"][0] == FIRST
    assert body["entries"][1]["note"].startswith(f"{SECOND} ")
    staged = next(c for c in docker.commands if "diagnose.py" in c)
    assert staged[staged.index("--compare-models") + 1] == "1"
    assert "--second-session" in staged


def refused(tmp_path: Path, words: list[str], path: Path) -> None:
    docker = DiagnosticDocker()
    before = path.read_text("utf-8")
    assert main(words, {"GOOGLE_API_KEY": KEY}, docker) == 2
    assert path.read_text("utf-8") == before and not docker.ran
    assert not (tmp_path / "diag").exists()
    assert not any(c[1:3] == ["network", "create"] for c in docker.commands)


@pytest.mark.parametrize(
    "entries",
    [
        [],  # another ledger, or an emptied one
        [entry("model comparison stage 1", calls=18)],
        [entry("model comparison stage 1", revision="other")],
        [FIRST, entry(SECOND, calls=1)],  # a third
        [FIRST, entry("model comparison stage 1")],
    ],
)
def test_the_ledger_has_to_hold_the_first_session_alone(
    tmp_path: Path, entries: list[dict[str, object]]
) -> None:
    path = holding(tmp_path, *entries)

    refused(tmp_path, again(tmp_path, session_one(tmp_path)), path)


def test_a_second_session_that_sent_nothing_can_be_asked_again(tmp_path: Path) -> None:
    holding(tmp_path, FIRST, entry(SECOND, calls=0))
    words = again(tmp_path, session_one(tmp_path))

    assert main(words, {"GOOGLE_API_KEY": KEY}, DiagnosticDocker()) == 0


@pytest.mark.parametrize("change", [{"image_ragas": "sha256:other"}, {"run-1": "other"}])
def test_the_second_session_needs_the_image_and_inputs_of_the_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], change: dict[str, str]
) -> None:
    path = holding(tmp_path, FIRST)

    refused(tmp_path, again(tmp_path, session_one(tmp_path, **change)), path)

    assert "did not run on the same" in capsys.readouterr().err


def test_a_third_session_is_refused_inside_the_ledger_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two commands can pass the checks at once: the reservation looks again."""
    path, docker = holding(tmp_path, FIRST, entry(SECOND)), DiagnosticDocker()
    monkeypatch.setattr(command, "_refusal", lambda *_: None)
    before = path.read_text("utf-8")

    assert main(again(tmp_path, session_one(tmp_path)), {"GOOGLE_API_KEY": KEY}, docker) == 2

    assert path.read_text("utf-8") == before and not docker.ran


def test_the_plan_of_a_second_session_says_whether_it_would_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    holding(tmp_path, FIRST)
    words = again(tmp_path, session_one(tmp_path), "--plan")

    assert main(words, {"GOOGLE_API_KEY": KEY}, DiagnosticDocker()) == 0

    shown = capsys.readouterr().out
    assert "second session of stage 1" in shown and "the run would be accepted" in shown


@pytest.mark.parametrize(
    "words",
    [
        ["--first-session", "x"],
        ["--compare-models", "--stage", "2", "--first-session", "x"],
    ],
)
def test_the_first_session_option_is_only_for_stage_one(tmp_path: Path, words: list[str]) -> None:
    docker = DiagnosticDocker()

    assert main(["--run-dir", str(tmp_path / "diag"), "--rehearse", *words], {}, docker) == 2

    assert not docker.ran


def test_a_second_session_can_be_rehearsed(tmp_path: Path) -> None:
    docker = DiagnosticDocker()
    words = ["--compare-models", "--stage", "1", "--rehearse", "--first-session", "x"]

    assert main(["--run-dir", str(tmp_path / "diag"), *words], {}, docker) == 0

    staged = next(c for c in docker.commands if "rehearse.py" in c)
    assert "--second-session" in staged


def test_a_second_session_takes_only_the_committed_ledger(tmp_path: Path) -> None:
    holding(tmp_path, FIRST)
    other = tmp_path / "copy.json"
    other.write_text((tmp_path / "ledger.json").read_text("utf-8"), encoding="utf-8")
    words = again(tmp_path, session_one(tmp_path), "--ledger", str(other))

    refused(tmp_path, words, other)


def test_an_edited_copy_of_the_first_session_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = holding(tmp_path, FIRST)
    one = session_one(tmp_path)
    marks = one / "marks.json"
    marks.write_text(marks.read_text("utf-8") + "\n", encoding="utf-8")

    refused(tmp_path, again(tmp_path, one), path)

    assert "committed evidence" in capsys.readouterr().err


def test_a_started_session_is_not_started_from_another_worktree(tmp_path: Path) -> None:
    """Another worktree has its own ledger, without the second entry: the claim is shared."""
    path = holding(tmp_path, FIRST)
    one = session_one(tmp_path)
    before = path.read_text("utf-8")
    assert main(again(tmp_path, one), {"GOOGLE_API_KEY": KEY}, DiagnosticDocker()) == 0
    assert (tmp_path / "claim").exists()

    path.write_text(before, encoding="utf-8")  # the ledger of that other worktree
    words = again(tmp_path, one)
    words[words.index("--run-dir") + 1] = str(tmp_path / "other")
    docker = DiagnosticDocker()

    assert main(words, {"GOOGLE_API_KEY": KEY}, docker) == 2
    assert path.read_text("utf-8") == before and not docker.ran


def test_a_session_that_sent_nothing_releases_its_claim(tmp_path: Path) -> None:
    class Silent(DiagnosticDocker):
        requests = 0

    holding(tmp_path, FIRST)
    words = again(tmp_path, session_one(tmp_path))

    assert main(words, {"GOOGLE_API_KEY": KEY}, Silent()) == 0

    assert not (tmp_path / "claim").exists()


def test_the_claim_is_in_the_git_directory_all_worktrees_share(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.undo()
    main_git = tmp_path / "main" / ".git"
    (main_git / "worktrees" / "f2").mkdir(parents=True)
    (main_git / "worktrees" / "f2" / "commondir").write_text("../..\n", encoding="utf-8")
    (tmp_path / "wt").mkdir()
    pointer = f"gitdir: {main_git / 'worktrees' / 'f2'}\n"
    (tmp_path / "wt" / ".git").write_text(pointer, encoding="utf-8")

    for root in ("main", "wt"):
        monkeypatch.setattr(command, "BACKEND", tmp_path / root / "backend")
        assert command._claim().parent.resolve() == main_git.resolve()


def test_stage_one_cannot_be_asked_as_if_it_had_never_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A ledger from before the first session, with room, would not know of it."""
    path = holding(tmp_path)
    session_one(tmp_path)  # leaves the committed evidence

    refused(tmp_path, stage_argv(tmp_path, "1"), path)

    assert "--first-session" in capsys.readouterr().err


def test_a_failed_reservation_releases_the_claim(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fails(*_: object, **__: object) -> None:
        raise HarnessRefusedError("the ledger cannot be written")

    holding(tmp_path, FIRST)
    monkeypatch.setattr(command, "reserve_run", fails)
    words = again(tmp_path, session_one(tmp_path))

    assert main(words, {"GOOGLE_API_KEY": KEY}, DiagnosticDocker()) == 2

    assert not (tmp_path / "claim").exists()
