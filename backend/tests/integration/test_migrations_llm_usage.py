"""Migration 0012: `llm_usage_events` (change `llm-usage-metering`). Fictitious rows only."""

import uuid

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy.exc import IntegrityError

from app.core.database import Base
from tests.db_support import alembic_config, drop_everything, guarded_engine
from tests.sql_support import run, scalar

TABLE = "llm_usage_events"


def exists(url: str) -> bool:
    return bool(scalar(url, f"SELECT to_regclass('public.{TABLE}') IS NOT NULL"))


def test_upgrade_creates_the_table_downgrade_drops_it_and_the_models_agree(
    test_db_url: str,
) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0011")
    assert not exists(test_db_url)

    command.upgrade(config, "head")
    assert exists(test_db_url)
    with guarded_engine(test_db_url) as engine, engine.connect() as conn:
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []

    command.downgrade(config, "0011")
    assert not exists(test_db_url)
    command.upgrade(config, "head")


def insert(url: str, **changes: object) -> None:
    values: dict[str, object] = {
        "id": uuid.uuid4(),
        "model": "m",
        "backend": "gemini",
        "outcome": "success",
        "latency_ms": 5,
        "attempts": 1,
        "input_tokens": 1,
    }
    values.update(changes)
    columns = ", ".join(values)
    params = ", ".join(f":{name}" for name in values)
    statement = f"INSERT INTO {TABLE} (occurred_at, {columns}) VALUES (now(), {params})"  # noqa: S608
    run(url, statement, **values)


@pytest.mark.parametrize(
    "changes",
    [
        {"outcome": "other"},
        {"backend": "other"},
        {"latency_ms": -1},
        {"attempts": -1},
        {"input_tokens": -1},
    ],
)
def test_the_database_refuses_values_outside_the_closed_sets(
    clean_db: str, changes: dict[str, object]
) -> None:
    insert(clean_db)
    with pytest.raises(IntegrityError):
        insert(clean_db, **changes)


def test_the_table_has_no_reference_to_a_person_or_to_content(clean_db: str) -> None:
    names = scalar(
        clean_db,
        "SELECT string_agg(column_name, ',' ORDER BY column_name) "
        "FROM information_schema.columns WHERE table_name = 'llm_usage_events'",
    )
    assert str(names).split(",") == [
        "attempts",
        "backend",
        "cached_tokens",
        "http_status",
        "id",
        "input_tokens",
        "latency_ms",
        "model",
        "occurred_at",
        "outcome",
        "output_tokens",
        "purpose",  # change `practice-question-bank`: `chat` or `practice`
        "reasoning_tokens",
    ]
    assert not scalar(
        clean_db,
        "SELECT count(*) FROM pg_constraint WHERE contype = 'f' "
        "AND conrelid = 'public.llm_usage_events'::regclass",
    )
