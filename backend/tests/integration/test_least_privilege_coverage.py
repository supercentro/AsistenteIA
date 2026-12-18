"""The role-bound suite covers every entry point (change `database-least-privilege`, task 9.1).

A route, a CLI subcommand or a worker path without a scenario that runs under the least-privilege
roles and asserts the persisted state fails the build. The registries live next to the scenarios
(`SCENARIOS` of `test_db_roles_api_routes`, `CLI_SCENARIOS` and `WORKER_SCENARIOS` below); a new
entry point therefore cannot ship without a role-bound test, which is how the persisted-state
requirement of the `database-roles` capability is kept.
"""

import importlib
import inspect
import re
from types import ModuleType

from app.cli import DATABASE_COMMANDS, build_parser
from app.repositories.ingestion_job_repository import IngestionJobRepository
from tests.integration import test_db_roles_account_security as account_security
from tests.integration import test_db_roles_api_routes as api_scenarios
from tests.integration.helpers import build_app

# API routes whose role-bound scenario is in `test_db_roles_account_security`: the call it makes.
ACCOUNT_SECURITY_CALLS = {
    "/api/v1/auth/logout": "client.post(LOGOUT",
    "/api/v1/auth/mfa/verify": "client.post(VERIFY",
}

# CLI subcommand -> (module, test function) that runs it under the CLI or administrator role.
CLI_SCENARIOS = {
    "llm-usage-report": (
        "test_db_roles_llm_usage",
        "test_the_cli_reports_the_usage_and_exits_non_zero_over_a_limit",
    ),
    "llm-usage-purge": (
        "test_db_roles_llm_usage",
        "test_the_cli_purges_only_what_is_older_than_the_retention",
    ),
    "create-admin": (
        "test_db_roles_admin",
        "test_the_cli_role_creates_an_administrator_and_prints_no_secret",
    ),
    "create-teacher": (
        "test_db_roles_teacher",
        "test_the_cli_role_creates_a_teacher_and_prints_no_secret",
    ),
    **{
        command: (
            "test_db_roles_student_eligibility",
            "test_the_commands_write_one_audit_row_per_change_and_none_for_a_repeat",
        )
        for command in ("approve-student", "revoke-student")
    },
    **{
        command: (
            "test_db_roles_account_security",
            "test_the_commands_work_end_to_end_under_the_cli_role",
        )
        for command in (
            "admin-reset-password",
            "admin-disable",
            "admin-enable",
            "admin-revoke-sessions",
        )
    },
    **{
        command: (
            "test_db_roles_account_security",
            "test_an_administrator_signs_in_in_two_steps_under_the_restricted_roles",
        )
        for command in ("admin-mfa-enroll", "admin-mfa-reset")
    },
    "seed": ("test_db_roles_teacher", "test_the_seed_follows_the_same_path_under_the_cli_role"),
    "db-bootstrap": (
        "test_db_admin_bootstrap",
        "test_roles_are_created_with_minimal_attributes_and_limits",
    ),
    "db-adopt": ("test_db_admin_adopt", "test_adoption_moves_every_object_keeps_rows_and_catalog"),
    "db-migrate": (
        "test_db_admin_grants",
        "test_migrate_runs_alembic_as_the_migrator_and_applies_the_matrix_exactly",
    ),
    "db-grants": (
        "test_db_admin_grants",
        "test_migrate_runs_alembic_as_the_migrator_and_applies_the_matrix_exactly",
    ),
    "db-verify": ("test_db_admin_verify", "test_a_healthy_database_has_no_findings"),
    "db-audit-purge": ("test_db_roles_operator_audit", "test_only_expired_records_are_purged"),
}
# Worker path -> test function of `test_db_roles_paths` that runs it under the worker role.
WORKER_SCENARIOS = {
    "claim": "test_the_worker_completes_one_and_many_chunk_documents",
    "renew": "test_the_worker_completes_one_and_many_chunk_documents",
    "complete": "test_the_worker_completes_one_and_many_chunk_documents",
    "mark_failed": "test_the_worker_fails_a_document_and_sweeps_under_its_role",
    "erase_payload": "test_the_worker_erases_a_payload_and_clears_the_lease_under_its_role",
    "sweep": "test_the_sweep_writes_under_the_worker_role_on_each_of_its_three_branches",
}


def module(name: str) -> ModuleType:
    return importlib.import_module(f"tests.integration.{name}")


def test_every_api_operation_has_a_role_bound_scenario() -> None:
    spec = build_app("postgresql+psycopg://u:Passw0rd-long-enough-1@localhost/x_test").openapi()
    operations = {(m.upper(), path) for path, item in spec["paths"].items() for m in item}

    assert operations == set(api_scenarios.SCENARIOS)  # none missing, none left over
    for operation, name in api_scenarios.SCENARIOS.items():
        assert callable(getattr(api_scenarios, name, None)), (operation, name)


def test_every_cli_subcommand_has_a_role_bound_scenario() -> None:
    parser = build_parser()
    action = next(a for a in parser._actions if getattr(a, "choices", None))  # noqa: SLF001
    assert action.choices is not None
    commands = set(action.choices)

    assert commands == set(CLI_SCENARIOS)
    assert set(DATABASE_COMMANDS) <= commands
    for command, (file, name) in CLI_SCENARIOS.items():
        assert callable(getattr(module(file), name, None)), (command, file, name)


def test_every_public_method_of_the_worker_repository_has_a_role_bound_scenario() -> None:
    public = {
        name
        for name, member in inspect.getmembers(IngestionJobRepository, inspect.isfunction)
        if not name.startswith("_")
    }

    assert public == set(WORKER_SCENARIOS)  # a new method cannot ship without a scenario
    scenarios = module("test_db_roles_paths")
    source = inspect.getsource(scenarios)
    for path, name in WORKER_SCENARIOS.items():
        assert callable(getattr(scenarios, name, None)), path
        assert f"repo.{path}(" in source or f"Repository(session).{path}(" in source, path


def test_every_route_is_really_called_by_the_scenarios() -> None:
    """The module that holds the scenarios issues a request for each (method, path)."""
    source = inspect.getsource(api_scenarios)
    helpers = {  # requests made through a helper of the module
        ("POST", "/api/v1/auth/login"): "login_token(client",
        ("POST", "/api/v1/subjects/{subject_id}/documents"): "upload(client",
        # a body on DELETE: the test client's `delete` cannot carry one, `request` can
        ("DELETE", "/api/v1/users/me"): '"DELETE", f"{API}/users/me", json=',
    }
    for method, path in api_scenarios.SCENARIOS:
        if path in ACCOUNT_SECURITY_CALLS:  # their scenarios live with the account-security ones
            assert ACCOUNT_SECURITY_CALLS[path] in inspect.getsource(account_security), path
            continue
        if (method, path) in helpers:
            assert helpers[(method, path)] in source, (method, path)
            continue
        parts = path.removeprefix("/api/v1").split("/")
        template = "/".join(
            r"\{[^}]+\}" if part.startswith("{") else re.escape(part) for part in parts
        )
        pattern = rf'client\.{method.lower()}\(\s*f"\{{API\}}{template}"'
        assert re.search(pattern, source), (method, path, pattern)
