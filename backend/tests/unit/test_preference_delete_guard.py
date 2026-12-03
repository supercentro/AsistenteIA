"""Every deletion of explanation preferences names a student (change `student-learning-profile`).

The API role holds `DELETE` on `student_subject_preferences`. A statement that forgot its student
predicate would delete everybody's choices, so this test is a tripwire, not a proof: it reads the
syntax tree of `app/` and fails when

- a `delete(StudentSubjectPreference)` chain has no `.where(...)` that mentions `student_id`;
- such a statement is built outside the preference repository and the enrolment repository;
- a session method `delete(...)`, `Model.__table__.delete()` or `query(Model)...delete()` is used;
- a string literal holds `DELETE FROM student_subject_preferences` or a `TRUNCATE` of it.

It does not see SQL assembled at run time (the same limit as TD-085 (a)). Each rule is checked by
mutation below.
"""

import ast
import pathlib
import re

import pytest

APP = pathlib.Path(__file__).resolve().parents[2] / "app"
MODEL = "StudentSubjectPreference"
ALLOWED_FILES = {"repositories/preference_repository.py", "repositories/enrollment_repository.py"}
SESSION_NAMES = {"session", "db", "_session", "_db"}
FORBIDDEN_LITERAL = re.compile(
    r"\b(delete\s+from\s+(only\s+)?(public\.)?\"?student_subject_preferences\"?"
    r"|truncate\s+(table\s+)?(only\s+)?(public\.)?\"?student_subject_preferences\"?)\b",
    re.IGNORECASE,
)


def _is_model(node: ast.expr) -> bool:
    if isinstance(node, ast.Name):
        return node.id == MODEL
    if isinstance(node, ast.Attribute):
        if node.attr == MODEL:
            return True
        if node.attr == "__table__" and _is_model(node.value):
            return True
    return False


def _mentions_student(node: ast.AST) -> bool:
    """The condition names the student column of THIS model, not any `student_id` attribute."""
    return any(
        isinstance(inner, ast.Attribute)
        and inner.attr == "student_id"
        and isinstance(inner.value, ast.Name)
        and inner.value.id == MODEL
        for inner in ast.walk(node)
    )


def violations(source: str, where: str) -> tuple[list[str], int]:
    """(problems, number of `delete(StudentSubjectPreference)` statements built)."""
    problems: list[str] = []
    built = 0
    tree = ast.parse(source)
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}

    def chain_of(call: ast.Call) -> list[ast.Call]:
        """The method calls applied to `call`: delete(...).where(...).returning(...)."""
        calls: list[ast.Call] = []
        node: ast.AST = call
        while node in parents:
            parent = parents[node]
            if isinstance(parent, ast.Attribute) and parent.value is node:
                grand = parents.get(parent)
                if isinstance(grand, ast.Call) and grand.func is parent:
                    calls.append(grand)
                    node = grand
                    continue
            break
        return calls

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and FORBIDDEN_LITERAL.search(node.value)
        ):
            problems.append(f"{where}:{node.lineno} SQL literal that deletes preferences")
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        spelled_as_name = isinstance(function, ast.Name) and function.id == "delete"
        spelled_as_attribute = (
            isinstance(function, ast.Attribute)
            and function.attr == "delete"
            and isinstance(function.value, ast.Name)
            and function.value.id in {"sa", "sqlalchemy"}
        )
        if (spelled_as_name or spelled_as_attribute) and node.args and _is_model(node.args[0]):
            built += 1
            conditions = [
                call
                for call in chain_of(node)
                if isinstance(call.func, ast.Attribute) and call.func.attr == "where"
            ]
            if not any(_mentions_student(call) for call in conditions):
                problems.append(f"{where}:{node.lineno} delete without a student predicate")
        if isinstance(function, ast.Attribute) and function.attr == "delete":
            if (
                isinstance(function.value, ast.Attribute)
                and function.value.attr == "__table__"
                and _is_model(function.value.value)
            ):
                problems.append(f"{where}:{node.lineno} {MODEL}.__table__.delete()")
            receiver = function.value
            name = (
                receiver.id if isinstance(receiver, ast.Name) else getattr(receiver, "attr", None)
            )
            if name in SESSION_NAMES:
                problems.append(f"{where}:{node.lineno} session.delete(...) is not allowed")
            for inner in ast.walk(function.value):
                if (
                    isinstance(inner, ast.Call)
                    and isinstance(inner.func, ast.Attribute)
                    and inner.func.attr == "query"
                    and inner.args
                    and _is_model(inner.args[0])
                ):
                    problems.append(f"{where}:{node.lineno} query({MODEL})...delete()")
    return problems, built


def scan() -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    built: dict[str, int] = {}
    for path in sorted(APP.rglob("*.py")):
        name = path.relative_to(APP).as_posix()
        found, count = violations(path.read_text(encoding="utf-8"), name)
        problems += found
        if count:
            built[name] = count
    return problems, built


def test_every_deletion_of_preferences_names_a_student_and_sits_where_it_is_allowed() -> None:
    problems, built = scan()

    assert problems == []
    assert set(built) == ALLOWED_FILES
    # delete one subject and delete all (the repository) and the removal of an enrolment.
    assert built == {
        "repositories/preference_repository.py": 2,
        "repositories/enrollment_repository.py": 1,
    }


# ---- mutation checks: each rule must notice its violation ----------------------------------------

GOOD = (
    "def f(self, student_id):\n"
    "    return self._session.execute(\n"
    "        delete(StudentSubjectPreference).where(\n"
    "            StudentSubjectPreference.student_id == student_id\n"
    "        ).returning(StudentSubjectPreference.id)\n"
    "    )\n"
)


def test_the_good_statement_passes() -> None:
    assert violations(GOOD, "x") == ([], 1)


@pytest.mark.parametrize(
    ("source", "fragment"),
    [
        ("x = delete(StudentSubjectPreference)\n", "without a student predicate"),
        (
            "x = delete(StudentSubjectPreference).where(\n"
            "    StudentSubjectPreference.subject_id == s)\n",
            "without a student predicate",
        ),
        (
            "x = delete(StudentSubjectPreference).returning(\n"
            "    StudentSubjectPreference.student_id)\n",
            "without a student predicate",
        ),
        (
            "x = sa.delete(StudentSubjectPreference).where(StudentSubjectPreference.id == i)\n",
            "without a student predicate",
        ),
        ("self._session.delete(row)\n", "session.delete"),
        ("StudentSubjectPreference.__table__.delete()\n", "__table__.delete()"),
        ("session.query(StudentSubjectPreference).filter(a).delete()\n", "query("),
        ('run("DELETE FROM student_subject_preferences")\n', "SQL literal"),
        ('run("truncate table student_subject_preferences")\n', "SQL literal"),
    ],
)
def test_each_rule_notices_its_violation(source: str, fragment: str) -> None:
    problems, _ = violations(source, "x")

    assert any(fragment in problem for problem in problems), problems


def test_a_statement_outside_the_allowed_files_is_counted_there() -> None:
    _, built = violations(GOOD, "services/other.py")

    assert built == 1  # the scan then reports a file that is not in ALLOWED_FILES
