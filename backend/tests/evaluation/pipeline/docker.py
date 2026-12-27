"""The disposable environment of one run: a network, a database and one container per stage.

Only what the run itself created is ever removed, and no port is published.
"""

import secrets
import subprocess
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from tests.evaluation.safety import HarnessRefusedError

PREFIX = "aeval"
DB_USER, DB_NAME = "eval", "eval_test"


@dataclass(frozen=True)
class Result:
    code: int
    output: str = ""


Runner = Callable[[list[str], Mapping[str, str]], Result]


def run_command(command: list[str], env: Mapping[str, str]) -> Result:
    done = subprocess.run(  # noqa: S603 - the command is built here, never from a text
        command,
        env=dict(env),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return Result(done.returncode, done.stdout + done.stderr)


class Environment:
    def __init__(self, runner: Runner, host_env: Mapping[str, str], *, internal: bool) -> None:
        self._runner = runner
        self._env = dict(host_env)
        self._internal = internal
        self.name = f"{PREFIX}-{secrets.token_hex(4)}"
        self.password = secrets.token_hex(16)
        self._containers: list[str] = []
        self._network = False

    def docker(self, arguments: Sequence[str], env: Mapping[str, str] | None = None) -> Result:
        return self._runner(["docker", *arguments], {**self._env, **(env or {})})

    def image_id(self, image: str) -> str:
        found = self.docker(["image", "inspect", "--format", "{{.Id}}", image])
        # The output also carries stderr: only the line that is an id counts.
        ids = [line.strip() for line in found.output.splitlines() if line.startswith("sha256:")]
        if found.code != 0 or not ids:
            raise HarnessRefusedError(f"the image {image!r} is not available: build it first")
        return ids[0]

    def urls(self) -> dict[str, str]:
        base = f"postgresql+psycopg://{DB_USER}:{self.password}@{self.name}-db:5432"
        # The second database is never created: the guard only needs it to differ.
        return {
            "TEST_DATABASE_URL": f"{base}/{DB_NAME}",
            "DATABASE_URL": f"{base}/eval_application",
            "APP_ENV": "test",
        }

    def start(self, database_image: str | None) -> None:
        """The network of the run and, for a stage that needs one, its database."""
        database = f"{self.name}-db"
        for listing, taken in (
            (["ps", "-aq", "--filter", f"name=^/{database}$"], database),
            (["network", "ls", "-q", "--filter", f"name=^{self.name}$"], self.name),
        ):
            if self.docker(listing).output.strip():
                raise HarnessRefusedError(f"{taken} already exists: it is left alone")
        internal = ["--internal"] if self._internal else []
        if self.docker(["network", "create", *internal, self.name]).code != 0:
            raise HarnessRefusedError("the network of the run could not be created")
        self._network = True
        if database_image is None:
            return
        self._containers.append(database)  # recorded first: a partial start is removed too
        started = self.docker(
            [
                "run",
                "-d",
                "--name",
                database,
                "--network",
                self.name,
                "-e",
                f"POSTGRES_USER={DB_USER}",
                "-e",
                f"POSTGRES_DB={DB_NAME}",
                "-e",
                "POSTGRES_PASSWORD",
                database_image,
            ],  # fmt: skip
            {"POSTGRES_PASSWORD": self.password},
        )
        if started.code != 0:
            raise HarnessRefusedError("the database of the run could not be started")
        for _ in range(90):
            ready = ["exec", database, "pg_isready", "-h", "127.0.0.1", "-U", DB_USER]
            if self.docker([*ready, "-d", DB_NAME]).code == 0:
                return
            time.sleep(1)
        raise HarnessRefusedError("the database of the run did not become ready")

    def stage(
        self,
        stage: str,
        image: str,
        arguments: Sequence[str],
        *,
        mounts: Sequence[str],
        workdir: str,
        env: Mapping[str, str],
    ) -> Result:
        """One container; environment values are passed by name, never on the command line."""
        name = f"{self.name}-{stage}"
        command = ["run", "--rm", "--name", name, "--network", self.name, "-w", workdir]
        for mount in mounts:
            command += ["-v", mount]
        for variable in env:
            command += ["-e", variable]
        self._containers.append(name)
        return self.docker([*command, image, *arguments], env)

    def remove(self) -> None:
        for name in reversed(self._containers):
            self.docker(["rm", "-f", "-v", name])
        self._containers.clear()
        if self._network:
            self.docker(["network", "rm", self.name])
            self._network = False
