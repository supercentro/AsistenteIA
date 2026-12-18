"""Migration 0019: the eligibility table (change `activity-student-eligibility`, task 3.1).
Fictitious rows only; runs on the guarded test database."""

import uuid

import pytest
from alembic import command
from sqlalchemy.exc import IntegrityError

from tests.db_support import alembic_config, drop_everything
from tests.sql_support import count, insert_user, run, scalar

AUDIT = (
    "INSERT INTO operator_audit_events (db_role, operation, account_id, account_role) "
    "VALUES ('r', :operation, :account, 'student')"
)


def test_upgrade_cascade_and_check_then_downgrade(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0019")
    student = insert_user(test_db_url, "student-0019@example.com", "student")
    run(test_db_url, "INSERT INTO student_metrics_eligibility (student_id) VALUES (:s)", s=student)

    assert scalar(
        test_db_url, "SELECT approved_at <= clock_timestamp() FROM student_metrics_eligibility"
    )
    with pytest.raises(IntegrityError):  # one row per student
        run(
            test_db_url,
            "INSERT INTO student_metrics_eligibility (student_id) VALUES (:s)",
            s=student,
        )
    with pytest.raises(IntegrityError):  # the account must exist
        run(
            test_db_url,
            "INSERT INTO student_metrics_eligibility (student_id) VALUES (:s)",
            s=uuid.uuid4(),
        )
    run(test_db_url, AUDIT, operation="eligibility_add", account=student)
    with pytest.raises(IntegrityError):  # the check knows the two new operations only
        run(test_db_url, AUDIT, operation="eligibility_x", account=student)

    run(test_db_url, "DELETE FROM users WHERE id = :s", s=student)  # the cascade
    assert count(test_db_url, "student_metrics_eligibility") == 0

    command.downgrade(config, "0018")
    assert (
        count(
            test_db_url, "information_schema.tables", "table_name = 'student_metrics_eligibility'"
        )
        == 0
    )
    assert count(test_db_url, "operator_audit_events") == 0  # the rows of the new operations go
    with pytest.raises(IntegrityError):
        run(test_db_url, AUDIT, operation="eligibility_add", account=uuid.uuid4())
    command.upgrade(config, "head")
    assert (
        count(
            test_db_url, "information_schema.tables", "table_name = 'student_metrics_eligibility'"
        )
        == 1
    )


def test_downgrade_keeps_the_other_audit_rows(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0019")
    run(test_db_url, AUDIT, operation="eligibility_add", account=uuid.uuid4())
    run(test_db_url, AUDIT.replace(":operation", "'insert'"), account=uuid.uuid4())

    command.downgrade(config, "0018")

    assert count(test_db_url, "operator_audit_events") == 1
    command.upgrade(config, "head")
