"""Migration 0010: the two withdrawal columns (change `personal-data-erasure`, B2).

Built from scratch on the guarded test database; fictitious rows only. The downgrade only drops the
columns: a withdrawn user has no accepted version, so no earlier code can count them as consenting.
"""

from alembic import command
from sqlalchemy import text

from tests.db_support import alembic_config, drop_everything, guarded_engine
from tests.sql_support import insert_user, run, scalar

COLUMNS = (
    "SELECT column_name, data_type, is_nullable, character_maximum_length, column_default "
    "FROM information_schema.columns WHERE table_name = 'users' "
    "AND column_name LIKE 'consent_withdrawn%' ORDER BY column_name"
)


def withdrawal_columns(url: str) -> list[tuple[object, ...]]:
    with guarded_engine(url) as engine, engine.connect() as conn:
        return [tuple(row) for row in conn.execute(text(COLUMNS))]


def test_upgrade_adds_two_nullable_columns_and_downgrade_drops_only_them(
    test_db_url: str,
) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0009")
    user = insert_user(test_db_url, "ana-migration@example.com")
    run(
        test_db_url,
        "UPDATE users SET consent_version = '2026-10-v1', consent_accepted_at = now() "
        "WHERE id = :id",
        id=user,
    )
    assert withdrawal_columns(test_db_url) == []

    command.upgrade(config, "0010")

    assert withdrawal_columns(test_db_url) == [
        ("consent_withdrawn_at", "timestamp with time zone", "YES", None, None),
        ("consent_withdrawn_version", "character varying", "YES", 20, None),
    ]
    # existing rows are untouched
    assert scalar(test_db_url, "SELECT consent_version FROM users") == "2026-10-v1"

    # a withdrawn user, then back to the previous schema
    run(
        test_db_url,
        "UPDATE users SET consent_withdrawn_version = consent_version, consent_version = NULL, "
        "consent_withdrawn_at = now() WHERE id = :id",
        id=user,
    )
    command.downgrade(config, "0009")

    assert withdrawal_columns(test_db_url) == []
    assert scalar(test_db_url, "SELECT consent_version FROM users") is None  # still refused
    assert scalar(test_db_url, "SELECT consent_accepted_at IS NOT NULL FROM users") is True

    command.upgrade(config, "head")
    assert len(withdrawal_columns(test_db_url)) == 2  # re-upgrade leaves the database migrated
