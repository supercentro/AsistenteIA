"""Account-security columns under the real database roles (change `admin-security`, PR-1, AS-8).

The application role may only move the token version (logout); the CLI role may only change the
hash, the version and the disabled state; nobody but the migrator writes `role` or `email`; the
worker reads nothing of `users`. Built like production (bootstrap, migrator, grants).
"""

from tests.db_admin_support import Cluster
from tests.db_admin_support import cluster as cluster  # noqa: F401  (fixture)
from tests.db_admin_support import scratch_database as scratch_database  # noqa: F401  (fixture)
from tests.db_roles_support import as_role, sqlstate_of
from tests.db_roles_support import own_database as own_database
from tests.integration.test_db_roles_teacher import PASSWORD, REGISTER, api_client, run_cli

LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/users/me"
EMAIL = "ana.security@example.com"


def test_the_application_role_signs_out_with_its_one_column(
    cluster: Cluster, own_database: str
) -> None:
    with api_client(cluster, own_database) as client:
        body = {"name": "Ana", "email": EMAIL, "password": PASSWORD}
        assert client.post(REGISTER, json=body).status_code == 201
        token = client.post(LOGIN, json={"email": EMAIL, "password": PASSWORD}).json()[
            "access_token"
        ]
        headers = {"Authorization": f"Bearer {token}"}

        assert client.post(LOGOUT, headers=headers).status_code == 204
        assert client.get(ME, headers=headers).status_code == 401
    with cluster.admin_connection(own_database) as conn:
        row = conn.execute("SELECT token_version FROM users WHERE email = %s", (EMAIL,)).fetchone()
    assert row is not None and row[0] == 1


def test_the_application_role_cannot_write_what_it_must_not(
    cluster: Cluster, own_database: str
) -> None:
    refused = [
        "UPDATE users SET disabled_at = now()",
        "UPDATE users SET disabled_at = NULL",
        "UPDATE users SET role = 'admin'",
        "UPDATE users SET email = 'x@example.com'",
        "UPDATE users SET password_hash = 'x'",
    ]
    with as_role(cluster, "app", own_database) as conn:
        for sql in refused:
            assert sqlstate_of(conn, sql) == "42501", sql
        assert sqlstate_of(conn, "UPDATE users SET token_version = token_version + 1") is None
        assert sqlstate_of(conn, "SELECT token_version, disabled_at FROM users") is None


def test_the_cli_role_writes_only_the_hash_the_version_and_the_disabled_state(
    cluster: Cluster, own_database: str
) -> None:
    with as_role(cluster, "cli", own_database) as conn:
        for sql in (
            "UPDATE users SET role = 'admin'",
            "UPDATE users SET email = 'x@example.com'",
            "UPDATE users SET name = 'x'",
            "UPDATE users SET consent_version = 'x'",
            "DELETE FROM users",
        ):
            assert sqlstate_of(conn, sql) == "42501", sql
        for sql in (
            "UPDATE users SET password_hash = password_hash",
            "UPDATE users SET token_version = token_version + 1",
            "UPDATE users SET disabled_at = NULL",
        ):
            assert sqlstate_of(conn, sql) is None, sql


def test_the_worker_role_has_nothing_on_users(cluster: Cluster, own_database: str) -> None:
    with as_role(cluster, "worker", own_database) as conn:
        for sql in (
            "SELECT token_version FROM users",
            "SELECT disabled_at FROM users",
            "UPDATE users SET token_version = 1",
        ):
            assert sqlstate_of(conn, sql) == "42501", sql


def test_the_commands_work_end_to_end_under_the_cli_role(
    cluster: Cluster, own_database: str
) -> None:
    assert run_cli(cluster, own_database, ["create-admin", "--email", "boss@example.com"])[0] == 0
    for command in ("admin-revoke-sessions", "admin-disable", "admin-enable"):
        code, out, err = run_cli(cluster, own_database, [command, "--email", "boss@example.com"])
        assert code == 0, (command, err)
        assert PASSWORD not in out + err and "$argon2" not in out + err
    code, out, err = run_cli(
        cluster,
        own_database,
        ["admin-reset-password", "--email", "boss@example.com", "--password-stdin"],
        stdin="a-brand-new-password-3\n",
    )
    assert code == 0, err
    with cluster.admin_connection(own_database) as conn:
        row = conn.execute(
            "SELECT token_version, disabled_at IS NULL FROM users WHERE email = %s",
            ("boss@example.com",),
        ).fetchone()
    assert row is not None and tuple(row) == (3, True)
