"""The scorer runs where neither the product nor its dependencies exist (design D3)."""

import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
MODULES = [
    "tests.evaluation.safety",
    "tests.evaluation.budget",
    "tests.evaluation.judge.inputs",
    "tests.evaluation.judge.references",
    "tests.evaluation.judge.gate",
    "tests.evaluation.judge.scoring",
    "tests.evaluation.judge.report",
    "tests.evaluation.judge.comparison",
    "tests.evaluation.judge.labels",
    "tests.evaluation.judge.authorize",
    "tests.evaluation.judge.spike",
    "tests.evaluation.judge.checks",
    "tests.evaluation.judge.preflight",
    "tests.evaluation.judge.answers",
    "tests.evaluation.judge.resume",
    "tests.evaluation.judge.correctness",
    "tests.evaluation.judge.trial",
    "tests.evaluation.judge.results",
]
BLOCKED = ("app", "sqlalchemy", "pydantic", "ragas", "langchain", "google", "httpx")

PROBE = """
import importlib, sys

class Block:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in {blocked!r}:
            raise ImportError("blocked: " + name)

sys.meta_path.insert(0, Block())
importlib.import_module({module!r})
"""


@pytest.mark.parametrize("module", MODULES)
def test_module_imports_only_the_standard_library_and_the_harness(module: str) -> None:
    code = PROBE.format(blocked=BLOCKED, module=module)
    result = subprocess.run(  # noqa: S603 - fixed code, this interpreter
        [sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_the_guards_still_raise_the_same_refusal_class() -> None:
    from tests.evaluation import guards, safety

    assert guards.HarnessRefusedError is safety.HarnessRefusedError
    assert guards.scrub is safety.scrub
