"""`GET /admin/rag-quality/...` on the real application (change `ai-quality-dashboard`)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.models.user import UserRole
from tests.integration.helpers import (
    MakeUser,
    bearer,
    build_app,
    build_settings,
    login_token,
)
from tests.tokens import forge_token

BASE = "/api/v1/admin/rag-quality"
RAGAS, DEEPEVAL = "50d6ba84c3db1842", "b2b79dac2a9efc7b"
URLS = [
    f"{BASE}/runs",
    f"{BASE}/runs/{RAGAS}",
    f"{BASE}/comparison?baseline={RAGAS}&run={DEEPEVAL}",
]


def token(client: TestClient, make_user: MakeUser, role: UserRole) -> str:
    return login_token(client, make_user(f"{role.value}@example.com", role).email)


@pytest.fixture
def api(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, ai_quality_dashboard_enabled=True)) as client:
        yield client


def test_an_administrator_reads_the_stored_runs(api: TestClient, make_user: MakeUser) -> None:
    headers = bearer(token(api, make_user, UserRole.ADMIN))

    listing = api.get(f"{BASE}/runs", headers=headers).json()
    detail = api.get(f"{BASE}/runs/{DEEPEVAL}", headers=headers).json()
    comparison = api.get(URLS[2], headers=headers).json()

    assert [run["run_id"] for run in listing["runs"]] == [DEEPEVAL, RAGAS]
    assert listing["unreadable_count"] == 0
    assert [run["assessment"]["status"] for run in listing["runs"]] == ["reference"] * 2
    assert not any(run["assessment"]["calibrated"] for run in listing["runs"])
    assert detail["assessment"]["status"] == "reference"
    # The shipped references cover the golden set: nothing is absent.
    assert detail["assessment"]["absent_reasons"] == []
    assert detail["assessment"]["missing_cases"] == []
    assert len(detail["cases"]) == 32
    withheld = [c for c in detail["cases"] if c["abstention"]]
    assert len(withheld) == 4
    assert all(m["score"] is None for c in withheld for m in c["metrics"])
    assert "engine" in comparison["incompatible"] and comparison["changes"] == []


@pytest.mark.parametrize("url", URLS)
def test_without_a_session_401(api: TestClient, url: str) -> None:
    assert api.get(url).status_code == 401


@pytest.mark.parametrize("url", URLS)
@pytest.mark.parametrize("role", [UserRole.STUDENT, UserRole.TEACHER])
@pytest.mark.parametrize("enabled", [False, True])
def test_other_roles_are_refused_with_the_setting_on_or_off(
    make_user: MakeUser, clean_db: str, url: str, role: UserRole, enabled: bool
) -> None:
    with TestClient(build_app(clean_db, ai_quality_dashboard_enabled=enabled)) as client:
        response = client.get(url, headers=bearer(token(client, make_user, role)))

        assert response.status_code == 403 and response.json()["code"] == "FORBIDDEN"
        assert RAGAS not in response.text


def test_off_by_default_404(make_user: MakeUser, clean_db: str) -> None:
    with TestClient(build_app(clean_db)) as client:
        headers = bearer(token(client, make_user, UserRole.ADMIN))
        for url in URLS:
            assert client.get(url, headers=headers).status_code == 404


def test_an_administrator_token_without_the_second_factor_is_refused(
    api: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    admin = make_user("admin@example.com", UserRole.ADMIN)
    forged = forge_token(build_settings(clean_db), admin.id, amr=["pwd"])

    assert api.get(f"{BASE}/runs", headers=bearer(forged)).status_code == 401


@pytest.mark.parametrize(
    ("path", "status"),
    [
        ("/runs/0000000000000000", 404),
        ("/runs/not-an-id", 422),
        ("/runs/%00", 422),
        ("/runs/..%2F..%2Fetc", 404),
        ("/runs?engine=other", 422),
        (f"/comparison?baseline={RAGAS}", 422),
        (f"/comparison?baseline={RAGAS}&run={RAGAS}", 422),
        (f"/comparison?baseline={RAGAS}&run=0000000000000000", 404),
        (f"/comparison?baseline={RAGAS}&run=" + "a" * 5000, 422),
    ],
)
def test_bad_identifiers_and_filters(
    api: TestClient, make_user: MakeUser, path: str, status: int
) -> None:
    headers = bearer(token(api, make_user, UserRole.ADMIN))

    assert api.get(BASE + path, headers=headers).status_code == status


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_nothing_can_be_written(api: TestClient, make_user: MakeUser, method: str) -> None:
    headers = bearer(token(api, make_user, UserRole.ADMIN))

    assert getattr(api, method)(f"{BASE}/runs", headers=headers).status_code == 405
