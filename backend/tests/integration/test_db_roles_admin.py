"""The administrator role under the real database roles (change `admin-role`).

Only the command-line role can give a role to an account; the application can neither create nor
promote an administrator, whatever its code does. The migration goes down and up keeping that.
"""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.core.database import create_db_engine
from app.db_admin.migrate import downgrade, migrate
from tests.db_admin_support import Cluster
from tests.db_admin_support import cluster as cluster  # noqa: F401  (fixture)
from tests.db_admin_support import scratch_database as scratch_database  # noqa: F401  (fixture)
from tests.db_roles_support import own_database as own_database
from tests.integration.test_db_roles_teacher import (
    PASSWORD,
    REGISTER,
    api_client,
    run_cli,
    stored_role,
)


def as_application(cluster: Cluster, database: str, sql: str) -> None:
    engine = create_db_engine(cluster.role_url("app", database))
    try:
        with engine.begin() as connection:
            connection.execute(text(sql))
    finally:
        engine.dispose()


def test_the_cli_role_creates_an_administrator_and_prints_no_secret(
    cluster: Cluster, own_database: str
) -> None:
    code, out, err = run_cli(
        cluster, own_database, ["create-admin", "--email", "new.admin@example.com"]
    )

    assert code == 0, err
    assert stored_role(cluster, own_database, "new.admin@example.com") == "admin"
    assert PASSWORD not in out + err and "$argon2" not in out + err


def test_the_application_role_cannot_create_or_promote_an_administrator(
    cluster: Cluster, own_database: str
) -> None:
    with api_client(cluster, own_database) as client:
        body = {
            "name": "S",
            "email": "new.student@example.com",
            "password": PASSWORD,
            "role": "admin",
        }
        assert client.post(REGISTER, json=body).status_code == 201
    assert stored_role(cluster, own_database, "new.student@example.com") == "student"

    for sql in (
        "INSERT INTO users (name, email, password_hash, role) "
        "VALUES ('x', 'new.other@example.com', 'h', 'admin')",
        "UPDATE users SET role = 'admin' WHERE email = 'new.student@example.com'",
    ):
        with pytest.raises(ProgrammingError):
            as_application(cluster, own_database, sql)


def test_the_migration_goes_down_and_up_keeping_the_privileges(
    cluster: Cluster, own_database: str
) -> None:
    url = cluster.migrator_url(own_database)
    downgrade(url, "0012", names=cluster.names)
    # Not through the API: the code of this release reads the columns of `0014`, which the
    # downgrade just dropped. The application role still inserts an account by its own grants.
    as_application(
        cluster,
        own_database,
        "INSERT INTO users (name, email, password_hash) "
        "VALUES ('S', 'new.student@example.com', 'x')",
    )
    # Before the grants are applied again: the rebuilt column kept its own.
    with pytest.raises(ProgrammingError):
        as_application(cluster, own_database, "UPDATE users SET role = 'teacher'")

    migrate(url, names=cluster.names)

    code, _, err = run_cli(
        cluster, own_database, ["create-admin", "--email", "new.admin@example.com"]
    )
    assert code == 0, err
    with pytest.raises(ProgrammingError):
        as_application(cluster, own_database, "UPDATE users SET role = 'admin'")
