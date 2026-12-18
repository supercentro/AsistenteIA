"""The privilege matrix equals what the code needs, and the suite notices every drift.

Change `database-least-privilege`, tasks 2.1, 2.3 and 2.4 (the mutation checks run in memory: each
mutated copy of the matrix must produce a problem, so a test would fail if the guard were gone).
"""

import dataclasses

import pytest

from app.db_privileges import APP, CLI, KNOWN_COLUMNS, MATRIX, RUNTIME_ROLES, WORKER, TableGrant
from tests.privilege_inventory import TABLES, Inventory, build_inventory
from tests.privilege_matrix_check import ANTICIPATED_ROOTS, KNOWN_GAPS, compare


@pytest.fixture(scope="module")
def inventory() -> Inventory:
    return build_inventory(ANTICIPATED_ROOTS)


def _mutable() -> dict[str, dict[str, TableGrant]]:
    return {role: dict(tables) for role, tables in MATRIX.items()}


def test_matrix_equals_what_the_code_needs(inventory: Inventory) -> None:
    assert compare(MATRIX, inventory) == []


def test_every_role_decides_every_table() -> None:
    assert set(MATRIX) == set(RUNTIME_ROLES)
    for role in RUNTIME_ROLES:
        assert set(MATRIX[role]) == set(TABLES), role


def test_matrix_uses_only_known_columns() -> None:
    assert {t: frozenset(c) for t, c in TABLES.items()} == dict(KNOWN_COLUMNS)
    for role, tables in MATRIX.items():
        for table, grant in tables.items():
            used = grant.select | grant.insert | grant.update
            assert used <= KNOWN_COLUMNS[table], (role, table)


def test_the_migrator_and_alembic_are_not_in_the_matrix() -> None:
    assert "migrator" not in MATRIX and "alembic_version" not in TABLES
    for tables in MATRIX.values():
        assert "alembic_version" not in tables


def test_the_decided_least_privilege_properties() -> None:
    assert not {"locked_by", "locked_until", "document_id"} & MATRIX[APP]["ingestion_jobs"].select
    assert MATRIX[WORKER]["document_chunks"].select == frozenset({"id"})
    assert not MATRIX[WORKER]["document_chunks"].delete
    assert "role" not in MATRIX[APP]["users"].insert and "role" in MATRIX[CLI]["users"].insert
    assert MATRIX[APP]["users"].update == frozenset(
        {
            "consent_version",
            "consent_accepted_at",
            "consent_withdrawn_at",
            "consent_withdrawn_version",
            "token_version",  # change `admin-security`, PR-1: logout
            "mfa_last_step",  # PR-2: replay, failure count and lock of the second factor
            "mfa_failed_count",
            "mfa_locked_until",
        }
    )
    assert "role" not in MATRIX[APP]["users"].update
    assert (
        not {"disabled_at", "password_hash", "email", "mfa_generation"}
        & MATRIX[APP]["users"].update
    )
    assert MATRIX[CLI]["users"].update == frozenset(
        {
            "password_hash",
            "token_version",
            "disabled_at",
            "mfa_generation",
            "mfa_failed_count",
            "mfa_locked_until",
        }
    )
    assert "mfa_last_step" not in MATRIX[CLI]["users"].update
    assert not MATRIX[WORKER]["users"].select
    assert MATRIX[APP]["subjects"].lock_carrier == "description"
    assert not any(g.delete for g in MATRIX[WORKER].values())
    # E9: the three unused grants on conversations and messages are gone. `llm_usage_events` is the
    # one addition (change `llm-usage-metering`, M6): operational figures, no personal data.
    cli_allowed = {"users", "llm_usage_events", "student_metrics_eligibility"}
    usage = MATRIX[CLI]["llm_usage_events"]
    assert usage.delete and not usage.insert and not usage.update
    app_usage = MATRIX[APP]["llm_usage_events"]
    # Change `llm-usage-dashboard` (B4): the figures without `id`; never update or delete.
    assert app_usage.select == app_usage.insert - {"id"}
    assert not app_usage.update and not app_usage.delete
    assert MATRIX[WORKER]["llm_usage_events"] == TableGrant()
    assert not any(MATRIX[CLI][t] != TableGrant() for t in TABLES if t not in cli_allowed)


def test_the_deletions_are_exactly_the_decided_ones() -> None:
    """E3 and E9 (change `personal-data-erasure`): `DELETE` on `users` for the API role only."""
    deleting = sorted(
        (role, table) for role, tables in MATRIX.items() for table, g in tables.items() if g.delete
    )
    assert deleting == [
        (APP, "conversations"),
        (APP, "document_topics"),
        (APP, "documents"),
        (APP, "enrollments"),
        (APP, "practice_attempts"),  # change `practice-assessment`: deleted by their student
        (APP, "practice_questions"),  # change `practice-question-bank`
        (APP, "student_subject_preferences"),  # change `student-learning-profile`
        (APP, "subjects"),
        (APP, "users"),
        (CLI, "llm_usage_events"),  # change `llm-usage-metering`: the retention purge
        (CLI, "student_metrics_eligibility"),  # change `activity-student-eligibility`: revoke
    ]
    assert MATRIX[APP]["users"].delete
    for table in ("messages", "message_sources"):
        assert not MATRIX[APP][table].delete  # dependants are removed by the foreign keys only
    assert MATRIX[CLI]["conversations"] == TableGrant()
    assert MATRIX[CLI]["messages"] == TableGrant()


def test_no_known_gap_remains_after_task_8_4(inventory: Inventory) -> None:
    assert KNOWN_GAPS == {}
    assert "role" not in inventory.required("api")["users"]["INSERT"]
    assert "role" in inventory.required("cli")["users"]["INSERT"]


# ---- mutation checks (task 2.4): each mutated matrix must be rejected ---------------------------


def _problems(matrix: dict[str, dict[str, TableGrant]], inventory: Inventory) -> list[str]:
    return compare(matrix, inventory)


def test_mutation_remove_a_needed_grant(inventory: Inventory) -> None:
    mutated = _mutable()
    grant = mutated[WORKER]["documents"]
    mutated[WORKER]["documents"] = dataclasses.replace(
        grant, update=grant.update - frozenset({"status"})
    )
    assert any(
        "worker needs UPDATE (status) on documents" in p for p in _problems(mutated, inventory)
    )


def test_mutation_remove_the_worker_returning_column(inventory: Inventory) -> None:
    mutated = _mutable()
    mutated[WORKER]["document_chunks"] = dataclasses.replace(
        mutated[WORKER]["document_chunks"], select=frozenset()
    )
    assert any(
        "worker needs SELECT (id) on document_chunks" in p for p in _problems(mutated, inventory)
    )


def test_mutation_add_an_extra_grant(inventory: Inventory) -> None:
    mutated = _mutable()
    grant = mutated[APP]["users"]
    mutated[APP]["users"] = dataclasses.replace(grant, update=grant.update | {"role"})
    assert any(
        "app has UPDATE (role) on users that no code uses" in p
        for p in _problems(mutated, inventory)
    )


def test_mutation_add_an_extra_delete(inventory: Inventory) -> None:
    mutated = _mutable()
    mutated[APP]["ingestion_jobs"] = dataclasses.replace(
        mutated[APP]["ingestion_jobs"], delete=True
    )
    assert any("DELETE on ingestion_jobs" in p for p in _problems(mutated, inventory))


def test_mutation_widen_a_select(inventory: Inventory) -> None:
    mutated = _mutable()
    grant = mutated[APP]["ingestion_jobs"]
    mutated[APP]["ingestion_jobs"] = dataclasses.replace(grant, select=grant.select | {"locked_by"})
    assert any("app has SELECT (locked_by)" in p for p in _problems(mutated, inventory))


def test_mutation_drop_a_table_from_a_role(inventory: Inventory) -> None:
    mutated = _mutable()
    del mutated[CLI]["enrollments"]
    assert any(
        "cli has no decision for table enrollments" in p for p in _problems(mutated, inventory)
    )


def test_mutation_drop_a_role(inventory: Inventory) -> None:
    mutated = _mutable()
    del mutated[WORKER]
    assert any("role worker has no matrix" in p for p in _problems(mutated, inventory))


def test_mutation_grant_on_an_unknown_table(inventory: Inventory) -> None:
    mutated = _mutable()
    mutated[APP]["audit_log"] = TableGrant()
    assert any("unknown table audit_log" in p for p in _problems(mutated, inventory))


def test_mutation_remove_the_lock_carrier(inventory: Inventory) -> None:
    mutated = _mutable()
    mutated[APP]["subjects"] = dataclasses.replace(
        mutated[APP]["subjects"], update=frozenset(), lock_carrier=None
    )
    assert any(
        "locks rows of subjects but has no UPDATE column" in p
        for p in _problems(mutated, inventory)
    )


def test_mutation_a_new_column_needs_a_decision(inventory: Inventory) -> None:
    columns = {t: set(c) for t, c in KNOWN_COLUMNS.items()}
    columns["users"].discard("created_at")  # as if the model gained created_at after the review
    reduced = {t: frozenset(c) for t, c in columns.items()}
    assert any("columns of users changed" in p for p in compare(MATRIX, inventory, reduced))


def test_mutation_a_new_table_needs_a_decision(inventory: Inventory) -> None:
    reduced = {t: c for t, c in KNOWN_COLUMNS.items() if t != "documents"}
    assert any(
        "table documents has no KNOWN_COLUMNS" in p for p in compare(MATRIX, inventory, reduced)
    )


def test_mutation_granting_the_role_to_the_application_is_rejected(inventory: Inventory) -> None:
    mutated = _mutable()
    grant = mutated[APP]["users"]
    mutated[APP]["users"] = dataclasses.replace(grant, insert=grant.insert | {"role"})
    problems = _problems(mutated, inventory)
    assert any("role" in p for p in problems), problems


def test_mutation_a_stale_gap_is_rejected(inventory: Inventory) -> None:
    stale = {(APP, "ingestion_jobs", "UPDATE", "locked_by"): "not needed by any code"}
    assert any("no longer needed" in p for p in compare(MATRIX, inventory, KNOWN_COLUMNS, stale))


def test_the_eligibility_table_is_written_by_the_operator_role_only() -> None:
    """Change `activity-student-eligibility`, task 2.4: the application reads it and cannot write
    it; the command-line role inserts the student id (never the time) and deletes; nobody else."""
    table = "student_metrics_eligibility"

    assert MATRIX[APP][table] == TableGrant(select=KNOWN_COLUMNS[table])
    assert MATRIX[CLI][table] == TableGrant(
        select=frozenset({"student_id"}), insert=frozenset({"student_id"}), delete=True
    )
    assert MATRIX[WORKER][table] == TableGrant()
