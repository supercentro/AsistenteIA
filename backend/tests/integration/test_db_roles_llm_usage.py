"""`llm_usage_events` under the real roles (change `llm-usage-metering`, decision M6).

The application only inserts; the command-line role reads and purges; the worker has nothing.
"""

import io
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.cli import run
from app.core.config import CliSettings
from app.core.database import create_db_engine, create_session_factory
from app.core.security import PasswordService
from app.repositories.llm_usage_repository import LLMUsageRepository
from app.services.llm_usage import UsageRecord
from tests.db_admin_support import Cluster
from tests.db_admin_support import cluster as cluster  # noqa: F401  (fixture)
from tests.db_admin_support import scratch_database as scratch_database  # noqa: F401  (fixture)
from tests.db_roles_support import own_database as own_database


def record(age_days: int = 0) -> UsageRecord:
    moment = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    return UsageRecord(
        id=uuid.uuid4(),
        occurred_at=moment - timedelta(days=age_days),
        model="m1",
        backend="gemini",
        outcome="success",
        http_status=None,
        attempts=2,
        latency_ms=40,
        input_tokens=10,
        output_tokens=5,
        reasoning_tokens=None,
        cached_tokens=None,
    )


def add(cluster: Cluster, database: str, role: str, item: UsageRecord) -> None:
    engine = create_db_engine(cluster.role_url(role, database))
    try:
        with create_session_factory(engine)() as session:
            LLMUsageRepository(session).add(item)
            session.commit()
    finally:
        engine.dispose()


def statement(cluster: Cluster, database: str, role: str, sql: str) -> None:
    engine = create_db_engine(cluster.role_url(role, database))
    try:
        with engine.begin() as connection:
            connection.execute(text(sql))
    finally:
        engine.dispose()


def cli(
    cluster: Cluster, database: str, argv: list[str], limit: int | None = None
) -> tuple[int, str]:
    url = cluster.role_url("cli", database)
    engine = create_db_engine(url)
    out: list[str] = []
    try:
        code = run(
            argv,
            settings=CliSettings(
                cli_database_url=url, app_env="test", llm_usage_daily_attempts_limit=limit
            ),
            session_factory=create_session_factory(engine),
            passwords=PasswordService(),
            env={},
            stdin=io.StringIO(),
            prompt_password=lambda _: "",
            out=out.append,
            err=out.append,
        )
    finally:
        engine.dispose()
    return code, "\n".join(out)


def count(cluster: Cluster, database: str) -> int:
    with cluster.admin_connection(database) as conn:
        row = conn.execute("SELECT count(*) FROM llm_usage_events").fetchone()
    assert row is not None
    return int(row[0])


def test_the_application_inserts_and_can_do_nothing_else(
    cluster: Cluster, own_database: str
) -> None:
    add(cluster, own_database, "app", record())
    assert count(cluster, own_database) == 1
    for sql in (
        "SELECT id FROM llm_usage_events",
        "UPDATE llm_usage_events SET latency_ms = 0",
        "DELETE FROM llm_usage_events",
    ):
        with pytest.raises(ProgrammingError):
            statement(cluster, own_database, "app", sql)


def test_the_worker_has_no_access(cluster: Cluster, own_database: str) -> None:
    with pytest.raises(ProgrammingError):
        add(cluster, own_database, "worker", record())
    with pytest.raises(ProgrammingError):
        statement(cluster, own_database, "worker", "SELECT id FROM llm_usage_events")


def test_the_command_line_cannot_write_records(cluster: Cluster, own_database: str) -> None:
    with pytest.raises(ProgrammingError):
        add(cluster, own_database, "cli", record())


def test_the_cli_reports_the_usage_and_exits_non_zero_over_a_limit(
    cluster: Cluster, own_database: str
) -> None:
    add(cluster, own_database, "app", record())

    code, output = cli(cluster, own_database, ["llm-usage-report"])
    assert code == 0 and "m1" in output and "unknown" in output  # no price configured

    code, output = cli(cluster, own_database, ["llm-usage-report"], limit=1)
    assert code == 3 and "at least 2" in output


def test_the_cli_purges_only_what_is_older_than_the_retention(
    cluster: Cluster, own_database: str
) -> None:
    add(cluster, own_database, "app", record(age_days=91))
    add(cluster, own_database, "app", record(age_days=89))

    code, output = cli(cluster, own_database, ["llm-usage-purge"])

    assert code == 0 and "1" in output
    assert count(cluster, own_database) == 1
