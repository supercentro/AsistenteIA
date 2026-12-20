"""Supply-chain and disclosure controls (change `security-hardening-supply-chain`).

The files are parsed, not run: these tests fail when an action goes back to a movable tag, when a
workflow gains `pull_request_target` or a secret, when Dependabot or CodeQL loses its bounds, or
when `SECURITY.md` loses a section or gains a personal address. `REPO_UNDER_TEST` points the tests
at a copy of the repository, which is how the mutation and rollback checks run.
"""

import json
import os
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(os.environ.get("REPO_UNDER_TEST", Path(__file__).resolve().parents[3]))
WORKFLOWS = sorted(
    [
        *(REPO / ".github" / "workflows").glob("*.y*ml"),
        *(REPO / ".github").glob("actions/**/action.y*ml"),
    ]
)
SHA_USE = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
REQUIRED_JOBS = {"backend", "frontend", "privileges"}


def load(path: Path) -> dict[str, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    loaded["on"] = loaded.pop(True, loaded.get("on"))  # YAML reads the key `on` as True
    return dict(loaded)


def uses_lines(path: Path) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.lstrip().startswith("#"):
            continue
        if re.search(r"(^|\s)uses:\s*(#.*)?$", line) or re.search(r"[{,]\s*uses:", line):
            raise AssertionError(f"{path.name}:{number}: write `uses:` with its value on one line")
        if re.match(r"^\s*(?:-\s+)?uses:\s*\S+", line):
            found.append((number, line))
    return found


def test_there_are_workflows() -> None:
    assert (REPO / ".github" / "workflows" / "ci.yml").exists()


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_every_third_party_action_is_pinned_to_a_commit_with_a_version_comment(path: Path) -> None:
    for number, line in uses_lines(path):
        body = line.split("uses:", 1)[1].strip()
        reference, _, comment = body.partition("#")
        reference = reference.strip()
        if reference.startswith("./"):
            continue
        assert SHA_USE.match(reference), f"{path.name}:{number} is not pinned to a full SHA"
        assert re.match(r"^\s*v?\d+(\.\d+)*", comment), (
            f"{path.name}:{number} has no version comment after the SHA"
        )


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_no_workflow_uses_pull_request_target_or_a_secret(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert "pull_request_target" not in text
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    reads_a_secret = re.search(r"\$\{\{[^}]*\bsecrets\b", code) or re.search(
        r"secrets:\s*inherit", code
    )
    assert not reads_a_secret, "a workflow must not read a repository secret"


def test_the_required_jobs_and_their_markers_are_unchanged() -> None:
    workflow = load(REPO / ".github" / "workflows" / "ci.yml")
    assert set(workflow["jobs"]) >= REQUIRED_JOBS
    assert workflow["permissions"] == {"contents": "read"}
    audits = [
        step["name"]
        for job in workflow["jobs"].values()
        for step in job["steps"]
        if step.get("continue-on-error")
    ]
    assert audits, "the dependency audits must stay non-blocking"
    assert all(name.startswith("Dependency audit") for name in audits)


def test_dependabot_is_declared_and_bounded() -> None:
    path = REPO / ".github" / "dependabot.yml"
    assert path.exists(), "the Dependabot configuration is missing"
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert config["version"] == 2
    entries = config["updates"]
    assert [entry["package-ecosystem"] for entry in entries] == ["github-actions"]
    entry = entries[0]
    assert entry["directory"] == "/"
    assert entry["schedule"]["interval"] == "weekly"
    assert entry["open-pull-requests-limit"] == 3
    assert entry["groups"], "updates must be grouped"
    assert entry["groups"]["actions"]["update-types"] == ["minor", "patch"]


def test_codeql_is_declared_with_least_privilege() -> None:
    path = REPO / ".github" / "workflows" / "codeql.yml"
    assert path.exists(), "the CodeQL workflow is missing"
    workflow = load(path)
    triggers = workflow["on"]
    assert triggers["push"] == {"branches": ["main"]}
    assert "pull_request" in triggers
    assert "schedule" in triggers
    assert workflow["permissions"] == {"contents": "read"}
    jobs = workflow["jobs"]
    assert set(jobs) == {"analyze"}
    job = jobs["analyze"]
    assert job["runs-on"] == "ubuntu-latest"
    assert job["permissions"]["security-events"] == "write"
    assert job["permissions"]["contents"] == "read"
    languages = {entry["language"] for entry in job["strategy"]["matrix"]["include"]}
    assert languages == {"python", "javascript-typescript"}
    assert all(entry["build-mode"] == "none" for entry in job["strategy"]["matrix"]["include"])


def test_codeql_is_not_a_job_of_the_required_checks() -> None:
    codeql = load(REPO / ".github" / "workflows" / "codeql.yml")
    assert not REQUIRED_JOBS & set(codeql["jobs"])


def test_security_policy_has_its_sections_and_no_personal_data() -> None:
    path = REPO / "SECURITY.md"
    assert path.exists(), "SECURITY.md is missing"
    text = path.read_text(encoding="utf-8")
    for heading in (
        "Supported versions",
        "Reporting a vulnerability",
        "Scope",
        "Data",
        "Response",
    ):
        assert re.search(rf"^#+\s+.*{heading}", text, re.MULTILINE), f"missing section {heading}"
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text), "no e-mail address is allowed"
    assert "fictitious" in text
    assert "No response time" in text
    assert "without technical details" in text


# Critical advisories with a patched release, as (id, package, first affected, first patched).
# Change `frontend-vite-security-update`; add a row when another critical alert is closed.
LOCKED_ADVISORIES: tuple[tuple[str, str, tuple[int, ...], tuple[int, ...]], ...] = (
    ("GHSA-p4f5-76q4-ffq7", "vite", (8, 3, 0), (8, 3, 7)),
    ("GHSA-p4f5-76q4-ffq7", "vite", (8, 2, 0), (8, 2, 5)),
    ("GHSA-p4f5-76q4-ffq7", "vite", (8, 0, 0), (8, 1, 7)),
    ("GHSA-p4f5-76q4-ffq7", "vite", (7, 0, 0), (7, 3, 8)),
    ("GHSA-p4f5-76q4-ffq7", "vite", (4, 0, 0), (6, 4, 6)),
)


def _version_tuple(version: str) -> tuple[int, ...]:
    assert "-" not in version, f"pre-release version {version!r} is not accepted in the lock"
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    assert match, f"unexpected version {version!r}"
    return tuple(int(part) for part in match.groups())


def test_frontend_lock_avoids_recorded_critical_advisories() -> None:
    lock = json.loads((REPO / "frontend" / "package-lock.json").read_text(encoding="utf-8"))
    for advisory, package, first_affected, first_patched in LOCKED_ADVISORIES:
        copies = {
            key: entry["version"]
            for key, entry in lock["packages"].items()
            if key == f"node_modules/{package}" or key.endswith(f"/node_modules/{package}")
        }
        assert copies, f"{package} is not in the lock file"
        for key, version in copies.items():
            locked = _version_tuple(version)
            assert not (first_affected <= locked < first_patched), (
                f"{advisory}: {key} {version} is affected; "
                f"use {'.'.join(map(str, first_patched))} or later"
            )
