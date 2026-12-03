"""Migration 0011: `student_subject_preferences` (change `student-learning-profile`, P3 and P8).

Built from scratch on the guarded test database; fictitious rows only. The downgrade drops only this
table, with its rows; no other table changes. `alembic check` finds no drift between the models and
the migration.
"""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import text

from app.core.database import Base
from tests.db_support import alembic_config, drop_everything, guarded_engine
from tests.sql_support import insert_user, run, scalar

TABLE = "student_subject_preferences"


def tables(url: str) -> list[str]:
    with guarded_engine(url) as engine, engine.connect() as conn:
        return [
            str(row[0])
            for row in conn.execute(
                text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' ORDER BY table_name"
                )
            )
        ]


def constraints(url: str) -> dict[str, str]:
    with guarded_engine(url) as engine, engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint "  # noqa: S608
                f"WHERE conrelid = 'public.{TABLE}'::regclass"
            )
        )
        return {str(row[0]): str(row[1]) for row in rows}


def test_upgrade_creates_only_the_table_and_downgrade_drops_only_it(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0010")
    before = tables(test_db_url)
    assert TABLE not in before

    command.upgrade(config, "0011")

    assert tables(test_db_url) == sorted([*before, TABLE])
    assert constraints(test_db_url) == {
        "pk_student_subject_preferences": "PRIMARY KEY (id)",
        "uq_student_subject_preferences_student_id": "UNIQUE (student_id, subject_id)",
        "fk_student_subject_preferences_student_id_users": (
            "FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE"
        ),
        "fk_student_subject_preferences_subject_id_subjects": (
            "FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE"
        ),
        "ck_student_subject_preferences_answer_length_known": (
            "CHECK (((answer_length)::text = ANY ((ARRAY['brief'::character varying, "
            "'detailed'::character varying])::text[])))"
        ),
        "ck_student_subject_preferences_explanation_style_known": (
            "CHECK (((explanation_style)::text = ANY ((ARRAY['step_by_step'::character varying, "
            "'with_examples'::character varying])::text[])))"
        ),
        "ck_student_subject_preferences_not_all_null": (
            "CHECK (((answer_length IS NOT NULL) OR (explanation_style IS NOT NULL)))"
        ),
    }
    assert (
        scalar(
            test_db_url,
            "SELECT count(*) FROM pg_indexes WHERE tablename = :t "
            "AND indexname = 'ix_student_subject_preferences_subject_id'",
            t=TABLE,
        )
        == 1
    )

    # A row, then back to the previous schema: only the table and its rows are lost.
    student = insert_user(test_db_url, "ana-pref-migration@example.com")
    teacher = insert_user(test_db_url, "teacher-pref-migration@example.com", "teacher")
    run(
        test_db_url,
        "INSERT INTO subjects (id, name, teacher_id) VALUES (gen_random_uuid(), 'S', :t)",
        t=teacher,
    )
    subject = scalar(test_db_url, "SELECT id FROM subjects")
    run(
        test_db_url,
        f"INSERT INTO {TABLE} (student_id, subject_id, answer_length) VALUES (:s, :sub, 'brief')",  # noqa: S608
        s=student,
        sub=subject,
    )
    command.downgrade(config, "0010")

    assert tables(test_db_url) == before
    assert scalar(test_db_url, "SELECT count(*) FROM users") == 2  # nothing else changed
    assert scalar(test_db_url, "SELECT count(*) FROM subjects") == 1

    command.upgrade(config, "head")
    assert TABLE in tables(test_db_url)  # re-upgrade leaves the database migrated


def test_the_models_and_the_migration_agree(test_db_url: str) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")

    with guarded_engine(test_db_url) as engine, engine.connect() as conn:
        context = MigrationContext.configure(conn, opts={"compare_type": True})
        drift = compare_metadata(context, Base.metadata)

    assert drift == []
