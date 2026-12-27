"""The stages of a run, their state and the budget they share.

A finished stage is never run again: a resume continues in the same directory, so the judges see
the same input and no answer or score is asked twice.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from tests.evaluation.budget import settle_run
from tests.evaluation.judge.resume import write_atomically
from tests.evaluation.pipeline.docker import Environment, Result
from tests.evaluation.pipeline.lock import ledger_lock
from tests.evaluation.pipeline.plan import (
    ANSWERS_CEILING,
    BACKEND,
    DEEPEVAL_CEILING,
    DEEPEVAL_PER_CASE,
    RAGAS_CEILING,
    Cases,
    worst_case,
)
from tests.evaluation.safety import scrub

RETRIEVAL_RESULTS = {
    0: "ok",
    1: "regression",
    2: "refused",
    3: "review",
    4: "incomplete",
    5: "uncalibrated",
}
ENGINES = {"ragas": RAGAS_CEILING, "deepeval": DEEPEVAL_CEILING}


@dataclass(frozen=True)
class Options:
    directory: Path
    revision: str
    images: Mapping[str, str]
    splitters: Path
    judge_model: str
    rehearse: bool
    accept_retrieval: str | None
    simulate: Mapping[str, str]  # rehearsal only: what the stand-in fails or gets wrong
    ledger: Path | None  # the pipeline ledger; None in a rehearsal
    cap: int
    key: str


class Run:
    def __init__(
        self, options: Options, environment: Environment, state: dict[str, Any], found: Cases
    ) -> None:
        self._options = options
        self._environment = environment
        self._cases = found
        self.state = state
        self.spent = 0  # requests of this invocation

    # --- files and containers -----------------------------------------------------------

    def save(self) -> None:
        write_atomically(
            self._options.directory / "run.json", json.dumps(self.state, indent=1) + "\n"
        )

    def _mounts(self) -> list[str]:
        """Only the folders that are needed: the backend folder also holds env files."""
        mounts = [
            f"{BACKEND / name}:/b/{name}:ro"
            for name in (
                "app",
                "tests",
                "alembic",
                "alembic.ini",
                "evaluation",
                "evaluation_deepeval",
            )  # fmt: skip
        ]
        return [
            *mounts,
            f"{self._options.splitters}:/extra/langchain_text_splitters:ro",
            f"{self._options.directory}:/run",
        ]

    def _container(
        self,
        stage: str,
        arguments: Sequence[str],
        *,
        image: str = "backend",
        workdir: str = "/b",
        path: str = "/b:/extra",
        secret: bool = False,
    ) -> Result:
        env = {
            "PYTHONPATH": path,
            "PYTHONDONTWRITEBYTECODE": "1",
            **self._environment.urls(),
        }
        if image != "backend":
            env = {"PYTHONPATH": path, "PYTHONDONTWRITEBYTECODE": "1"}
        if secret and not self._options.rehearse:
            env["GOOGLE_API_KEY"] = self._options.key
        result = self._environment.stage(
            stage,
            self._options.images[image],
            arguments,
            mounts=self._mounts(),
            workdir=workdir,
            env=env,
        )
        log = self._options.directory / "logs" / f"{stage}.log"
        log.parent.mkdir(exist_ok=True)
        secrets = [self._options.key, self._environment.password]
        with log.open("a", encoding="utf-8") as file:
            file.write(scrub(result.output, secrets) + f"\nexit {result.code}\n")
        return result

    def _done(self, stage: str) -> bool:
        return bool(self.state["stages"].get(stage) == "done")

    def _mark(self, stage: str, done: bool) -> bool:
        self.state["stages"][stage] = "done" if done else "failed"
        self.save()
        print(f"{stage}: {self.state['stages'][stage]}", flush=True)
        return done

    def _latest(self, folder: str, pattern: str) -> Path | None:
        found = sorted(
            (self._options.directory / folder).glob(pattern),
            key=lambda path: (path.stat().st_mtime_ns, path.as_posix()),
        )
        return found[-1] if found else None

    def _stamp(self, folder: str, pattern: str) -> tuple[Path, int] | None:
        found = self._latest(folder, pattern)
        return None if found is None else (found, found.stat().st_mtime_ns)

    def _json(self, path: Path | None) -> Any:
        if path is None:
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def _inside(self, path: Path) -> str:
        return "/run/" + path.relative_to(self._options.directory).as_posix()

    # --- budget ---------------------------------------------------------------------------

    def used(self) -> int:
        """What this invocation can no longer send. The stage ledgers know it better than the
        reports: a stage that crashed left its reservation there and wrote no report."""
        if self._options.ledger is None:
            return self.spent
        total = 0
        for path in (self._options.directory / "ledgers").glob(f"{self.state['attempts']}-*.json"):
            total += int(json.loads(path.read_text(encoding="utf-8"))["spent"])
        return total

    def _stage_ledger(self, stage: str) -> Path:
        """What is left of the reservation, as the ledger the stage script already checks."""
        folder = self._options.directory / "ledgers"
        folder.mkdir(exist_ok=True)
        path = folder / f"{self.state['attempts']}-{stage}.json"
        left = max(0, self._options.cap - self.used())
        path.write_text(
            json.dumps({"authorised_total": left, "spent": 0, "entries": []}), encoding="utf-8"
        )
        return path

    def record(self) -> None:
        """One line per real run, kept beside the ledger: a calibration cannot leave one out."""
        if self._options.ledger is None:
            return
        results: dict[str, Any] = {}
        for engine in ENGINES:
            body = self._json(self._latest("results", f"{engine}.json"))
            if body is None:
                continue
            complete = all(
                case["abstention"] or all(m["score"] is not None for m in case["metrics"])
                for case in body.get("cases", [])
            )
            checked = self.state.get("retrieval") in ("ok", "review")
            results[engine] = {
                "run_id": body["run_id"],
                "whole": checked and complete and not body.get("absent"),
            }
        path = self._options.ledger.with_name("pipeline-runs.json")
        with ledger_lock(self._options.ledger):
            held = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
            # A resume replaces its line; two directories of one name are two runs.
            identity = self.state.setdefault("id", uuid4().hex)
            self.save()
            held = [item for item in held if item.get("id") != identity]
            held.append(
                {
                    "id": identity,
                    "run": self._options.directory.name,
                    "date": datetime.now(UTC).date().isoformat(),
                    "revision": self._options.revision,
                    "configuration": self.state.get("configuration"),
                    "status": self.state.get("status"),
                    "results": results,
                }
            )
            write_atomically(path, json.dumps(held, indent=1) + "\n")

    def settle(self) -> None:
        """Replace the reservation by what the stage ledgers record, a killed stage included."""
        if self._options.ledger is None:
            return
        with ledger_lock(self._options.ledger):
            settle_run(self._options.ledger, reserved=self._options.cap, calls=self.used())

    # --- stages -------------------------------------------------------------------------------

    def retrieval(self) -> bool:
        if self._done("retrieval"):
            return True
        produced = self._container(
            "retrieval",
            ["python", "-m", "tests.evaluation", "--mode", "retrieval", "--embedder", "local",
             "--create-schema", "--out", "/run/retrieval", "--revision", self._options.revision],
        )  # fmt: skip
        report = self._latest("retrieval", "*.json")
        if produced.code == 2 or report is None:
            return self._mark("retrieval", False)
        compared = self._container(
            "compare",
            ["python", "-m", "tests.evaluation.retrieval_regression", "compare",
             "--report", self._inside(report)],
        )  # fmt: skip
        # A crash also exits with 1: only a printed result is a comparison.
        printed = "result: " in compared.output
        result = RETRIEVAL_RESULTS.get(compared.code, "refused") if printed else "refused"
        self.state["retrieval"] = result
        accepted = result in ("ok", "review") or result == self._options.accept_retrieval
        if not accepted:
            print(f"retrieval is {result}: stopped before any request (see logs/compare.log)")
        return self._mark("retrieval", accepted)

    def _retry_budget(self) -> int:
        """Answer calls that may be sent twice: only what no planned request of any stage needs."""
        checkpoint = self._json(self._options.directory / "answers-checkpoint.json")
        held = 0 if checkpoint is None else len(checkpoint["answers"])
        planned = sum(worst_case(self._cases, self.state["stages"], held).values())
        margin = self._options.cap - self.used() - planned
        return max(0, min(margin, ANSWERS_CEILING))  # what the harness accepts

    def answers(self) -> bool:
        if self._done("answers"):
            return True
        real = ["--llm", "gemini", "--allow-real-llm"]
        arguments = [
            "python", "-m", "tests.evaluation", "--mode", "answers", "--embedder", "local",
            "--create-schema", "--out", "/run/answers", "--revision", self._options.revision,
            "--checkpoint", "/run/answers-checkpoint.json",
            "--max-calls", str(ANSWERS_CEILING),
            "--retry-failed", str(self._retry_budget()),
            "--request-log", "/run/answers-requests.json",
        ]  # fmt: skip
        if self._options.rehearse:
            arguments += ["--llm", "fake"]
            if "answers" in self._options.simulate:
                arguments += ["--fail-after", self._options.simulate["answers"]]
            if "answers-fail" in self._options.simulate:
                arguments += ["--fail-calls", self._options.simulate["answers-fail"]]
        else:
            arguments += [*real, "--ledger", self._inside(self._stage_ledger("answers"))]
        # A resume on the same day rewrites the file of the earlier attempt: compare its time too.
        before = self._stamp("answers", "*.json")
        result = self._container("answers", arguments, secret=True)
        found = self._latest("answers", "*.json")
        written = self._stamp("answers", "*.json") != before
        report = self._json(found) if written else None
        if result.code == 2 or report is None:
            return self._mark("answers", False)
        calls = int(report["header"]["model_calls"])
        self.spent += calls
        obtained = len(report["answers"]) + len(report["unsent_cases"])
        # A partial set is never judged: its scores could not be reused once it is completed.
        complete = not report["failed_cases"] and obtained == self._cases.model
        # A leaked prompt, forbidden text or broken isolation: no score and no verdict of them.
        self.state["problems"] = report["problems"]
        for problem in report["problems"]:
            print(scrub(f"problem: {problem}", [self._options.key]))
        return self._mark("answers", complete and not report["problems"])

    def export(self) -> bool:
        if self._done("export"):
            return True
        report = self._latest("answers", "*.json")
        assert report is not None  # noqa: S101 - the answers stage is done
        exported = self._container(
            "export",
            ["python", "-m", "tests.evaluation.judge", "export", "--create-schema",
             "--source", self._inside(report), "--out", "/run/scoring-input.json"],
        )  # fmt: skip
        if exported.code != 0:
            return self._mark("export", False)
        absent = self._container(
            "absent",
            ["python", "-m", "tests.evaluation.judge", "absent", "--report", self._inside(report),
             "--input", "/run/scoring-input.json", "--out", "/run/absent.json"],
        )  # fmt: skip
        return self._mark("export", absent.code == 0)

    def judge(self, engine: str) -> bool:
        if self._done(engine):
            return True
        folder = "evaluation" if engine == "ragas" else "evaluation_deepeval"
        left = self._options.cap - self.used()
        if engine == "ragas" and not self._done("deepeval"):
            left -= DEEPEVAL_PER_CASE * self._cases.judged  # planned: no retry may take them
        cap = max(0, min(ENGINES[engine], left))
        script = "rehearse.py" if self._options.rehearse else "score.py"
        arguments = ["python", script, *(["full"] if engine == "ragas" else ["--regression"])]
        arguments += [
            "--input", "/run/scoring-input.json", "--out", f"/run/{engine}",
            "--model", self._options.judge_model, "--max-requests", str(cap),
            "--revision", self._options.revision,
        ]  # fmt: skip
        earlier = self._latest(engine, "run-*/trace.json")
        if earlier is not None:
            arguments += ["--resume", self._inside(earlier.parent)]
        if self._options.rehearse:
            for name, flag in ((engine, "--fail-after"), (f"{engine}-unusable", "--unusable")):
                if name in self._options.simulate:
                    arguments += [flag, self._options.simulate[name]]
        else:
            ledger = self._inside(self._stage_ledger(engine))
            arguments += ["--allow-real-judge", "--ledger", ledger]
        before = self._latest(engine, "run-*/*-rag-quality-*.json")
        result = self._container(
            engine,
            arguments,
            image=engine,
            workdir=f"/b/{folder}",
            path=f"/b:/b/{folder}",
            secret=True,
        )
        found = self._latest(engine, "run-*/*-rag-quality-*.json")
        report = None if found == before else self._json(found)
        if found is None or report is None:
            return self._mark(engine, False)
        self.spent += int(report["requests"])
        lost = any(case["lost_to_provider"] for case in report["cases"])
        untyped = any(
            item["not_classified"] and not item["not_classified"].startswith("unusable")
            for item in report["errors"].values()
        )
        if not (result.code == 0 and not lost and not untyped):
            return self._mark(engine, False)
        self.state["reports"][engine] = self._inside(found)
        return self._mark(engine, True)

    def results(self) -> bool:
        """One result file per finished engine, then the application's verdict of them."""
        written = []
        for engine in ENGINES:
            if not self._done(engine):
                continue
            out = f"/run/results/{engine}.json"
            if not self._done(f"{engine}result"):
                converted = self._container(
                    f"{engine}result",
                    ["python", "-m", "tests.evaluation.judge", "export-results",
                     "--report", self.state["reports"][engine], "--out", out,
                     "--absent", "/run/absent.json",
                     "--configuration", self.state["configuration"]],
                )  # fmt: skip
                if not self._mark(f"{engine}result", converted.code == 0):
                    continue
            written.append(out)
        if not written:
            return False
        assessed = self._container(
            "assess",
            ["python", "-m", "tests.evaluation.judge", "assess", "--results", *written,
             "--out", "/run/assessment.json"],
        )  # fmt: skip
        return self._mark("assess", assessed.code == 0) and len(written) == len(ENGINES)

    def all_stages(self) -> bool:
        if not (self.retrieval() and self.answers() and self.export()):
            return False
        judged = [self.judge(engine) for engine in ENGINES]  # both, even when the first fails
        return self.results() and all(judged)
