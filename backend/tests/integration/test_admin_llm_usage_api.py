"""`GET /admin/llm-usage` on a real database, fictitious rows (change `llm-usage-dashboard`)."""

import logging
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.database import create_db_engine, create_session_factory
from app.models.llm_usage import LLMUsageEvent
from app.models.user import UserRole
from tests.integration.helpers import MakeUser, bearer, build_app, login_token

URL = "/api/v1/admin/llm-usage"
PRICES = '{"m1": {"input_per_million": 2, "output_per_million": 4}}'


def insert(url: str, days_ago: int = 0, model: str = "m1", **changes: Any) -> None:
    moment = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    values: dict[str, Any] = {
        "id": uuid.uuid4(),
        "occurred_at": moment - timedelta(days=days_ago),
        "model": model,
        "backend": "gemini",
        "outcome": "success",
        "http_status": None,
        "attempts": 2,
        "latency_ms": 40,
        "input_tokens": 1000,
        "output_tokens": 500,
    }
    values.update(changes)
    engine = create_db_engine(url)
    try:
        with create_session_factory(engine)() as session:
            session.add(LLMUsageEvent(**values))
            session.commit()
    finally:
        engine.dispose()


@pytest.fixture
def api(clean_db: str) -> Iterator[TestClient]:
    app = build_app(
        clean_db,
        llm_usage_dashboard_enabled=True,
        llm_usage_prices=PRICES,
        llm_usage_daily_attempts_limit=1,
        llm_usage_metering_enabled=True,
    )
    with TestClient(app) as client:
        yield client


def token(client: TestClient, make_user: MakeUser, role: UserRole) -> str:
    return login_token(client, make_user(f"{role.value}@example.com", role).email)


def test_an_administrator_reads_the_aggregates(
    api: TestClient, make_user: MakeUser, clean_db: str, caplog: pytest.LogCaptureFixture
) -> None:
    insert(clean_db)
    insert(clean_db, outcome="timeout", input_tokens=None, output_tokens=None)
    insert(clean_db, days_ago=1, model="m2")
    admin = token(api, make_user, UserRole.ADMIN)

    with caplog.at_level(logging.DEBUG):
        response = api.get(URL, headers=bearer(admin))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["totals"]["calls"] == 3 and body["totals"]["retries"] == 3
    assert body["totals"]["calls_without_cost"] == 2
    assert body["models"] == ["m1", "m2"]
    assert body["recording"] is True
    assert body["budget"]["daily_status"] == "passed"
    assert body["budget"]["monthly_status"] == "not_configured"
    assert "admin@example.com" not in response.text + caplog.text
    filtered = api.get(URL, params={"model": "m2"}, headers=bearer(admin)).json()
    assert [row["model"] for row in filtered["rows"]] == ["m2"]


def test_with_metering_off_the_answer_says_so_and_no_limit_reads_as_within(
    make_user: MakeUser, clean_db: str
) -> None:
    app = build_app(clean_db, llm_usage_dashboard_enabled=True, llm_usage_daily_attempts_limit=9)
    with TestClient(app) as client:
        admin = token(client, make_user, UserRole.ADMIN)
        body = client.get(URL, headers=bearer(admin)).json()

    assert body["recording"] is False
    assert body["budget"]["daily_status"] == "cannot_be_checked"


@pytest.mark.parametrize("role", [UserRole.STUDENT, UserRole.TEACHER])
@pytest.mark.parametrize("enabled", [False, True])
def test_other_roles_are_refused_with_the_capability_on_or_off(
    make_user: MakeUser, clean_db: str, role: UserRole, enabled: bool
) -> None:
    insert(clean_db)
    with TestClient(build_app(clean_db, llm_usage_dashboard_enabled=enabled)) as client:
        headers = bearer(token(client, make_user, role))
        for params in ({}, {"from": "not-a-date"}):
            response = client.get(URL, params=params, headers=headers)
            assert response.status_code == 403 and response.json()["code"] == "FORBIDDEN"


def test_without_a_session_401_and_off_404(make_user: MakeUser, clean_db: str) -> None:
    with TestClient(build_app(clean_db)) as client:
        assert client.get(URL).status_code == 401
        admin = token(client, make_user, UserRole.ADMIN)
        assert client.get(URL, headers=bearer(admin)).status_code == 404


@pytest.mark.parametrize(
    "params",
    [
        {"from": "not-a-date"},
        {"from": "2020-01-01"},
        {"to": "9999-12-31"},
        {"to": "0001-01-01"},
        {"model": ""},
        {"model": "x" * 101},
        {"model": "a\x00b"},
        {"model": "a\nb"},
    ],
)
def test_invalid_filters_answer_422(
    api: TestClient, make_user: MakeUser, params: dict[str, str]
) -> None:
    admin = token(api, make_user, UserRole.ADMIN)

    assert api.get(URL, params=params, headers=bearer(admin)).status_code == 422


def test_a_hostile_model_name_is_only_a_filter(
    api: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    insert(clean_db)
    admin = token(api, make_user, UserRole.ADMIN)

    response = api.get(
        URL, params={"model": "m1'; DROP TABLE llm_usage_events; --"}, headers=bearer(admin)
    )

    assert response.status_code == 200 and response.json()["rows"] == []
    assert api.get(URL, headers=bearer(admin)).json()["totals"]["calls"] == 1
