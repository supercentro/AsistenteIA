"""Migration 0013: the value `admin` in `user_role` (change `admin-role`)."""

import pytest
from alembic import command

from app.models.user import UserRole
from tests.db_support import alembic_config, drop_everything
from tests.integration.test_migrations_documents import columns, fetch_all
from tests.sql_support import insert_user, run

LABELS = "SELECT unnest(enum_range(NULL::user_role))::text"
ACCOUNTS = "SELECT id, email, role::text FROM users ORDER BY email"
TYPES = "SELECT typname::text FROM pg_type WHERE typname LIKE 'user_role%' AND typtype = 'e'"


def labels(url: str) -> list[str]:
    return [str(row[0]) for row in fetch_all(url, LABELS)]


def test_upgrade_adds_the_value_and_keeps_every_account(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0012")
    insert_user(test_db_url, "teacher@example.com", "teacher")
    insert_user(test_db_url, "student@example.com", "student")
    before = fetch_all(test_db_url, ACCOUNTS)

    command.upgrade(config, "0013")

    assert labels(test_db_url) == [role.value for role in UserRole]
    assert labels(test_db_url) == ["teacher", "student", "admin"]
    assert fetch_all(test_db_url, ACCOUNTS) == before
    insert_user(test_db_url, "admin@example.com", "admin")


def test_downgrade_restores_the_two_values_and_the_default(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0013")
    insert_user(test_db_url, "teacher@example.com", "teacher")
    insert_user(test_db_url, "student@example.com", "student")
    before = fetch_all(test_db_url, ACCOUNTS)

    command.downgrade(config, "0012")

    assert labels(test_db_url) == ["teacher", "student"]
    assert fetch_all(test_db_url, TYPES) == [("user_role",)]
    assert columns(test_db_url, "users")["role"][2] == "'student'::user_role"
    assert fetch_all(test_db_url, ACCOUNTS) == before
    run(
        test_db_url,
        "INSERT INTO users (name, email, password_hash) VALUES ('N', 'n@example.com', 'h')",
    )
    command.upgrade(config, "head")  # the round trip leaves the database migrated
    assert labels(test_db_url) == ["teacher", "student", "admin"]
    command.check(config)


def test_downgrade_is_refused_while_an_administrator_exists(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0013")
    insert_user(test_db_url, "admin@example.com", "admin")
    before = fetch_all(test_db_url, ACCOUNTS)

    with pytest.raises(RuntimeError, match="administrator accounts"):
        command.downgrade(config, "0012")

    assert fetch_all(test_db_url, "SELECT version_num FROM alembic_version") == [("0013",)]
    assert labels(test_db_url) == ["teacher", "student", "admin"]
    assert fetch_all(test_db_url, ACCOUNTS) == before
