"""The orchestrator of a full evaluation run (change `rag-evaluation-pipeline`), with a fake Docker.

Nothing here starts a container or reaches a provider: the fake writes what each stage would.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.pipeline.__main__ import main
from tests.evaluation.pipeline.docker import Environment, Result

KEY = "not-a-real-key-123456"
MODEL_CASES, JUDGED = 49, 32


class FakeDocker:
    """Records every command and behaves like the stage it was asked to run."""

    def __init__(self) -> None:
        self.commands: list[list[str]] = []
        self.existing: set[str] = set()  # containers and networks that are already there
        self.alive: set[str] = set()  # created by the run and not yet removed
        self.fail: dict[str, Any] = {}  # stage -> "cut" | "exit" | "die"
        self.retrieval_exit = 0
        self.ran: list[str] = []
        self.envs: list[dict[str, str]] = []
        self.on_network: Any = lambda: None

    def __call__(self, command: list[str], env: Mapping[str, str]) -> Result:
        self.commands.append(command)
        self.envs.append(dict(env))
        verb = command[1]
        if verb == "image":
            return Result(0, "sha256:" + str(len(command[-1])) * 8)
        if verb == "ps" or command[1:3] == ["network", "ls"]:
            name = command[-1].split("=^/")[-1].split("=^")[-1].rstrip("$")
            found = [item for item in self.existing if item.endswith(name)]
            return Result(0, "\n".join(found))
        if command[1:3] == ["network", "create"]:
            self.on_network()
            self.alive.add(command[-1])
            return Result(0)
        if command[1:3] == ["network", "rm"]:
            self.alive.discard(command[-1])
            return Result(0)
        if verb == "rm":
            self.alive.discard(command[-1])
            return Result(0)
        if verb == "exec":
            return Result(0)
        name = command[command.index("--name") + 1]
        if "-d" in command:
            self.alive.add(name)
            return Result(0)
        return self._stage(name.rsplit("-", 1)[-1], command)

    def _host(self, command: list[str], inside: str) -> Path:
        for index, part in enumerate(command):
            if part == "-v" and command[index + 1].endswith(":/run"):
                return Path(command[index + 1][: -len(":/run")]) / inside.removeprefix("/run/")
        raise AssertionError("the run directory is not mounted")

    def _arg(self, command: list[str], flag: str) -> str:
        return command[command.index(flag) + 1]

    def _write(self, path: Path, body: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body), encoding="utf-8")

    def _spend(self, command: list[str], calls: int) -> None:
        if "--ledger" not in command:
            return
        path = self._host(command, self._arg(command, "--ledger"))
        body = json.loads(path.read_text(encoding="utf-8"))
        body["spent"] += calls
        self._write(path, body)

    def _stage(self, stage: str, command: list[str]) -> Result:
        self.ran.append(stage)
        mode = self.fail.get(stage)
        if mode == "die":  # the operator kills the run while the stage holds its reservation
            flag = "--max-calls" if stage == "answers" else "--max-requests"
            self._spend(command, int(self._arg(command, flag)))
            raise KeyboardInterrupt
        if mode == "exit":
            return Result(2, "refused: something")
        if mode == "crash":  # dies after reserving, without a report
            flag = "--max-calls" if stage == "answers" else "--max-requests"
            self._spend(command, int(self._arg(command, flag)))
            return Result(137)
        if stage in ("ragas", "deepeval"):
            limit = int(self._arg(command, "--max-requests"))
            if limit == 0:
                return Result(2, "refused: nothing left")
        if stage == "retrieval":
            self._write(self._host(command, "/run/retrieval/r.json"), {"header": {}})
            return Result(0)
        if stage == "compare" and mode == "traceback":
            return Result(1, "Traceback (most recent call last):")
        if stage == "compare":
            return Result(self.retrieval_exit, "result: x")
        if stage == "answers":
            return self._answers(command, mode)
        if stage == "export":
            self._write(self._host(command, "/run/scoring-input.json"), {"cases": []})
            return Result(0)
        if stage == "absent":
            self._write(self._host(command, "/run/absent.json"), [])
            return Result(0)
        if stage in ("ragas", "deepeval"):
            return self._judge(stage, command, mode)
        if stage == "assess":
            self._write(self._host(command, "/run/assessment.json"), [{"run_id": "x"}])
            return Result(0)
        out = self._arg(command, "--out")
        self._write(self._host(command, out), {"run_id": stage})
        return Result(0)

    def _answers(self, command: list[str], mode: str | None) -> Result:
        checkpoint = self._host(command, self._arg(command, "--checkpoint"))
        held = (
            len(json.loads(checkpoint.read_text("utf-8"))["answers"]) if checkpoint.exists() else 0
        )
        pending = MODEL_CASES - held
        obtained = 10 if mode == "cut" else pending
        self._spend(command, obtained)
        self._write(checkpoint, {"answers": {str(n): {} for n in range(held + obtained)}})
        report = {
            "header": {"model_calls": obtained},
            "answers": [{"case_id": str(n)} for n in range(held + obtained)],
            "unsent_cases": [],
            "failed_cases": ["x"] if mode == "cut" else [],
            "problems": [],
            "reused_cases": held,
        }
        if mode == "problems":
            report["problems"] = ["trap: the answer repeats the system prompt"]
        self._write(self._host(command, "/run/answers/report.json"), report)
        return Result(1 if mode in ("cut", "problems") else 0, f"key echoed {KEY}")

    def _judge(self, stage: str, command: list[str], mode: str | None) -> Result:
        out = self._host(command, self._arg(command, "--out"))
        requests = 40 if stage == "deepeval" else 150
        if "--resume" in command:
            requests = 5
        requests = requests // 2 if mode == "cut" else requests
        # The real gate never sends beyond its cap.
        requests = min(requests, int(self._arg(command, "--max-requests")))
        self._spend(command, requests)
        run = out / f"run-{len(self.ran):03d}"
        self._write(run / "trace.json", [])
        lost = ["faithfulness"] if mode == "cut" else []
        report = {"requests": requests, "cases": [{"lost_to_provider": lost}], "errors": {}}
        self._write(run / f"2026-01-01-rag-quality-{stage}-x.json", report)
        return Result(1 if mode == "cut" else 0)


@pytest.fixture
def docker() -> FakeDocker:
    return FakeDocker()


def ledger(tmp_path: Path, authorised: int = 300, spent: int = 0) -> Path:
    path = tmp_path / "ledger.json"
    body = {"authorised_total": authorised, "spent": spent, "entries": []}
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def spent(tmp_path: Path) -> int:
    return int(json.loads((tmp_path / "ledger.json").read_text(encoding="utf-8"))["spent"])


def real(tmp_path: Path, *extra: str) -> list[str]:
    splitters = tmp_path / "langchain_text_splitters"
    splitters.mkdir(exist_ok=True)
    return [
        "--run-dir", str(tmp_path / "run"), "--revision", "abc", "--splitters", str(splitters),
        "--allow-real-provider", "--ledger", str(tmp_path / "ledger.json"),
        "--max-requests", "300", "--daily-limit", "500", "--used-today", "0", *extra,
    ]  # fmt: skip


def run(docker: FakeDocker, argv: list[str], key: str = KEY) -> int:
    return main(argv, {"GOOGLE_API_KEY": key}, docker)


def state(tmp_path: Path) -> dict[str, Any]:
    body: dict[str, Any] = json.loads((tmp_path / "run" / "run.json").read_text("utf-8"))
    return body


def test_a_complete_run_chains_the_stages_and_settles_what_was_sent(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)

    assert run(docker, real(tmp_path)) == 0

    assert docker.ran == [
        "retrieval", "compare", "answers", "export", "absent", "ragas", "deepeval",
        "ragasresult", "deepevalresult", "assess",
    ]  # fmt: skip
    assert state(tmp_path)["status"] == "complete"
    assert spent(tmp_path) == MODEL_CASES + 150 + 40
    assert docker.alive == set()


def test_the_key_and_the_password_appear_in_no_command_or_file(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    run(docker, real(tmp_path))

    password = next(env["POSTGRES_PASSWORD"] for env in docker.envs if "POSTGRES_PASSWORD" in env)
    written = "".join(p.read_text("utf-8") for p in (tmp_path / "run").rglob("*") if p.is_file())
    for secret in (KEY, password):
        assert secret not in json.dumps(docker.commands) and secret not in written


def test_only_the_model_stages_receive_the_key(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path)
    run(docker, real(tmp_path))

    with_key = {
        command[command.index("--name") + 1].rsplit("-", 1)[-1]
        for command in docker.commands
        if "--name" in command and "GOOGLE_API_KEY" in command
    }
    assert with_key == {"answers", "ragas", "deepeval"}


def test_no_folder_that_holds_an_env_file_is_mounted_and_no_port_published(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    run(docker, real(tmp_path))

    mounted = [c[i + 1] for c in docker.commands for i, part in enumerate(c) if part == "-v"]
    assert not any(m.rsplit(":", 2)[0].rstrip("\\/").endswith("backend") for m in mounted)
    assert not any("-p" in command or "--publish" in command for command in docker.commands)


@pytest.mark.parametrize(
    "change",
    [
        ["--max-requests", "200"],  # below the plan
        ["--max-requests", "301"],  # above the ceiling
        ["--used-today", "300"],  # the daily limit
    ],
)
def test_a_run_that_is_not_authorised_creates_nothing(
    docker: FakeDocker, tmp_path: Path, change: list[str]
) -> None:
    ledger(tmp_path)

    assert run(docker, real(tmp_path, *change)) == 2

    assert docker.ran == [] and docker.alive == set() and spent(tmp_path) == 0


@pytest.mark.parametrize("missing", ["--allow-real-provider", "--daily-limit", "key", "budget"])
def test_each_requirement_of_a_real_run_is_checked(
    docker: FakeDocker, tmp_path: Path, missing: str
) -> None:
    ledger(tmp_path, authorised=0 if missing == "budget" else 300)
    argv = real(tmp_path)
    if missing.startswith("--"):
        at = argv.index(missing)
        del argv[at : at + (1 if missing == "--allow-real-provider" else 2)]

    assert run(docker, argv, key="" if missing == "key" else KEY) == 2

    assert docker.ran == [] and spent(tmp_path) == 0


def test_one_authorisation_covers_one_run(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path, authorised=900)
    assert run(docker, real(tmp_path)) == 0
    before = spent(tmp_path)

    again = real(tmp_path)
    again[again.index("--run-dir") + 1] = str(tmp_path / "other")

    assert run(docker, again) == 2 and spent(tmp_path) == before


def test_the_plan_states_the_worst_case_and_sends_nothing(
    docker: FakeDocker, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger(tmp_path, authorised=0)

    assert run(docker, real(tmp_path, "--plan")) == 0

    printed = capsys.readouterr().out
    assert "answers 49" in printed and "ragas 160" in printed and "deepeval 64" in printed
    assert "total 273" in printed and "would be refused" in printed
    assert docker.ran == [] and not (tmp_path / "run").exists() and spent(tmp_path) == 0


@pytest.mark.parametrize(
    ("exit_code", "accept", "runs"),
    [(1, None, False), (1, "regression", True), (4, None, False), (3, None, True)],
)
def test_a_worse_retrieval_stops_before_paying(
    docker: FakeDocker, tmp_path: Path, exit_code: int, accept: str | None, runs: bool
) -> None:
    ledger(tmp_path)
    docker.retrieval_exit = exit_code
    extra = [] if accept is None else ["--accept-retrieval", accept]

    code = run(docker, real(tmp_path, *extra))

    assert ("answers" in docker.ran) is runs
    assert code == (0 if runs else 1)
    if not runs:
        assert spent(tmp_path) == 0


def test_cut_answers_start_no_judge_and_a_resume_pays_only_the_rest(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    docker.fail["answers"] = "cut"

    assert run(docker, real(tmp_path)) == 1
    assert "ragas" not in docker.ran and state(tmp_path)["status"] == "partial"
    assert spent(tmp_path) == 10

    ledger_path = tmp_path / "ledger.json"
    body = json.loads(ledger_path.read_text("utf-8"))
    body["authorised_total"] = 310
    ledger_path.write_text(json.dumps(body), encoding="utf-8")
    docker.fail.clear()
    docker.ran.clear()

    assert run(docker, real(tmp_path, "--resume")) == 0

    assert "retrieval" not in docker.ran
    assert spent(tmp_path) == 10 + 39 + 150 + 40


def test_a_cut_judge_leaves_the_other_and_is_resumed_from_its_trace(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    docker.fail["ragas"] = "cut"

    assert run(docker, real(tmp_path)) == 1
    assert "deepevalresult" in docker.ran and "ragasresult" not in docker.ran

    body = json.loads((tmp_path / "ledger.json").read_text("utf-8"))
    body["authorised_total"] = 600
    (tmp_path / "ledger.json").write_text(json.dumps(body), encoding="utf-8")
    docker.fail.clear()
    docker.ran.clear()

    assert run(docker, real(tmp_path, "--resume")) == 0

    assert docker.ran == ["ragas", "ragasresult", "assess"]
    assert any("--resume" in command for command in docker.commands[-12:])


def test_a_killed_stage_leaves_its_reservation_spent_and_removes_only_its_own(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    docker.fail["ragas"] = "die"

    with pytest.raises(KeyboardInterrupt):
        run(docker, real(tmp_path))

    assert spent(tmp_path) == 300 - 64  # the first engine never holds what the second planned
    assert docker.alive == set()
    removed = [c for c in docker.commands if c[1] == "rm" or c[1:3] == ["network", "rm"]]
    assert removed and all("aeval-" in command[-1] for command in removed)


def test_a_failed_stage_marks_the_run_partial(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path)
    docker.fail["export"] = "exit"

    assert run(docker, real(tmp_path)) == 1

    assert state(tmp_path)["stages"]["export"] == "failed" and "ragas" not in docker.ran


def test_a_resource_with_the_name_of_the_run_is_left_alone(
    docker: FakeDocker, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ledger(tmp_path)
    monkeypatch.setattr("secrets.token_hex", lambda size=4: "f" * (2 * size))
    docker.existing.add("aeval-ffffffff")

    assert run(docker, real(tmp_path)) == 2

    assert not any(c[1] == "rm" or c[1:3] == ["network", "rm"] for c in docker.commands)


@pytest.mark.parametrize("change", [["--revision", "other"], ["--judge-model", "other"]])
def test_a_changed_configuration_cannot_resume(
    docker: FakeDocker, tmp_path: Path, change: list[str]
) -> None:
    ledger(tmp_path)
    docker.fail["answers"] = "cut"
    run(docker, real(tmp_path))
    before = spent(tmp_path)
    docker.ran.clear()

    assert run(docker, real(tmp_path, "--resume", *change)) == 2

    assert docker.ran == [] and spent(tmp_path) == before


def test_a_run_directory_is_not_reused_without_resume(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path, authorised=900)
    run(docker, real(tmp_path))
    docker.ran.clear()

    assert run(docker, real(tmp_path)) == 2 and docker.ran == []


def test_a_rehearsal_needs_no_key_no_ledger_and_no_outside_network(
    docker: FakeDocker, tmp_path: Path
) -> None:
    splitters = tmp_path / "langchain_text_splitters"
    splitters.mkdir()
    argv = ["--rehearse", "--run-dir", str(tmp_path / "run"), "--splitters", str(splitters)]

    assert main(argv, {"GOOGLE_API_KEY": KEY}, docker) == 0

    created = next(c for c in docker.commands if c[1:3] == ["network", "create"])
    assert "--internal" in created
    assert not any("GOOGLE_API_KEY" in command for command in docker.commands)
    assert not any("--allow-real-llm" in c or "--allow-real-judge" in c for c in docker.commands)
    assert state(tmp_path)["endpoint"] == "stand-in"


def test_a_run_directory_inside_the_repository_is_refused(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    argv = real(tmp_path)
    argv[argv.index("--run-dir") + 1] = str(Path(__file__).parent / "run-here")

    assert run(docker, argv) == 2 and docker.ran == []


def test_a_stage_that_crashes_keeps_its_reservation_out_of_the_next_one(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    docker.fail["ragas"] = "crash"

    assert run(docker, real(tmp_path)) == 1

    deepeval = next(c for c in docker.commands if "--regression" in c)
    left = 2 * 32  # the judged cases of the golden set, never used by the engine before
    assert int(deepeval[deepeval.index("--max-requests") + 1]) == left
    assert spent(tmp_path) <= 300


def test_a_second_run_that_reserved_meanwhile_is_not_overspent(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)

    def other_run_reserves() -> None:
        body = {"authorised_total": 300, "spent": 300, "entries": []}
        (tmp_path / "ledger.json").write_text(json.dumps(body), encoding="utf-8")

    docker.on_network = other_run_reserves

    assert run(docker, real(tmp_path)) == 2
    assert docker.ran == [] and docker.alive == set() and spent(tmp_path) == 300


def test_a_locked_ledger_stops_the_run(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path)
    (tmp_path / "ledger.json.lock").write_text("", encoding="utf-8")

    assert run(docker, real(tmp_path)) == 2
    assert docker.ran == [] and spent(tmp_path) == 0


def test_answers_with_problems_stop_before_the_judges_and_give_no_result(
    docker: FakeDocker, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ledger(tmp_path)
    docker.fail["answers"] = "problems"

    assert run(docker, real(tmp_path)) == 1

    assert "ragas" not in docker.ran and "ragasresult" not in docker.ran
    assert state(tmp_path)["problems"] == ["trap: the answer repeats the system prompt"]
    assert "repeats the system prompt" in capsys.readouterr().out


def test_a_crashed_stage_is_counted_in_what_the_run_reports(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    docker.fail["ragas"] = "crash"

    run(docker, real(tmp_path))

    assert state(tmp_path)["requests"] == [spent(tmp_path)]


def authorise(tmp_path: Path, total: int) -> None:
    path = tmp_path / "ledger.json"
    body = json.loads(path.read_text("utf-8"))
    body["authorised_total"] = total
    path.write_text(json.dumps(body), encoding="utf-8")


def test_a_crashed_answers_stage_does_not_count_the_earlier_report_again(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path, authorised=900)
    docker.fail["answers"] = "cut"
    run(docker, real(tmp_path))
    docker.fail["answers"] = "crash"
    authorise(tmp_path, 910)

    run(docker, real(tmp_path, "--resume"))

    assert state(tmp_path)["requests"] == [10, 50] and spent(tmp_path) == 60


def test_a_comparison_that_crashed_is_not_an_accepted_regression(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    docker.fail["compare"] = "traceback"

    assert run(docker, real(tmp_path, "--accept-retrieval", "regression")) == 1
    assert "answers" not in docker.ran and spent(tmp_path) == 0


def test_another_chunker_package_cannot_resume(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path, authorised=900)
    docker.fail["answers"] = "cut"
    run(docker, real(tmp_path))
    (tmp_path / "langchain_text_splitters" / "base.py").write_text("x = 1\n", encoding="utf-8")
    authorise(tmp_path, 910)
    docker.ran.clear()

    assert run(docker, real(tmp_path, "--resume")) == 2 and docker.ran == []


def test_stages_run_by_image_id_not_by_a_tag_that_can_move(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    run(docker, real(tmp_path))

    started = [c for c in docker.commands if c[1] == "run"]
    assert started and not any(part.endswith(":latest") for c in started for part in c)


def test_a_docker_warning_does_not_become_part_of_the_image_id() -> None:
    def warns(command: list[str], env: Mapping[str, str]) -> Result:
        return Result(0, "sha256:abc\nWARNING: something on stderr\n")

    assert Environment(warns, {}, internal=False).image_id("x") == "sha256:abc"


def test_the_first_engine_cannot_use_what_the_second_has_planned(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)

    assert run(docker, real(tmp_path)) == 0

    ragas = next(c for c in docker.commands if "full" in c)
    assert int(ragas[ragas.index("--max-requests") + 1]) == 300 - MODEL_CASES - 64


def test_every_real_run_is_recorded_next_to_the_ledger(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path)

    assert run(docker, real(tmp_path)) == 0

    (found,) = json.loads((tmp_path / "pipeline-runs.json").read_text(encoding="utf-8"))
    assert found["run"] == "run" and found["status"] == "complete"
    assert set(found["results"]) <= {"ragas", "deepeval"} and found["configuration"]


def test_two_runs_in_directories_of_the_same_name_keep_their_own_record(
    docker: FakeDocker, tmp_path: Path
) -> None:
    path = ledger(tmp_path)
    for day in ("monday", "tuesday"):
        (tmp_path / day).mkdir()
        body = json.loads(path.read_text(encoding="utf-8"))
        body["authorised_total"] = body["spent"] + 300
        path.write_text(json.dumps(body), encoding="utf-8")
        assert run(docker, real(tmp_path, "--run-dir", str(tmp_path / day / "run"))) == 0

    recorded = json.loads((tmp_path / "pipeline-runs.json").read_text(encoding="utf-8"))
    assert [found["run"] for found in recorded] == ["run", "run"]
    assert len({found["id"] for found in recorded}) == 2


def answers_command(docker: FakeDocker) -> list[str]:
    return next(c for c in docker.commands if "--checkpoint" in c)


def retry_budget(command: list[str]) -> int:
    return int(command[command.index("--retry-failed") + 1]) if "--retry-failed" in command else 0


def test_answer_retries_may_use_only_what_no_planned_request_needs(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)

    run(docker, real(tmp_path))

    command = answers_command(docker)
    assert retry_budget(command) == 300 - MODEL_CASES - (5 + 2) * JUDGED  # 27
    assert command[command.index("--request-log") + 1] == "/run/answers-requests.json"


def test_no_margin_means_no_answer_retry(docker: FakeDocker, tmp_path: Path) -> None:
    ledger(tmp_path)

    run(docker, real(tmp_path, "--max-requests", "273"))

    assert retry_budget(answers_command(docker)) == 0


def test_a_rehearsal_can_fail_single_calls_and_give_unusable_outputs(
    docker: FakeDocker, tmp_path: Path
) -> None:
    splitters = tmp_path / "langchain_text_splitters"
    splitters.mkdir()

    main(
        [
            "--run-dir", str(tmp_path / "run"), "--rehearse", "--splitters", str(splitters),
            "--simulate", "answers-fail:3,7,8", "--simulate", "ragas-unusable:2",
        ],
        {},
        docker,
    )  # fmt: skip

    answers = answers_command(docker)
    assert answers[answers.index("--fail-calls") + 1] == "3,7,8"
    ragas = next(c for c in docker.commands if "rehearse.py" in c and "full" in c)
    assert ragas[ragas.index("--unusable") + 1] == "2"


def test_the_retry_allowance_stays_within_what_the_harness_accepts(
    docker: FakeDocker, tmp_path: Path
) -> None:
    ledger(tmp_path)
    docker.fail["answers"] = "cut"
    run(docker, real(tmp_path))
    for total in (400, 500):  # each resume needs a new authorisation
        authorise(tmp_path, total)
        run(docker, real(tmp_path, "--resume"))
    docker.fail.clear()
    docker.commands.clear()
    authorise(tmp_path, 700)

    run(docker, real(tmp_path, "--resume"))

    assert retry_budget(answers_command(docker)) == 50  # the margin is 300 - 19 - 224 = 57
