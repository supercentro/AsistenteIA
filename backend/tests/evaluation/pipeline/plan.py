"""What a run would cost and what identifies it, read from committed files only."""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tests.evaluation.safety import HarnessRefusedError

BACKEND = Path(__file__).resolve().parents[3]
EVALUATION = BACKEND / "tests" / "evaluation"
ANSWERS_CEILING, RAGAS_CEILING, DEEPEVAL_CEILING = 50, 250, 200
RUN_CEILING = 300
# Requests per judged case: faithfulness 2, relevancy 1, coverage 2; a score and a classification.
RAGAS_PER_CASE, DEEPEVAL_PER_CASE = 5, 2
JUDGED_KINDS = ("answerable", "follow_up")
# Everything that can change what a run measures. Generated files and ledgers are not listed.
CODE = (
    ("app", "**/*.py"),
    ("alembic", "**/*.py"),
    ("tests/evaluation", "**/*.py"),
    ("tests/evaluation/golden_set", "**/*"),
    ("tests/evaluation/references", "*.json"),
    ("tests/evaluation", "retrieval_reference.json"),
    ("evaluation", "*.py"),
    ("evaluation", "uv.lock"),
    ("evaluation_deepeval", "*.py"),
    ("evaluation_deepeval", "uv.lock"),
    (".", "uv.lock"),
)


@dataclass(frozen=True)
class Cases:
    model: int  # sent to the generator, unless nothing is retrieved
    judged: int


def cases() -> Cases:
    body = json.loads((EVALUATION / "golden_set" / "cases.json").read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = body["cases"] if isinstance(body, dict) else body
    asked = [item for item in items if item.get("model")]
    return Cases(len(asked), sum(item["kind"] in JUDGED_KINDS for item in asked))


def worst_case(found: Cases, done: Mapping[str, str], answered: int) -> dict[str, int]:
    """Requests of the stages still to run, retries apart."""
    stages = {
        "answers": found.model - answered,
        "ragas": RAGAS_PER_CASE * found.judged,
        "deepeval": DEEPEVAL_PER_CASE * found.judged,
    }
    return {name: 0 if done.get(name) == "done" else count for name, count in stages.items()}


def code_digest(root: Path = BACKEND) -> str:
    digest = hashlib.sha256()
    listed = sorted(
        {
            path
            for folder, pattern in CODE
            for path in (root / folder).glob(pattern)
            if path.is_file() and "__pycache__" not in path.parts
        }
    )
    if not listed:
        raise HarnessRefusedError("no code to identify the run by")
    for path in listed:
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        # Line endings depend on the checkout.
        digest.update(hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).digest())
    return digest.hexdigest()


def package_digest(folder: Path) -> str:
    """The mounted chunker is the host's copy: the lock file does not say which one it is."""
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*.py")):
        digest.update(path.relative_to(folder).as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).digest())
    return digest.hexdigest()


def configuration(fingerprint: Mapping[str, str]) -> str:
    text = json.dumps(dict(fingerprint), sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
