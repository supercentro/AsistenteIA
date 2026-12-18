"""The row guard and the audit of the CLI role (change `operator-audit-and-cli-guard`, PR-2).

Everything runs under the real database roles, with direct statements: the threat of TD-100 is
somebody who holds the CLI credential and skips the commands. Disposable cluster only.
"""

import argparse
from collections.abc import Callable
from typing import Any

import pytest

from app.db_admin.audit import purge_audit
from app.db_admin.commands import run_database_command
from app.db_admin.errors import DbRefusedError
from app.db_admin.grants import apply_grants
from app.db_admin.migrate import downgrade, migrate
from tests.db_admin_support import Cluster
from tests.db_admin_support import cluster as cluster  # noqa: F401  (fixture)
from tests.db_admin_support import scratch_database as scratch_database  # noqa: F401  (fixture)
from tests.db_roles_support import STUDENT, TEACHER, as_role, sqlstate_of
from tests.db_roles_support import own_database as own_database
from tests.integration.test_db_roles_teacher import run_cli

ADMIN = "00000000-0000-0000-0000-000000000003"
REFUSED = "42501"
RECORDS = (
    "SELECT db_role, operation, account_id::text, account_role, changed_columns, row_count "
    "FROM operator_audit_events ORDER BY occurred_at, operation"
)


def add_admin(cluster: Cluster, database: str, *, generation: str = "NULL") -> None:
    with cluster.admin_connection(database) as conn:
        conn.execute(
            "INSERT INTO users (id, name, email, password_hash, role, token_version, "
            f"mfa_generation) VALUES ('{ADMIN}', 'Adm', 'adm@example.com', 'x', 'admin', 5, "
            f"{generation})"
        )


def query(cluster: Cluster, database: str, sql: str) -> list[tuple[Any, ...]]:
    with cluster.admin_connection(database) as conn:
        return [tuple(row) for row in conn.execute(sql).fetchall()]


def records(cluster: Cluster, database: str) -> list[tuple[Any, ...]]:
    return query(cluster, database, RECORDS)


def usage_rows(cluster: Cluster, database: str, count: int) -> None:
    with cluster.admin_connection(database) as conn:
        for _ in range(count):
            conn.execute(
                "INSERT INTO llm_usage_events (id, occurred_at, model, backend, outcome, "
                "latency_ms) VALUES (gen_random_uuid(), now(), 'm', 'fake', 'success', 1)"
            )


# --- the row guard -------------------------------------------------------------------------


@pytest.mark.parametrize("account", [TEACHER, STUDENT])
@pytest.mark.parametrize(
    "change",
    [
        "password_hash = 'taken'",
        "password_hash = password_hash",
        "token_version = token_version + 1",
        "disabled_at = now()",
        "mfa_generation = 1",
        "mfa_failed_count = 0",
        "mfa_locked_until = NULL",
    ],
)
def test_the_cli_role_cannot_touch_an_account_that_is_not_an_administrator(
    cluster: Cluster, own_database: str, account: str, change: str
) -> None:
    before = query(cluster, own_database, "SELECT * FROM users ORDER BY id")

    with as_role(cluster, "cli", own_database) as conn:
        assert sqlstate_of(conn, f"UPDATE users SET {change} WHERE id = '{account}'") == REFUSED

    assert query(cluster, own_database, "SELECT * FROM users ORDER BY id") == before
    assert records(cluster, own_database) == []


def test_a_statement_over_every_row_changes_nothing(cluster: Cluster, own_database: str) -> None:
    add_admin(cluster, own_database)
    before = query(cluster, own_database, "SELECT * FROM users ORDER BY id")

    with as_role(cluster, "cli", own_database) as conn:
        assert sqlstate_of(conn, "UPDATE users SET password_hash = 'taken'") == REFUSED

    assert query(cluster, own_database, "SELECT * FROM users ORDER BY id") == before
    assert records(cluster, own_database) == []


@pytest.mark.parametrize(
    ("generation", "change"),
    [
        ("NULL", "token_version = 4"),
        ("NULL", "token_version = 0"),
        ("3", "mfa_generation = NULL"),
        ("3", "mfa_generation = 2"),
        ("3", "mfa_generation = 5"),
        ("3", "mfa_generation = -2"),
        ("-3", "mfa_generation = 3"),
        ("-3", "mfa_generation = NULL"),
        ("NULL", "mfa_generation = 7"),
        ("NULL", "mfa_generation = -1"),
    ],
)
def test_revocation_and_the_second_factor_never_go_back(
    cluster: Cluster, own_database: str, generation: str, change: str
) -> None:
    add_admin(cluster, own_database, generation=generation)

    with as_role(cluster, "cli", own_database) as conn:
        assert sqlstate_of(conn, f"UPDATE users SET {change} WHERE id = '{ADMIN}'") == REFUSED


@pytest.mark.parametrize(
    ("generation", "change"),
    [
        ("NULL", "token_version = token_version + 1"),
        ("NULL", "mfa_generation = 1"),
        ("3", "mfa_generation = -3"),
        ("-3", "mfa_generation = 4"),
        ("3", "mfa_generation = 4"),
        ("3", "mfa_generation = 3"),
        ("NULL", "mfa_generation = NULL"),
        ("3", "disabled_at = now()"),
    ],
)
def test_what_the_commands_do_to_an_administrator_still_works(
    cluster: Cluster, own_database: str, generation: str, change: str
) -> None:
    add_admin(cluster, own_database, generation=generation)

    with as_role(cluster, "cli", own_database) as conn:
        assert sqlstate_of(conn, f"UPDATE users SET {change} WHERE id = '{ADMIN}'") is None


def test_the_other_roles_are_not_guarded_nor_recorded(cluster: Cluster, own_database: str) -> None:
    with as_role(cluster, "app", own_database) as conn:
        for sql in (
            f"UPDATE users SET token_version = token_version + 1 WHERE id = '{STUDENT}'",
            f"UPDATE users SET consent_version = 'v1' WHERE id = '{STUDENT}'",
        ):
            assert sqlstate_of(conn, sql) is None
    with cluster.admin_connection(own_database) as conn:
        conn.execute(f"UPDATE users SET name = 'n' WHERE id = '{TEACHER}'")

    assert records(cluster, own_database) == []


# --- the audit -----------------------------------------------------------------------------


def test_a_direct_update_is_recorded_with_column_names_only(
    cluster: Cluster, own_database: str
) -> None:
    add_admin(cluster, own_database)

    with as_role(cluster, "cli", own_database) as conn:
        conn.execute(
            "UPDATE users SET password_hash = 'new-hash', token_version = token_version + 1 "
            f"WHERE id = '{ADMIN}'"
        )
        conn.execute(f"UPDATE users SET password_hash = password_hash WHERE id = '{ADMIN}'")

    cli = cluster.names.cli
    assert records(cluster, own_database) == [
        (cli, "update", ADMIN, None, ["password_hash", "token_version"], None),
        (cli, "update", ADMIN, None, [], None),
    ]


def test_a_write_that_is_rolled_back_leaves_no_record(cluster: Cluster, own_database: str) -> None:
    add_admin(cluster, own_database)

    with as_role(cluster, "cli", own_database) as conn:
        conn.execute("BEGIN")
        conn.execute(f"UPDATE users SET disabled_at = now() WHERE id = '{ADMIN}'")
        conn.execute("ROLLBACK")

    assert records(cluster, own_database) == []


def test_the_commands_are_recorded_without_personal_data_or_secrets(
    cluster: Cluster, own_database: str
) -> None:
    for command in ("create-admin", "create-teacher"):
        args = [command, "--email", f"{command}@example.com", "--name", "Very Personal Name"]
        assert run_cli(cluster, own_database, args)[0] == 0
    code, _, err = run_cli(
        cluster, own_database, ["admin-disable", "--email", "create-admin@example.com"]
    )
    assert code == 0, err

    stored = records(cluster, own_database)
    assert [(r[1], r[3]) for r in stored] == [
        ("insert", "admin"),
        ("insert", "teacher"),
        ("update", None),
    ]
    assert stored[2][4] == ["disabled_at", "token_version"]
    text = str(query(cluster, own_database, "SELECT e::text FROM operator_audit_events e"))
    for secret in ("@example.com", "Very Personal Name", "$argon2"):
        assert secret not in text


def test_every_purge_of_usage_records_is_recorded_with_its_count(
    cluster: Cluster, own_database: str
) -> None:
    usage_rows(cluster, own_database, 3)

    with as_role(cluster, "cli", own_database) as conn:
        conn.execute("DELETE FROM llm_usage_events")

    assert records(cluster, own_database) == [
        (cluster.names.cli, "purge_usage", None, None, None, 3)
    ]


@pytest.mark.parametrize("role", ["app", "worker", "cli"])
def test_the_audit_is_closed_to_the_runtime_roles(
    cluster: Cluster, own_database: str, role: str
) -> None:
    add_admin(cluster, own_database)
    with as_role(cluster, "cli", own_database) as conn:
        conn.execute(f"UPDATE users SET disabled_at = now() WHERE id = '{ADMIN}'")
    before = records(cluster, own_database)
    attempts = [
        "SELECT * FROM operator_audit_events",
        "INSERT INTO operator_audit_events (db_role, operation) VALUES ('x', 'update')",
        "UPDATE operator_audit_events SET db_role = 'x'",
        "DELETE FROM operator_audit_events",
        "TRUNCATE operator_audit_events",
        "DROP TABLE operator_audit_events",
        "ALTER TABLE users DISABLE TRIGGER ALL",
        "ALTER TABLE users DISABLE TRIGGER operator_audit_users",
        "DROP TRIGGER operator_guard_users ON users",
        "DROP FUNCTION operator_guard_users() CASCADE",
        "CREATE OR REPLACE FUNCTION public.operator_audit_users() RETURNS trigger "
        "LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END'",
        "SET session_replication_role = replica",
    ]

    with as_role(cluster, role, own_database) as conn:
        for sql in attempts:
            assert sqlstate_of(conn, sql) == REFUSED, sql

    assert records(cluster, own_database) == before and len(before) == 1


# --- expiry --------------------------------------------------------------------------------


def aged(cluster: Cluster, database: str, *days: int) -> None:
    with cluster.admin_connection(database) as conn:
        for age in days:
            conn.execute(
                "INSERT INTO operator_audit_events (occurred_at, db_role, operation, row_count) "
                f"VALUES (now() - interval '{age} days', 'old', 'purge_usage', {age})"
            )


def test_only_expired_records_are_purged(cluster: Cluster, own_database: str) -> None:
    aged(cluster, own_database, 1, 364, 366, 500)

    deleted = purge_audit(cluster.migrator_url(own_database), names=cluster.names)

    assert deleted == 2
    rows = query(
        cluster,
        own_database,
        "SELECT db_role, operation, row_count FROM operator_audit_events ORDER BY row_count",
    )
    assert rows == [
        ("old", "purge_usage", 1),
        (cluster.names.migrator, "purge_audit", 2),
        ("old", "purge_usage", 364),
    ]


@pytest.mark.parametrize("role", ["app", "worker", "cli"])
def test_a_runtime_role_cannot_purge(cluster: Cluster, own_database: str, role: str) -> None:
    aged(cluster, own_database, 500)

    with pytest.raises(DbRefusedError):
        purge_audit(cluster.role_url(role, own_database), names=cluster.names)

    assert len(records(cluster, own_database)) == 1


# --- installation --------------------------------------------------------------------------


def guard_objects(cluster: Cluster, database: str) -> list[tuple[Any, ...]]:
    return query(
        cluster,
        database,
        "SELECT tgname, tgenabled::text FROM pg_catalog.pg_trigger WHERE NOT tgisinternal "
        "UNION ALL SELECT proname, '' FROM pg_catalog.pg_proc "
        "WHERE pronamespace = 'public'::regnamespace AND proname LIKE 'operator%' ORDER BY 1, 2",
    )


def test_the_grants_install_the_guards_once_however_often_they_run(
    cluster: Cluster, own_database: str
) -> None:
    first = guard_objects(cluster, own_database)

    apply_grants(cluster.migrator_url(own_database), names=cluster.names)

    assert len(first) == 8 and guard_objects(cluster, own_database) == first


def test_downgrade_removes_the_guards_and_upgrade_brings_them_back(
    cluster: Cluster, scratch_database: Callable[[], str], own_database: str
) -> None:
    installed = guard_objects(cluster, own_database)

    downgrade(cluster.migrator_url(own_database), "0015", names=cluster.names)

    assert guard_objects(cluster, own_database) == []
    gone = query(cluster, own_database, "SELECT to_regclass('public.operator_audit_events')")
    assert gone == [(None,)]

    migrate(cluster.migrator_url(own_database), names=cluster.names)

    assert guard_objects(cluster, own_database) == installed


def test_a_record_carries_the_time_of_the_write_not_of_the_transaction(
    cluster: Cluster, own_database: str
) -> None:
    add_admin(cluster, own_database)

    with as_role(cluster, "cli", own_database) as conn:
        conn.execute("BEGIN")
        conn.execute("SELECT now()")
        conn.execute("SELECT pg_sleep(1.5)")
        conn.execute(f"UPDATE users SET disabled_at = now() WHERE id = '{ADMIN}'")
        conn.execute("COMMIT")

    late = query(
        cluster,
        own_database,
        "SELECT e.occurred_at - u.disabled_at > interval '1 second' FROM operator_audit_events e "
        "JOIN users u ON u.id = e.account_id",
    )
    assert late == [(True,)]


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO users (name, email, password_hash, role) VALUES "
        "('x', 't@example.com', 'taken', 'admin') "
        "ON CONFLICT (email) DO UPDATE SET password_hash = 'taken'",
        "MERGE INTO users u USING (SELECT 't@example.com' AS email) s ON u.email = s.email "
        "WHEN MATCHED THEN UPDATE SET password_hash = 'taken'",
    ],
)
def test_other_forms_of_update_are_guarded_too(
    cluster: Cluster, own_database: str, statement: str
) -> None:
    with as_role(cluster, "cli", own_database) as conn:
        assert sqlstate_of(conn, statement) == REFUSED

    assert records(cluster, own_database) == []


def test_the_purge_command_runs_from_its_settings(
    cluster: Cluster, own_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    aged(cluster, own_database, 400)
    monkeypatch.setattr("app.db_admin.commands.DEFAULT_NAMES", cluster.names)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", cluster.migrator_url(own_database))
    out: list[str] = []
    args = argparse.Namespace(command="db-audit-purge")

    assert run_database_command(args, out.append, out.append) == 0

    assert out == ["deleted 1 audit record(s) older than 365 days"]
