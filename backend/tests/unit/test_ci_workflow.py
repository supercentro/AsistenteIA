"""The mandatory privilege gate of the CI workflow (change `database-least-privilege`, task 10.1).

The workflow file is parsed, not run: these tests fail when the job disappears, loses a step, gets
a way to hide a failure, or receives more rights than it needs. The behaviour of the gate itself
(a failing step fails the job, a missing prerequisite fails it, a table without a decision fails
it) is proved by `reports/group-10` against disposable clusters, because GitHub is not available
locally.
"""

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = Path(
    __import__("os").environ.get("CI_WORKFLOW_UNDER_TEST", REPO / ".github/workflows/ci.yml")
)
SCRIPTS = REPO / ".github" / "scripts"
GATE_STEPS = [
    "prerequisites",
    "clusters",
    "flow",
    "drift-selfcheck",
    "privilege-unit",
    "role-suites",
    "roles-mode",
    "browser-flow",
    "summary",
]
ADMIN_VARIABLES = {
    "ADMIN_DATABASE_URL",
    "MIGRATION_DATABASE_URL",
    "DB_MIGRATOR_PASSWORD",
    "DB_APP_PASSWORD",
    "DB_WORKER_PASSWORD",
    "DB_CLI_PASSWORD",
    "TEST_ADMIN_DATABASE_URL",
    "TEST_CLUSTER_IS_DISPOSABLE",
}


@pytest.fixture(scope="module")
def workflow() -> dict[str, Any]:
    loaded = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    loaded["on"] = loaded.pop(True, loaded.get("on"))  # YAML reads the key `on` as True
    return dict(loaded)


@pytest.fixture(scope="module")
def job(workflow: dict[str, Any]) -> dict[str, Any]:
    assert "privileges" in workflow["jobs"], "the privilege gate job is missing"
    return dict(workflow["jobs"]["privileges"])


def run_texts(job_: dict[str, Any]) -> list[str]:
    return [str(step.get("run", "")) for step in job_["steps"]]


def test_the_workflow_runs_on_push_and_pull_request_only(workflow: dict[str, Any]) -> None:
    assert set(workflow["on"]) == {"push", "pull_request"}  # never pull_request_target


def test_the_token_has_read_only_rights_everywhere(workflow: dict[str, Any]) -> None:
    assert workflow["permissions"] == {"contents": "read"}
    for name, job_ in workflow["jobs"].items():
        assert job_.get("permissions", {"contents": "read"}) == {"contents": "read"}, name


def test_no_repository_or_organisation_secret_is_used() -> None:
    assert not re.search(r"\$\{\{\s*secrets\.", WORKFLOW.read_text(encoding="utf-8"))


def test_the_gate_runs_on_a_github_hosted_runner_with_a_time_limit(job: dict[str, Any]) -> None:
    assert (
        job["runs-on"] == "ubuntu-latest"
    )  # never a self-hosted runner with a persistent database
    assert 0 < int(job["timeout-minutes"]) <= 45


def test_the_gate_has_two_exclusive_pinned_clusters(job: dict[str, Any]) -> None:
    services = job["services"]

    assert set(services) == {"flow", "tests"}
    assert {s["image"] for s in services.values()} == {"pgvector/pgvector:0.8.7-pg15"}
    ports = [str(p).split(":")[0] for s in services.values() for p in s["ports"]]
    assert len(ports) == len(set(ports)) == 2  # the two clusters never share a port


def test_the_gate_steps_exist_in_order(job: dict[str, Any]) -> None:
    calls = []
    for text in run_texts(job):
        found = re.findall(r"privilege_gate\.sh\s+([a-z-]+)", text)
        calls.extend(found)

    assert calls == GATE_STEPS


def test_no_step_can_hide_a_failure(job: dict[str, Any]) -> None:
    assert "continue-on-error" not in yaml.safe_dump(job)
    for text in run_texts(job):
        assert "|| true" not in text and "set +e" not in text and "exit 0" not in text
    for step in job["steps"]:
        assert step.get("if") in (None, "always()"), step  # only the summary may run on failure


def test_the_summary_always_runs_and_is_the_last_step(job: dict[str, Any]) -> None:
    last = job["steps"][-1]

    assert last.get("if") == "always()" and "privilege_gate.sh summary" in last["run"]


def test_the_administrator_credentials_are_not_job_wide(job: dict[str, Any]) -> None:
    assert not ADMIN_VARIABLES & set(job.get("env", {}))
    assert job["env"]["APP_ENV"] == "test"


def test_the_disposable_flag_is_set_only_by_the_gate_after_the_cluster_proved_itself() -> None:
    assert "TEST_CLUSTER_IS_DISPOSABLE" not in WORKFLOW.read_text(encoding="utf-8")
    script = (SCRIPTS / "privilege_gate.sh").read_text(encoding="utf-8")
    body = script[script.index("tests_environment() {") :]
    body = body[: body.index("\n}\n")]

    assert body.index("assert_disposable_cluster.py") < body.index(
        "TEST_CLUSTER_IS_DISPOSABLE=true"
    )
    assert script.count("TEST_CLUSTER_IS_DISPOSABLE=true") == 1


def test_checkout_does_not_keep_the_token(job: dict[str, Any]) -> None:
    checkout = next(
        s for s in job["steps"] if str(s.get("uses", "")).startswith("actions/checkout")
    )

    assert checkout["with"]["persist-credentials"] is False


def test_every_action_is_pinned_to_a_commit(workflow: dict[str, Any]) -> None:
    for name, job_ in workflow["jobs"].items():
        for step in job_["steps"]:
            if "uses" in step:
                assert re.search(r"@[0-9a-f]{40}$", step["uses"]), (name, step["uses"])


def test_the_backend_job_leaves_the_role_bound_tests_to_the_gate(workflow: dict[str, Any]) -> None:
    runs = [str(s.get("run", "")) for s in workflow["jobs"]["backend"]["steps"]]
    integration = next(r for r in runs if "pytest tests/integration" in r)

    assert "not role_bound" in integration and "continue-on-error" not in integration


def test_the_gate_scripts_fail_on_any_error() -> None:
    for name in ("privilege_gate.sh",):
        text = (SCRIPTS / name).read_text(encoding="utf-8")
        assert "set -euo pipefail" in text.splitlines()  # the option itself, not a comment
        assert "|| true" not in text and "set +e" not in text
    assert (SCRIPTS / "check_results.py").is_file()
    assert (SCRIPTS / "assert_disposable_cluster.py").is_file()


# ---- wiring of the gate script (review M2 of group 10) -------------------------------------------


def gate_text() -> str:
    return (SCRIPTS / "privilege_gate.sh").read_text(encoding="utf-8")


def function_body(name: str) -> str:
    text = gate_text()
    start = text.index(f"{name}() {{")
    return text[start : text.index("\n}\n", start)]


def test_the_summary_checks_every_report_with_its_minimum() -> None:
    body = function_body("step_summary")

    for report, minimum in (
        ("unit.xml", 60),
        ("role-suites.xml", 400),
        ("roles-mode.xml", 480),
        ("e2e-main.xml", 2),
        ("e2e-auth.xml", 5),
    ):
        assert re.search(rf"{re.escape(report)}:\$\{{MIN_[A-Z_]+:-{minimum}\}}", body), report


def test_the_role_bound_and_the_roles_mode_steps_select_the_expected_tests() -> None:
    suites = function_body("step_role_suites")
    mode = function_body("step_roles_mode")

    assert "-m role_bound" in suites and "--junitxml" in suites
    assert "--least-privilege -m least_privilege" in mode and "--junitxml" in mode


def test_the_flow_runs_the_real_commands_twice_and_verifies_each_time() -> None:
    flow = function_body("step_flow")

    for command in ("bootstrap", "migrate", "verify"):
        assert len(re.findall(rf"^  {command}$", flow, re.MULTILINE)) == 2, command
    assert "alembic_check.py" in flow


def test_the_drift_selfcheck_requires_the_right_failure_and_a_clean_recovery() -> None:
    body = function_body("step_drift_selfcheck")

    assert "that the matrix does not grant" in body
    assert "db-grants" in body and body.rstrip().endswith("verify")


def test_the_privilege_unit_step_runs_the_matrix_tests_and_the_gate_tests() -> None:
    body = function_body("step_privilege_unit")

    for name in ("test_db_privileges_matrix", "test_db_privileges_inventory", "test_ci_workflow"):
        assert name in body


def test_every_module_that_builds_a_cluster_is_role_bound_and_none_is_left_out() -> None:
    from tests.conftest import LEAST_PRIVILEGE_MODULES, ROLE_BOUND_PREFIXES

    integration = Path(__file__).resolve().parents[1] / "integration"
    for module in sorted(integration.glob("test_*.py")):
        source = module.read_text(encoding="utf-8")
        if "cluster as cluster" in source or "import cluster" in source:
            assert module.stem.startswith(ROLE_BOUND_PREFIXES), module.stem
            assert module.stem not in LEAST_PRIVILEGE_MODULES, module.stem


def test_every_job_has_a_time_limit_and_no_job_keeps_the_token(workflow: dict[str, Any]) -> None:
    for name, job_ in workflow["jobs"].items():
        assert 0 < int(job_["timeout-minutes"]) <= 45, name
        checkout = next(
            s for s in job_["steps"] if str(s.get("uses", "")).startswith("actions/checkout")
        )
        assert checkout["with"]["persist-credentials"] is False, name


# ---- the browser flow of the gate (change `main-flow-e2e`) -------------------------------------


def test_the_browser_step_runs_the_main_flow_first_and_then_the_authentication_cases() -> None:
    body = function_body("step_browser_flow")

    main = body.index("main-flow.real-backend")
    auth = body.index("real-backend.spec.ts", main + len("main-flow.real-backend") + 10)
    assert main < auth
    assert body.count("--workers=1") == 2
    assert '--grep-invert "token expiry"' in body  # excluded by title, never skipped
    assert "e2e-main.xml" in body and "e2e-auth.xml" in body


def test_every_process_of_the_browser_step_gets_only_its_own_variables() -> None:
    body = function_body("step_browser_flow")
    started = [line for line in body.splitlines() if "env -i" in line]

    assert len(started) >= 6  # CLI, API, worker, web server and the two test runs
    for forbidden in ("PG_ADMIN", "admin_url", "DB_MIGRATOR", "migrator_url", "GOOGLE_API_KEY"):
        assert forbidden not in body, forbidden
    assert "tests.e2e_app:factory" in body and "--no-proxy-headers" in body
    assert "ALLOW_SUPERUSER_DATABASE_ROLE" not in body


def test_the_browser_step_refuses_taken_ports_and_always_stops_its_processes() -> None:
    body = function_body("step_browser_flow")

    assert "require_free_port" in body and "trap stop_e2e EXIT" in body
    assert "5173 " not in body and ":8000" not in body


def test_the_job_has_no_provider_key_and_installs_the_pinned_browser(job: dict[str, Any]) -> None:
    assert "GOOGLE_API_KEY" not in WORKFLOW.read_text(encoding="utf-8")
    runs = run_texts(job)
    assert any(r.strip() == "npm ci" for r in runs)
    assert any("playwright install --with-deps chromium" in r for r in runs)


def test_each_process_of_the_browser_step_gets_the_connection_of_its_own_role() -> None:
    continuation = chr(92) + chr(10)  # a backslash at the end of a shell line
    body = function_body("step_browser_flow").replace(continuation, " ")
    starts = [line for line in body.splitlines() if "env -i" in line]
    (cli,) = [line for line in starts if "app.cli create-teacher" in line]
    (api,) = [line for line in starts if "tests.e2e_app:factory" in line]
    (worker,) = [line for line in starts if "app.worker" in line]
    browsers = [line for line in starts if "test:e2e" in line]

    assert 'CLI_DATABASE_URL="$cli_url"' in cli
    assert 'DATABASE_URL="$app_url"' in api and "worker_url" not in api
    assert 'DATABASE_URL="$worker_url"' in worker and "app_url" not in worker
    assert len(browsers) == 2
    for line in browsers + [line for line in starts if "vite" in line]:
        assert "_url" not in line and "DB_" not in line and "jwt" not in line, line


def test_the_browser_step_checks_ports_and_local_env_files_before_starting_anything() -> None:
    body = function_body("step_browser_flow")
    first_start = body.index("env -i")

    assert body.index('require_free_port "$api_port"') < first_start
    assert body.index('require_free_port "$web_port"') < first_start
    assert body.index("refuse_local_env_files") < first_start
    guard = function_body("refuse_local_env_files")
    for name in (".env", ".env.worker", ".env.cli", "../frontend/.env", "../frontend/.env.local"):
        assert f" {name}" in guard, name
