"""The eligibility table under the real database roles (change `activity-student-eligibility`,
tasks 2.3 and 2.4). Disposable cluster only, fictitious rows.

The application role reads it and writes nothing; the command-line role inserts the student id
(never the time) and deletes; the worker has nothing. The audit trigger records each change of the
command-line role with the account id and the kind of operation, and nothing else.
"""

from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest

from tests.db_admin_support import Cluster
from tests.db_admin_support import cluster as cluster  # noqa: F401  (fixture)
from tests.db_admin_support import scratch_database as scratch_database  # noqa: F401  (fixture)
from tests.db_roles_support import STUDENT, TEACHER, as_role, sqlstate_of
from tests.db_roles_support import own_database as own_database
from tests.integration.test_db_roles_teacher import run_cli

REFUSED = "42501"
TABLE = "student_metrics_eligibility"
AUDIT = (
    "SELECT db_role, operation, account_id::text, account_role, changed_columns, row_count "
    "FROM operator_audit_events ORDER BY occurred_at, operation"
)


def rows(cluster: Cluster, database: str, sql: str) -> list[tuple[Any, ...]]:
    with cluster.admin_connection(database) as conn:
        return [tuple(row) for row in conn.execute(sql).fetchall()]


def clear(cluster: Cluster, database: str) -> None:
    with cluster.admin_connection(database) as conn:
        conn.execute(f"DELETE FROM {TABLE}")  # noqa: S608
        conn.execute("DELETE FROM operator_audit_events")


def test_the_application_role_reads_and_never_writes_the_table(
    cluster: Cluster, own_database: str
) -> None:
    clear(cluster, own_database)
    with as_role(cluster, "app", own_database) as conn:
        assert sqlstate_of(conn, f"SELECT student_id, approved_at FROM {TABLE}") is None  # noqa: S608
        for sql in (
            f"INSERT INTO {TABLE} (student_id) VALUES ('{STUDENT}')",
            f"UPDATE {TABLE} SET approved_at = now()",
            f"DELETE FROM {TABLE}",
            f"TRUNCATE {TABLE}",
        ):
            assert sqlstate_of(conn, sql) == REFUSED, sql

    assert rows(cluster, own_database, f"SELECT count(*) FROM {TABLE}") == [(0,)]  # noqa: S608


def test_the_worker_has_nothing_on_the_table(cluster: Cluster, own_database: str) -> None:
    with as_role(cluster, "worker", own_database) as conn:
        for sql in (f"SELECT 1 FROM {TABLE}", f"DELETE FROM {TABLE}"):  # noqa: S608
            assert sqlstate_of(conn, sql) == REFUSED, sql


def test_the_operator_role_inserts_the_id_and_deletes_and_nothing_else(
    cluster: Cluster, own_database: str
) -> None:
    clear(cluster, own_database)
    with as_role(cluster, "cli", own_database) as conn:
        assert sqlstate_of(conn, f"INSERT INTO {TABLE} (student_id) VALUES ('{STUDENT}')") is None
        # The time is the database's: it cannot be given, not even to backdate an approval.
        assert (
            sqlstate_of(
                conn,
                f"INSERT INTO {TABLE} (student_id, approved_at) VALUES ('{TEACHER}', '2000-01-01')",
            )
            == REFUSED
        )
        assert sqlstate_of(conn, f"UPDATE {TABLE} SET approved_at = '2000-01-01'") == REFUSED
        assert sqlstate_of(conn, f"TRUNCATE {TABLE}") == REFUSED
        assert sqlstate_of(conn, f"DELETE FROM {TABLE}") is None


def test_the_command_line_role_still_cannot_change_a_student_account(
    cluster: Cluster, own_database: str
) -> None:
    """The guard of `users` is intact: the eligibility is a table of its own."""
    with as_role(cluster, "cli", own_database) as conn:
        for sql in (
            f"UPDATE users SET disabled_at = now() WHERE id = '{STUDENT}'",
            f"UPDATE users SET password_hash = 'x' WHERE id = '{STUDENT}'",
        ):
            assert sqlstate_of(conn, sql) == REFUSED, sql


def test_each_change_of_the_operator_role_is_recorded_without_an_email(
    cluster: Cluster, own_database: str
) -> None:
    clear(cluster, own_database)
    with as_role(cluster, "cli", own_database) as conn:
        conn.execute(f"INSERT INTO {TABLE} (student_id) VALUES ('{STUDENT}')")  # noqa: S608
        conn.execute(f"DELETE FROM {TABLE}")  # noqa: S608

    cli = cluster.names.cli
    assert rows(cluster, own_database, AUDIT) == [
        (cli, "eligibility_add", STUDENT, "student", None, None),
        (cli, "eligibility_del", STUDENT, "student", None, None),
    ]
    text = str(rows(cluster, own_database, "SELECT e::text FROM operator_audit_events e"))
    assert "@example.com" not in text


def test_the_commands_write_one_audit_row_per_change_and_none_for_a_repeat(
    cluster: Cluster, own_database: str
) -> None:
    clear(cluster, own_database)

    assert run_cli(cluster, own_database, ["approve-student", "--email", "s@example.com"])[0] == 0
    assert run_cli(cluster, own_database, ["approve-student", "--email", "s@example.com"])[0] == 0
    assert run_cli(cluster, own_database, ["revoke-student", "--email", "s@example.com"])[0] == 0
    assert run_cli(cluster, own_database, ["revoke-student", "--email", "s@example.com"])[0] == 0

    assert [r[1] for r in rows(cluster, own_database, AUDIT)] == [
        "eligibility_add",
        "eligibility_del",
    ]
    assert run_cli(cluster, own_database, ["approve-student", "--email", "t@example.com"])[0] == 1
    assert len(rows(cluster, own_database, AUDIT)) == 2


def test_a_cascade_from_an_account_deletion_leaves_no_audit_row_and_no_eligibility(
    cluster: Cluster, own_database: str
) -> None:
    clear(cluster, own_database)
    with cluster.admin_connection(own_database) as conn:
        conn.execute(f"INSERT INTO {TABLE} (student_id) VALUES ('{STUDENT}')")  # noqa: S608
    with as_role(cluster, "app", own_database) as conn:
        assert sqlstate_of(conn, f"DELETE FROM users WHERE id = '{STUDENT}'") is None

    assert rows(cluster, own_database, f"SELECT count(*) FROM {TABLE}") == [(0,)]  # noqa: S608
    assert rows(cluster, own_database, AUDIT) == []
    with cluster.admin_connection(own_database) as conn:  # restore the seed for later tests
        conn.execute(
            f"INSERT INTO users (id, name, email, password_hash, role) "
            f"VALUES ('{STUDENT}', 'S', 's@example.com', 'x', 'student')"
        )


@pytest.mark.parametrize("role", ["app", "worker", "cli"])
def test_the_audit_trigger_of_the_table_cannot_be_removed_by_a_runtime_role(
    cluster: Cluster, own_database: str, role: str
) -> None:
    with as_role(cluster, role, own_database) as conn:
        for sql in (
            f"ALTER TABLE {TABLE} DISABLE TRIGGER ALL",
            f"DROP TRIGGER operator_audit_eligibility ON {TABLE}",
            "DROP FUNCTION operator_audit_eligibility() CASCADE",
        ):
            assert sqlstate_of(conn, sql) == REFUSED, sql


def test_concurrent_approvals_and_revocations_leave_one_audit_row_per_change(
    cluster: Cluster, own_database: str
) -> None:
    """Finding F-4 of the independent review, a smoke test under the real roles (raw statements,
    not the command code path, which the tests above run): the commands of several
    operators racing on one student leave at most one row, and the audit holds exactly the changes
    that were made (the additions minus the removals are the rows that remain)."""
    clear(cluster, own_database)

    def approve() -> None:
        with as_role(cluster, "cli", own_database) as conn:
            for _ in range(150):
                conn.execute(
                    f"INSERT INTO {TABLE} (student_id) VALUES ('{STUDENT}') "  # noqa: S608
                    "ON CONFLICT DO NOTHING"
                )

    def revoke() -> None:
        with as_role(cluster, "cli", own_database) as conn:
            for _ in range(150):
                conn.execute(f"DELETE FROM {TABLE} WHERE student_id = '{STUDENT}'")  # noqa: S608

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(job) for job in (approve, revoke)]
        for future in futures:
            future.result(timeout=120)  # an unhandled error of any command would raise here

    [(remaining,)] = rows(cluster, own_database, f"SELECT count(*) FROM {TABLE}")  # noqa: S608
    [(added,)] = rows(
        cluster,
        own_database,
        "SELECT count(*) FROM operator_audit_events WHERE operation = 'eligibility_add'",
    )
    [(removed,)] = rows(
        cluster,
        own_database,
        "SELECT count(*) FROM operator_audit_events WHERE operation = 'eligibility_del'",
    )
    assert remaining in (0, 1)
    assert added - removed == remaining
    text = str(rows(cluster, own_database, "SELECT e::text FROM operator_audit_events e"))
    assert "@" not in text
