"""Migration 0014: `users.token_version` and `users.disabled_at` (change `admin-security`, PR-1).

Built from scratch on the guarded test database; fictitious rows only. The privileges are not in
the migration: `db-migrate` applies the matrix afterwards (tests of the role-bound group).
"""

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from tests.db_support import alembic_config, drop_everything, guarded_engine
from tests.sql_support import insert_user, run, scalar

COLUMNS = (
    "SELECT column_name, data_type, is_nullable, column_default "
    "FROM information_schema.columns WHERE table_name = 'users' "
    "AND column_name IN ('token_version', 'disabled_at') ORDER BY column_name"
)


def security_columns(url: str) -> list[tuple[object, ...]]:
    with guarded_engine(url) as engine, engine.connect() as conn:
        return [tuple(row) for row in conn.execute(text(COLUMNS))]


def test_upgrade_adds_the_two_columns_and_downgrade_drops_only_them(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0013")
    user = insert_user(test_db_url, "ana-migration@example.com")
    assert security_columns(test_db_url) == []

    command.upgrade(config, "0014")

    assert security_columns(test_db_url) == [
        ("disabled_at", "timestamp with time zone", "YES", None),
        ("token_version", "bigint", "NO", "0"),
    ]
    # an existing account keeps working: version zero, not disabled
    assert scalar(test_db_url, "SELECT token_version FROM users") == 0
    assert scalar(test_db_url, "SELECT disabled_at IS NULL FROM users") is True

    run(
        test_db_url,
        "UPDATE users SET token_version = 5, disabled_at = now() WHERE id = :id",
        id=user,
    )
    command.downgrade(config, "0013")

    assert security_columns(test_db_url) == []
    assert scalar(test_db_url, "SELECT email FROM users") == "ana-migration@example.com"

    command.upgrade(config, "head")
    assert len(security_columns(test_db_url)) == 2  # the round trip leaves it migrated


def test_a_negative_version_is_refused_by_the_database(test_db_url: str) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")
    user = insert_user(test_db_url, "neg@example.com")

    with pytest.raises(IntegrityError):
        run(test_db_url, "UPDATE users SET token_version = -1 WHERE id = :id", id=user)


# --- 0015: the second factor (PR-2) --------------------------------------------------------

FACTOR_COLUMNS = (
    "SELECT column_name, data_type, is_nullable, column_default "
    "FROM information_schema.columns WHERE table_name = 'users' "
    "AND column_name LIKE 'mfa\\_%' ORDER BY column_name"
)


def factor_columns(url: str) -> list[tuple[object, ...]]:
    with guarded_engine(url) as engine, engine.connect() as conn:
        return [tuple(row) for row in conn.execute(text(FACTOR_COLUMNS))]


def test_0015_adds_the_four_factor_columns_and_the_downgrade_drops_only_them(
    test_db_url: str,
) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0014")
    user = insert_user(test_db_url, "ana-factor@example.com")
    run(test_db_url, "UPDATE users SET token_version = 3 WHERE id = :id", id=user)
    assert factor_columns(test_db_url) == []

    command.upgrade(config, "0015")

    assert factor_columns(test_db_url) == [
        ("mfa_failed_count", "integer", "NO", "0"),
        ("mfa_generation", "integer", "YES", None),
        ("mfa_last_step", "bigint", "YES", None),
        ("mfa_locked_until", "timestamp with time zone", "YES", None),
    ]
    # an existing account is not enrolled, not locked, and keeps what PR-1 gave it
    assert scalar(test_db_url, "SELECT mfa_generation IS NULL FROM users") is True
    assert scalar(test_db_url, "SELECT mfa_failed_count FROM users") == 0
    assert scalar(test_db_url, "SELECT token_version FROM users") == 3

    command.downgrade(config, "0014")

    assert factor_columns(test_db_url) == []
    assert scalar(test_db_url, "SELECT token_version FROM users") == 3
    assert len(security_columns(test_db_url)) == 2  # 0014 is untouched

    command.upgrade(config, "head")
    assert len(factor_columns(test_db_url)) == 4  # the round trip leaves it migrated


def test_a_negative_failure_count_is_refused_by_the_database(test_db_url: str) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")
    user = insert_user(test_db_url, "neg-count@example.com")

    with pytest.raises(IntegrityError):
        run(test_db_url, "UPDATE users SET mfa_failed_count = -1 WHERE id = :id", id=user)
