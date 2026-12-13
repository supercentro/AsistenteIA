"""The unattended weekly audit purge (change `scheduled-audit-purge`). No Docker, no database."""

import json
import subprocess
import sys
import time
from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

import pytest

from ops import audit_purge_runner as runner

TODAY = date(2026, 12, 20)
SECRET = "postgresql://asistente_migrator:s3cr3t-value@db:5432/asistenteia"
OK_OUT = "deleted 4 audit record(s) older than 365 days\n"
OK_ERR = "2026-12-20 10:00:00,000 INFO app.cli operator command=db-audit-purge result=ok\n"


class FakeDocker:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.running = "abc123\n"
        self.health = "healthy\n"
        self.image_exists = True
        self.migrate: dict[str, object] = {"image": "img:1", "environment": {"URL": SECRET}}
        self.purge = (0, OK_OUT, OK_ERR)
        self.timeout = False
        self.missing = False
        self.engine = 0
        self.compose = 0
        self.removal = 0

    def __call__(self, args: Sequence[str], timeout: float) -> subprocess.CompletedProcess[str]:
        call = list(args)
        self.calls.append(call)
        if self.missing:
            raise FileNotFoundError("docker")
        code, out, err = 0, "", ""
        if call[1] == "version":
            code = self.engine
        elif call[1] == "rm":
            code = self.removal
        elif "ps" in call:
            out = self.running
        elif call[1] == "inspect":
            out = self.health
        elif "config" in call:
            code = self.compose
            out = json.dumps({"services": {"migrate": self.migrate}})
        elif call[1:3] == ["image", "inspect"]:
            code = 0 if self.image_exists else 1
        elif "run" in call:
            if self.timeout:
                raise subprocess.TimeoutExpired(call, timeout, output=SECRET)
            code, out, err = self.purge
        return subprocess.CompletedProcess(call, code, out, err)

    def runs(self) -> list[list[str]]:
        return [call for call in self.calls if "run" in call]


class Harness:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.docker = FakeDocker()
        self.notices: list[str] = []
        self.config = runner.Config("proj", "C:/project", ("a.yml", "b.yml"), directory)

    def check(self, today: date = TODAY) -> int:
        return runner.run_scheduled(
            self.config, today=today, execute=self.docker, notify=self.notices.append
        )

    def succeeded_on(self, day: date) -> None:
        state = {"last_success": day.isoformat(), "deleted": 0}
        (self.directory / "state.json").write_text(json.dumps(state), encoding="utf-8")

    def last_success(self) -> str | None:
        path = self.directory / "state.json"
        if not path.exists():
            return None
        return str(json.loads(path.read_text(encoding="utf-8"))["last_success"])

    def written(self) -> str:
        files = "".join(p.read_text(encoding="utf-8") for p in self.directory.iterdir())
        return files + "".join(self.notices)


@pytest.fixture
def harness(tmp_path: Path) -> Harness:
    return Harness(tmp_path)


@pytest.mark.parametrize("age", [None, 7, 30, -1])
def test_a_due_purge_runs_once_and_records_the_success(harness: Harness, age: int | None) -> None:
    if age is not None:
        harness.succeeded_on(TODAY - timedelta(days=age))

    assert harness.check() == 0

    assert len(harness.docker.runs()) == 1
    assert harness.last_success() == TODAY.isoformat()
    assert "result=ok deleted=4" in (harness.directory / "purge.log").read_text(encoding="utf-8")
    assert harness.notices == []


@pytest.mark.parametrize("age", [0, 1, 6])
def test_a_purge_that_is_not_due_starts_nothing(harness: Harness, age: int) -> None:
    harness.succeeded_on(TODAY - timedelta(days=age))

    assert harness.check() == 0

    assert harness.docker.calls == []


def test_an_unreadable_state_counts_as_never_purged(harness: Harness) -> None:
    (harness.directory / "state.json").write_text("{not json", encoding="utf-8")

    assert harness.check() == 0

    assert len(harness.docker.runs()) == 1


def test_only_the_purge_command_runs_without_dependencies(harness: Harness) -> None:
    harness.check()

    compose = ["docker", "compose", "-p", "proj", "--project-directory", "C:/project"]
    compose += ["-f", "a.yml", "-f", "b.yml"]
    run = harness.docker.runs()[0]
    name = run[run.index("--name") + 1]
    assert run == compose + [
        "run", "--rm", "--no-deps", "--pull", "never", "-T", "--name", name,
        "migrate", "python", "-m", "app.cli", "db-audit-purge",
    ]  # fmt: skip
    verbs = {call[len(compose)] for call in harness.docker.calls if call[:2] == compose[:2]}
    assert verbs == {"ps", "config", "run"}
    assert harness.docker.calls[0][1] == "version"


@pytest.mark.parametrize(
    ("attribute", "value", "reason"),
    [
        ("engine", 1, "docker-unavailable"),
        ("compose", 1, "compose-invalid"),
        ("running", "", "database-not-running"),
        ("health", "starting\n", "database-not-running"),
        ("image_exists", False, "image-missing"),
        ("missing", True, "docker-unavailable"),
    ],
)
def test_a_failed_preflight_starts_nothing(
    harness: Harness, attribute: str, value: object, reason: str
) -> None:
    setattr(harness.docker, attribute, value)

    assert harness.check() == 1

    assert harness.docker.runs() == []
    assert harness.last_success() is None
    assert f"result=failed reason={reason}" in harness.written()
    assert len(harness.notices) == 1


@pytest.mark.parametrize(
    "purge",
    [
        (1, "", f"error: cannot connect to {SECRET}\n"),
        (0, "", OK_ERR),
        (0, OK_OUT, ""),
        (0, OK_OUT, "operator command=db-audit-purge result=failed\n"),
        (1, OK_OUT, OK_ERR),
    ],
)
def test_success_needs_the_exit_code_the_count_and_the_result(
    harness: Harness, purge: tuple[int, str, str]
) -> None:
    harness.succeeded_on(TODAY - timedelta(days=8))
    harness.docker.purge = purge

    assert harness.check() == 1

    assert harness.last_success() == (TODAY - timedelta(days=8)).isoformat()
    assert "reason=command-failed" in harness.written()
    assert "s3cr3t" not in harness.written()


def test_a_timeout_removes_its_own_container_and_leaks_nothing(harness: Harness) -> None:
    harness.docker.timeout = True

    assert harness.check() == 1

    run = harness.docker.runs()[0]
    assert harness.docker.calls[-1] == ["docker", "rm", "-f", run[run.index("--name") + 1]]
    assert "reason=timeout" in harness.written()
    assert "s3cr3t" not in harness.written()


def test_a_failure_is_retried_at_the_next_check(harness: Harness) -> None:
    harness.docker.running = ""
    harness.check()
    harness.docker.running = "abc123\n"

    assert harness.check(TODAY + timedelta(days=1)) == 0

    assert harness.last_success() == (TODAY + timedelta(days=1)).isoformat()


def test_a_failing_notification_does_not_hide_the_failure(harness: Harness) -> None:
    def broken(message: str) -> None:
        raise OSError("no desktop")

    harness.docker.running = ""

    code = runner.run_scheduled(harness.config, today=TODAY, execute=harness.docker, notify=broken)

    assert code == 1
    assert "reason=database-not-running" in harness.written()


def test_the_log_is_bounded(harness: Harness) -> None:
    (harness.directory / "purge.log").write_text("old\n" * 600, encoding="utf-8")

    harness.check()

    lines = (harness.directory / "purge.log").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 500
    assert "result=ok" in lines[-1]


@pytest.mark.parametrize(
    ("age", "code", "word"), [(None, 2, "never"), (7, 0, "due"), (8, 2, "overdue")]
)
def test_status_reports_the_state_and_starts_nothing(
    harness: Harness, capsys: pytest.CaptureFixture[str], age: int | None, code: int, word: str
) -> None:
    if age is not None:
        harness.succeeded_on(TODAY - timedelta(days=age))
    config = {"project_name": "proj", "project_directory": "C:/p", "compose_files": ["a.yml"]}
    path = harness.directory / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")

    assert runner.main(["--config", str(path), "--status"], today=TODAY) == code

    assert word in capsys.readouterr().out


def test_an_invalid_configuration_is_a_visible_failure(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    notices: list[str] = []
    monkeypatch.setattr(runner, "desktop_notice", notices.append)
    path = harness.directory / "config.json"
    path.write_text("{}", encoding="utf-8")

    assert runner.main(["--config", str(path)], today=TODAY) == 1

    assert "reason=config-invalid" in harness.written()
    assert len(notices) == 1


def test_an_unexpected_error_is_reported_by_type_only(harness: Harness) -> None:
    def explode(args: Sequence[str], timeout: float) -> "subprocess.CompletedProcess[str]":
        raise RuntimeError(SECRET)

    code = runner.run_scheduled(
        harness.config, today=TODAY, execute=explode, notify=harness.notices.append
    )

    assert code == 1
    assert "reason=unexpected-RuntimeError" in harness.written()
    assert "s3cr3t" not in harness.written()


def test_a_service_without_an_image_name_uses_the_compose_default(harness: Harness) -> None:
    harness.docker.migrate = {"build": {"context": "backend"}}

    assert harness.check() == 0

    inspected = [c for c in harness.docker.calls if c[1:3] == ["image", "inspect"]]
    assert inspected[0][-1] == "proj-migrate"


@pytest.mark.parametrize("removal", [1, 125])
def test_a_container_that_cannot_be_removed_is_reported(harness: Harness, removal: int) -> None:
    harness.docker.timeout = True
    harness.docker.removal = removal

    assert harness.check() == 1

    assert "reason=timeout-cleanup-failed" in harness.written()


def test_a_log_that_cannot_be_written_does_not_silence_the_notification(harness: Harness) -> None:
    (harness.directory / "purge.log").mkdir()
    harness.docker.running = ""

    assert harness.check() == 1

    assert harness.notices == [runner.NOTICE]


def test_a_success_that_cannot_be_recorded_is_reported(harness: Harness) -> None:
    (harness.directory / "state.json").mkdir()

    assert harness.check() == 1

    assert "reason=state-not-written" in (harness.directory / "purge.log").read_text("utf-8")


def test_a_failed_balloon_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(args: list[str], **options: object) -> "subprocess.CompletedProcess[str]":
        if options.get("check"):
            raise subprocess.CalledProcessError(1, args)
        return subprocess.CompletedProcess(args, 1, "", "")

    monkeypatch.setattr(subprocess, "run", fail)

    with pytest.raises(subprocess.CalledProcessError):
        runner.desktop_notice(runner.NOTICE)


def test_the_real_process_returns_its_code_and_output() -> None:
    done = runner.execute_process([sys.executable, "-c", "print('hi'); raise SystemExit(3)"], 30)

    assert (done.returncode, done.stdout.strip()) == (3, "hi")


def test_a_timeout_also_ends_the_grandchild_that_holds_the_pipes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # `docker.exe` starts the compose plugin, which inherits the pipes. The drain limit is raised
    # so that only ending the grandchild lets the call return in time.
    monkeypatch.setattr(runner, "DRAIN_TIMEOUT", 60.0)
    script = (
        "import subprocess, sys, time;"
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(40)']);"
        "time.sleep(40)"
    )
    started = time.monotonic()

    with pytest.raises(subprocess.TimeoutExpired):
        runner.execute_process([sys.executable, "-c", script], 2)

    assert time.monotonic() - started < 20
