"""`approve-student` and `revoke-student` on the test database (change
`activity-student-eligibility`, task 2.3). Fictitious accounts only.

The audit trigger is installed by `db-grants` and is exercised under the real roles in
`test_db_roles_student_eligibility.py`; here the commands, the rows and the output are checked.
"""

import logging
import uuid

import pytest
from sqlalchemy import text

from app.core.database import create_db_engine
from tests.integration.test_cli import Cli
from tests.integration.test_cli import cli as cli  # noqa: F401  (fixture)
from tests.sql_support import count, insert_user, run, scalar

TABLE = "student_metrics_eligibility"
REFUSAL = "No student account matches every email; nothing was changed"


def eligible_emails(url: str) -> list[str]:
    engine = create_db_engine(url)
    try:
        with engine.connect() as conn:
            return [
                row[0]
                for row in conn.execute(
                    text(
                        "SELECT u.email FROM student_metrics_eligibility e "
                        "JOIN users u ON u.id = e.student_id ORDER BY u.email"
                    )
                )
            ]
    finally:
        engine.dispose()


@pytest.fixture
def world(clean_db: str) -> dict[str, uuid.UUID]:
    return {
        "a": insert_user(clean_db, "a@example.com", "student"),
        "b": insert_user(clean_db, "b@example.com", "student"),
        "teacher": insert_user(clean_db, "t@example.com", "teacher"),
        "admin": insert_user(clean_db, "adm@example.com", "admin"),
    }


def test_approve_one_student_stores_a_row_with_the_database_time(
    cli: Cli, clean_db: str, world: dict[str, uuid.UUID]
) -> None:
    code = cli(["approve-student", "--email", "A@Example.com"])

    assert code == 0, cli.output
    assert eligible_emails(clean_db) == ["a@example.com"]
    assert (
        scalar(clean_db, "SELECT approved_at <= clock_timestamp() FROM student_metrics_eligibility")
        is True
    )
    assert "a@example.com" not in cli.output.lower()
    assert "approved" in cli.output.lower()


def test_approving_again_changes_nothing_and_says_so(
    cli: Cli, clean_db: str, world: object
) -> None:
    assert cli(["approve-student", "--email", "a@example.com"]) == 0
    first = scalar(clean_db, "SELECT approved_at FROM student_metrics_eligibility")
    cli.out.clear()

    assert cli(["approve-student", "--email", "a@example.com"]) == 0

    assert (
        scalar(clean_db, "SELECT approved_at FROM student_metrics_eligibility") == first
    )  # not restarted
    assert count(clean_db, TABLE) == 1
    assert "nothing was changed" in cli.output.lower()


def test_revoke_removes_the_row_and_repeating_it_changes_nothing(
    cli: Cli, clean_db: str, world: object
) -> None:
    assert cli(["approve-student", "--email", "a@example.com"]) == 0
    cli.out.clear()

    assert cli(["revoke-student", "--email", "a@example.com"]) == 0
    assert count(clean_db, TABLE) == 0
    cli.out.clear()
    assert cli(["revoke-student", "--email", "a@example.com"]) == 0
    assert "nothing was changed" in cli.output.lower()


@pytest.mark.parametrize("email", ["nobody@example.com", "t@example.com", "adm@example.com"])
@pytest.mark.parametrize("command", ["approve-student", "revoke-student"])
def test_an_account_that_is_not_a_student_is_refused_with_one_message(
    cli: Cli, clean_db: str, world: object, command: str, email: str
) -> None:
    code = cli([command, "--email", email])

    assert code == 1
    assert REFUSAL in cli.output
    assert email not in cli.output
    assert count(clean_db, TABLE) == 0


def test_a_batch_from_standard_input_is_all_or_nothing(
    cli: Cli, clean_db: str, world: object
) -> None:
    code = cli(
        ["approve-student", "--emails-stdin"],
        stdin="a@example.com\n\nt@example.com\nb@example.com\nnobody@example.com\n",
    )

    assert code == 1
    assert count(clean_db, TABLE) == 0
    assert "3, 5" in cli.output  # the lines of the teacher and of the unknown address
    for email in ("a@example.com", "t@example.com", "nobody@example.com"):
        assert email not in cli.output


def test_a_good_batch_approves_every_student_and_prints_counts_only(
    cli: Cli, clean_db: str, world: object
) -> None:
    code = cli(["approve-student", "--emails-stdin"], stdin="a@example.com\nb@example.com\n")

    assert code == 0, cli.output
    assert eligible_emails(clean_db) == ["a@example.com", "b@example.com"]
    assert "2" in cli.output
    assert "example.com" not in cli.output


def test_a_batch_over_the_limit_is_refused_before_any_change(
    cli: Cli, clean_db: str, world: object
) -> None:
    lines = "a@example.com\n" + "\n".join(f"s{n}@example.com" for n in range(500))

    assert cli(["approve-student", "--emails-stdin"], stdin=lines) == 1
    assert count(clean_db, TABLE) == 0


def test_the_commands_do_not_touch_the_student_account_itself(
    cli: Cli, clean_db: str, world: object
) -> None:
    before = scalar(clean_db, "SELECT md5(string_agg(u::text, ',' ORDER BY id)) FROM users u")

    assert cli(["approve-student", "--email", "a@example.com"]) == 0
    assert cli(["revoke-student", "--email", "a@example.com"]) == 0

    assert (
        scalar(clean_db, "SELECT md5(string_agg(u::text, ',' ORDER BY id)) FROM users u") == before
    )


def test_the_operator_log_line_has_no_email(
    cli: Cli, world: object, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="app.cli"):
        assert cli(["approve-student", "--email", "a@example.com"]) == 0
        assert cli(["approve-student", "--email", "nobody@example.com"]) == 1

    lines = [r.getMessage() for r in caplog.records if "operator command=" in r.getMessage()]
    assert any("command=approve-student" in line and "result=ok" in line for line in lines)
    assert any("command=approve-student" in line and "result=refused" in line for line in lines)
    assert not any("@" in line for line in lines)  # no email, whatever its domain


def test_deleting_the_account_removes_the_row(cli: Cli, clean_db: str, world: object) -> None:
    assert cli(["approve-student", "--email", "a@example.com"]) == 0

    run(clean_db, "DELETE FROM users WHERE email = 'a@example.com'")

    assert count(clean_db, TABLE) == 0
