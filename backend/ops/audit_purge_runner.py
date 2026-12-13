"""Run `db-audit-purge` on the operator's machine when it is due (change `scheduled-audit-purge`).

Started daily and at sign-in by Windows Task Scheduler. It purges when 7 days have passed since the
last success, as a one-off `migrate` container that starts no other service. Standard library only.

The output of Docker and of the command is parsed and then discarded: it can carry credentials, so
only fixed reasons and the deleted count reach the log, the state file and the notification.
"""

import argparse
import json
import os
import re
import signal
import subprocess  # noqa: S404
import sys
from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Final

INTERVAL_DAYS: Final = 7
LOG_LINES: Final = 500
QUICK_TIMEOUT: Final = 60.0
PURGE_TIMEOUT: Final = 600.0
DRAIN_TIMEOUT: Final = 10.0
NOTICE: Final = "The weekly audit purge failed. See purge.log in the audit-purge folder."

_DELETED = re.compile(
    r"^deleted (\d+) audit record\(s\) older than 365 days\r?$", flags=re.MULTILINE
)
_SUCCESS = "operator command=db-audit-purge result=ok"

Execute = Callable[[Sequence[str], float], "subprocess.CompletedProcess[str]"]
Notify = Callable[[str], None]


@dataclass(frozen=True)
class Config:
    project_name: str
    project_directory: str
    compose_files: tuple[str, ...]
    state_dir: Path


class PurgeFailed(Exception):
    """A failed attempt; the message is one of the fixed reasons of this module."""


def load_config(path: Path) -> Config:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    files = data["compose_files"]
    if not isinstance(files, list) or not files:
        raise ValueError("compose_files")
    return Config(
        str(data["project_name"]),
        str(data["project_directory"]),
        tuple(str(item) for item in files),
        path.parent,
    )


def _hidden_window() -> int:
    return int(getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _kill_tree(process: "subprocess.Popen[str]") -> None:
    """The compose plugin that `docker.exe` starts keeps the pipes open if only its parent ends."""
    with suppress(OSError, subprocess.TimeoutExpired):
        if sys.platform == "win32":
            subprocess.run(  # noqa: S603
                ["taskkill", "/T", "/F", "/PID", str(process.pid)],  # noqa: S607
                capture_output=True,
                timeout=DRAIN_TIMEOUT,
                check=False,
                creationflags=_hidden_window(),
            )
        else:
            os.killpg(process.pid, signal.SIGKILL)
    process.kill()


def execute_process(args: Sequence[str], timeout: float) -> "subprocess.CompletedProcess[str]":
    """Like `subprocess.run`, but a timeout ends the whole process tree and never blocks."""
    process = subprocess.Popen(  # noqa: S603
        list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=_hidden_window(),
        start_new_session=sys.platform != "win32",
    )
    try:
        out, err = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(process)
        with suppress(subprocess.TimeoutExpired):
            process.communicate(timeout=DRAIN_TIMEOUT)
        raise
    return subprocess.CompletedProcess(list(args), process.returncode, out, err)


def desktop_notice(message: str) -> None:
    """A Windows balloon for the signed-in user; `message` is a constant of this module."""
    script = (
        "$ErrorActionPreference = 'Stop';"
        "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
        "$n = New-Object System.Windows.Forms.NotifyIcon;"
        "$n.Icon = [System.Drawing.SystemIcons]::Warning; $n.Visible = $true;"
        "$n.ShowBalloonTip(20000, 'AsistenteIA', $env:PURGE_NOTICE, 'Warning');"
        "Start-Sleep -Seconds 20; $n.Dispose()"
    )
    subprocess.run(  # noqa: S603
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],  # noqa: S607
        env={**os.environ, "PURGE_NOTICE": message},
        capture_output=True,
        timeout=QUICK_TIMEOUT,
        check=True,
        creationflags=_hidden_window(),
    )


def last_success(state_dir: Path) -> date | None:
    """The day of the last success; an unreadable state counts as none (purging twice is safe)."""
    try:
        data = json.loads((state_dir / "state.json").read_text(encoding="utf-8"))
        return date.fromisoformat(data["last_success"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def is_due(last: date | None, today: date) -> bool:
    # A date in the future means a wrong clock at some point: purge rather than wait for it.
    return last is None or last > today or (today - last).days >= INTERVAL_DAYS


def is_overdue(last: date | None, today: date) -> bool:
    return last is None or last > today or (today - last).days > INTERVAL_DAYS


def write_log(state_dir: Path, result: str) -> None:
    """Best effort: a locked or unreadable log must not hide the outcome of the run."""
    path = state_dir / "purge.log"
    with suppress(OSError):
        old = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        line = f"{datetime.now().astimezone().isoformat(timespec='seconds')} {result}"
        path.write_text("\n".join([*old.splitlines(), line][-LOG_LINES:]) + "\n", encoding="utf-8")


def _compose(config: Config) -> list[str]:
    command = ["docker", "compose", "-p", config.project_name]
    command += ["--project-directory", config.project_directory]
    for item in config.compose_files:
        command += ["-f", item]
    return command


def _output(execute: Execute, args: Sequence[str], reason: str) -> str:
    done = execute(args, QUICK_TIMEOUT)
    if done.returncode != 0:
        raise PurgeFailed(reason)
    return done.stdout.strip()


def _preflight(config: Config, execute: Execute) -> None:
    """`compose run` would build a missing image, and a stopped database must stay stopped."""
    compose = _compose(config)
    engine = ["docker", "version", "--format", "{{.Server.Version}}"]
    _output(execute, engine, "docker-unavailable")
    text = _output(execute, [*compose, "config", "--format", "json"], "compose-invalid")
    down = "database-not-running"
    container = _output(execute, [*compose, "ps", "--quiet", "--status", "running", "db"], down)
    if not container:
        raise PurgeFailed(down)
    inspect = ["docker", "inspect", "--format", "{{.State.Health.Status}}", container]
    if _output(execute, inspect, down) != "healthy":
        raise PurgeFailed(down)
    try:
        service = json.loads(text)["services"]["migrate"]
        # A service that only declares `build` gets Compose's default image name.
        image = str(service.get("image") or f"{config.project_name}-migrate")
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise PurgeFailed("compose-invalid") from error
    _output(execute, ["docker", "image", "inspect", "--format", "{{.Id}}", image], "image-missing")


def _remove(name: str, execute: Execute) -> str:
    """Remove this run's container after a timeout; return the reason to report."""
    with suppress(OSError, subprocess.TimeoutExpired):
        if execute(["docker", "rm", "-f", name], QUICK_TIMEOUT).returncode == 0:
            return "timeout"
    return "timeout-cleanup-failed"


def purge(config: Config, execute: Execute) -> int:
    """Run the purge once; return how many records it deleted."""
    _preflight(config, execute)
    name = f"{config.project_name}-audit-purge-{os.getpid()}"
    command = [*_compose(config), "run", "--rm", "--no-deps", "--pull", "never", "-T"]
    command += ["--name", name, "migrate", "python", "-m", "app.cli", "db-audit-purge"]
    try:
        done = execute(command, PURGE_TIMEOUT)
    except subprocess.TimeoutExpired as error:
        # Killing the client leaves the container running: remove this run's own container.
        raise PurgeFailed(_remove(name, execute)) from error
    count = _DELETED.search(done.stdout)
    if done.returncode != 0 or count is None or _SUCCESS not in done.stdout + done.stderr:
        raise PurgeFailed("command-failed")
    return int(count.group(1))


def _report_failure(state_dir: Path, reason: str, notify: Notify) -> int:
    write_log(state_dir, f"result=failed reason={reason}")
    try:
        notify(NOTICE)
    except Exception:  # the exit code and the log already report the failure
        write_log(state_dir, "result=failed reason=notification-failed")
    return 1


def _record_success(state_dir: Path, today: date, deleted: int) -> None:
    state = {"last_success": today.isoformat(), "deleted": deleted}
    (state_dir / "state.json").write_text(json.dumps(state), encoding="utf-8")


def run_scheduled(
    config: Config, *, today: date, execute: Execute, notify: Notify, force: bool = False
) -> int:
    if not force and not is_due(last_success(config.state_dir), today):
        return 0
    try:
        deleted = purge(config, execute)
    except PurgeFailed as error:
        return _report_failure(config.state_dir, str(error), notify)
    except FileNotFoundError:
        return _report_failure(config.state_dir, "docker-unavailable", notify)
    except subprocess.TimeoutExpired:
        return _report_failure(config.state_dir, "timeout", notify)
    except Exception as error:  # the type only: a message can quote a connection string
        return _report_failure(config.state_dir, f"unexpected-{type(error).__name__}", notify)
    try:
        _record_success(config.state_dir, today, deleted)
    except OSError:
        return _report_failure(config.state_dir, "state-not-written", notify)
    write_log(config.state_dir, f"result=ok deleted={deleted}")
    return 0


def _say(text: str) -> None:
    if sys.stdout is not None:  # `pythonw` has no console
        print(text)


def main(argv: Sequence[str] | None = None, *, today: date | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="report, start nothing")
    group.add_argument("--force", action="store_true", help="purge even if not due")
    args = parser.parse_args(argv)
    day = today or date.today()
    try:
        config = load_config(args.config)
    except (OSError, ValueError, KeyError, TypeError):
        return _report_failure(args.config.parent, "config-invalid", desktop_notice)
    if args.status:
        last = last_success(config.state_dir)
        overdue = is_overdue(last, day)
        word = "overdue" if overdue else "due" if is_due(last, day) else "up to date"
        _say(f"last success: {last.isoformat() if last else 'never'}; {word}")
        return 2 if overdue else 0
    return run_scheduled(
        config, today=day, execute=execute_process, notify=desktop_notice, force=args.force
    )


if __name__ == "__main__":
    sys.exit(main())
