"""The columns the code never sets on insert are fetched server values (change
`database-least-privilege`, 8A): the declared model, the mechanical inventory and the matrix agree.
"""

import pytest
from sqlalchemy import FetchedValue, inspect

from app.core.database import Base
from app.db_privileges import APP, CLI, MATRIX
from app.models.document import Document
from app.models.ingestion import IngestionJob
from app.models.user import User
from tests.privilege_inventory import Inventory, build_inventory
from tests.privilege_matrix_check import ANTICIPATED_ROOTS

FETCHED = {
    "ingestion_jobs": ("locked_by", "locked_until"),
    "documents": ("error_message", "error_code"),
    "users": (
        "consent_version",
        "consent_accepted_at",
        "consent_withdrawn_at",
        "consent_withdrawn_version",
    ),
}


@pytest.fixture(scope="module")
def inventory() -> Inventory:
    return build_inventory(ANTICIPATED_ROOTS)


@pytest.mark.parametrize(("table", "columns"), sorted(FETCHED.items()))
def test_the_column_is_a_fetched_server_value(table: str, columns: tuple[str, ...]) -> None:
    for name in columns:
        default = Base.metadata.tables[table].c[name].server_default
        assert isinstance(default, FetchedValue), (table, name)


def test_the_job_mapper_does_not_ask_for_the_server_values_back() -> None:
    assert inspect(IngestionJob).eager_defaults is False


def test_the_api_inventory_needs_no_insert_on_the_pair_of_ingestion_jobs(
    inventory: Inventory,
) -> None:
    need = inventory.required("api")["ingestion_jobs"]

    assert need["INSERT"] == {"document_id", "payload"}
    assert not {"locked_by", "locked_until"} & need["SELECT"]  # not through RETURNING either


def test_the_matrix_grants_the_application_role_only_what_the_job_insert_sets() -> None:
    assert MATRIX[APP]["ingestion_jobs"].insert == frozenset({"document_id", "payload"})


def test_documents_keep_the_default_returning_because_the_application_reads_them() -> None:
    assert inspect(Document).eager_defaults == "auto"
    assert {"error_message", "error_code"} <= MATRIX[APP]["documents"].select


def test_the_matrix_grants_the_application_role_only_what_the_document_insert_sets() -> None:
    assert MATRIX[APP]["documents"].insert == frozenset(
        {"subject_id", "filename", "content_type", "size_bytes", "status"}
    )


def test_users_keep_the_default_returning_because_both_roles_read_them() -> None:
    assert inspect(User).eager_defaults == "auto"
    for role in (APP, CLI):
        assert set(FETCHED["users"]) <= MATRIX[role]["users"].select


def test_the_matrix_grants_the_runtime_roles_only_what_the_user_insert_sets() -> None:
    assert MATRIX[APP]["users"].insert == frozenset({"name", "email", "password_hash"})
    assert MATRIX[CLI]["users"].insert == frozenset({"name", "email", "password_hash", "role"})
    # The application role also moves the token version (logout, change `admin-security`): a
    # counter with a server default, not a fetched value, and never the disabled state.
    assert MATRIX[APP]["users"].update == frozenset(FETCHED["users"]) | {
        "token_version",
        "mfa_last_step",
        "mfa_failed_count",
        "mfa_locked_until",
    }


def test_the_security_columns_stay_out_of_the_insert() -> None:
    columns = Base.metadata.tables["users"].c
    assert isinstance(columns["disabled_at"].server_default, FetchedValue)
    assert columns["token_version"].server_default is not None
    secure = {
        "token_version",
        "disabled_at",
        "mfa_generation",
        "mfa_last_step",
        "mfa_failed_count",
        "mfa_locked_until",
    }
    assert not secure & MATRIX[APP]["users"].insert
    assert not secure & MATRIX[CLI]["users"].insert
