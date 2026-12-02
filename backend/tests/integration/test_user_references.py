"""Every reference to `users` has a stated deletion rule (change `personal-data-erasure`, task 8.4).

Deleting an account relies on the foreign keys: the dependants of a person go with it and a teacher
who owns a subject stops it. A table that gains a reference to `users` without a decision here
would either block every deletion or keep personal data after it. The test fails until the new
reference is listed with its rule, and it checks the rule in the database as well as in the models.
"""

from sqlalchemy import create_engine, text

import app.models  # noqa: F401  (imports every model)
from app.core.database import Base as ModelBase

# (table, column) -> rule and why. CASCADE: personal data of the person; RESTRICT: ownership.
DECLARED: dict[tuple[str, str], tuple[str, str]] = {
    ("conversations", "student_id"): ("CASCADE", "the student's conversations are personal data"),
    ("enrollments", "student_id"): ("CASCADE", "the enrolment is the student's"),
    ("subjects", "teacher_id"): ("RESTRICT", "a teacher who owns a subject cannot be deleted"),
}
RULES = {"CASCADE": "c", "RESTRICT": "r"}


def references_to_users() -> dict[tuple[str, str], str]:
    found: dict[tuple[str, str], str] = {}
    for table in ModelBase.metadata.tables.values():
        for constraint in table.foreign_key_constraints:
            if constraint.referred_table.name != "users":
                continue
            for column in constraint.columns:
                found[(table.name, column.name)] = str(constraint.ondelete or "NO ACTION").upper()
    return found


def test_every_reference_to_users_is_declared_with_its_rule() -> None:
    found = references_to_users()

    assert set(found) == set(DECLARED), (
        "a table gained or lost a reference to users: state its deletion rule in DECLARED "
        "(and in the account-erasure spec) before merging"
    )
    for key, (rule, _why) in DECLARED.items():
        assert found[key] == rule, key


def test_the_database_enforces_the_declared_rules(migrated_db: str) -> None:
    engine = create_engine(migrated_db)
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT c.conrelid::regclass::text, a.attname, c.confdeltype "
                    "FROM pg_constraint c "
                    "JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey) "
                    "WHERE c.contype = 'f' AND c.confrelid = 'public.users'::regclass"
                )
            ).all()
    finally:
        engine.dispose()

    actual = {(str(r[0]).removeprefix("public."), str(r[1])): str(r[2]) for r in rows}
    assert actual == {key: RULES[rule] for key, (rule, _) in DECLARED.items()}


def test_the_check_notices_an_undeclared_reference() -> None:
    import sqlalchemy as sa

    probe = sa.Table(
        "mutation_probe",
        ModelBase.metadata,
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id")),
    )
    try:
        assert ("mutation_probe", "user_id") in references_to_users()
        assert set(references_to_users()) != set(DECLARED)
    finally:
        ModelBase.metadata.remove(probe)
