"""A user is deleted in exactly one place (E3 of change `personal-data-erasure`).

The API role holds `DELETE` on `users`, which on its own would let any code in the process delete
any account. This test is a tripwire, not a proof: it reads the syntax tree of `app/` and fails when

- there is not exactly one `delete(User)` statement, and it is not in `UserRepository.delete_by_id`;
- a session method `delete(...)` is called on something named like a session (the ORM path);
- a `query(User)...delete()` chain exists;
- a string literal holds `DELETE FROM users` or `TRUNCATE`.

It does not see SQL assembled at run time. Each rule is checked by mutation below.
"""

import ast
import pathlib
import re

import pytest

APP = pathlib.Path(__file__).resolve().parents[2] / "app"
SESSION_NAMES = {"session", "db", "_session", "_db"}
USER_NAMES = {"User"}
FORBIDDEN_LITERAL = re.compile(
    r"\b(delete\s+from\s+(only\s+)?(public\.)?\"?users\"?"
    r"|truncate\s+(table\s+)?(only\s+)?(public\.)?\"?users\"?)\b",
    re.IGNORECASE,
)


def _is_user(node: ast.expr) -> bool:
    if isinstance(node, ast.Name):
        return node.id in USER_NAMES
    if isinstance(node, ast.Attribute):
        if node.attr in USER_NAMES:  # models.User
            return True
        if node.attr == "__table__" and _is_user(node.value):  # User.__table__
            return True
    return False


def _receiver_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def violations(source: str, where: str) -> tuple[list[str], list[str]]:
    """(problems, places where `delete(User)` is built)."""
    problems: list[str] = []
    builds: list[str] = []
    tree = ast.parse(source)
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}

    def enclosing(node: ast.AST) -> str:
        names: list[str] = []
        while node in parents:
            node = parents[node]
            if isinstance(node, ast.FunctionDef | ast.ClassDef):
                names.append(node.name)
        return ".".join(reversed(names))

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and FORBIDDEN_LITERAL.search(node.value)
        ):
            problems.append(f"{where}:{node.lineno} SQL literal that deletes users")
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        spelled_as_name = isinstance(function, ast.Name) and function.id == "delete"
        spelled_as_attribute = (  # sqlalchemy.delete(User)
            isinstance(function, ast.Attribute)
            and function.attr == "delete"
            and isinstance(function.value, ast.Name)
            and function.value.id in {"sa", "sqlalchemy"}
        )
        if (spelled_as_name or spelled_as_attribute) and node.args and _is_user(node.args[0]):
            builds.append(f"{where}:{enclosing(node)}")
        if (  # User.__table__.delete()
            isinstance(function, ast.Attribute)
            and function.attr == "delete"
            and isinstance(function.value, ast.Attribute)
            and function.value.attr == "__table__"
            and _is_user(function.value.value)
        ):
            problems.append(f"{where}:{node.lineno} User.__table__.delete()")
        if isinstance(function, ast.Attribute) and function.attr == "delete":
            if _receiver_name(function.value) in SESSION_NAMES:
                problems.append(f"{where}:{node.lineno} session.delete(...) is not allowed")
            for inner in ast.walk(function.value):
                if (
                    isinstance(inner, ast.Call)
                    and isinstance(inner.func, ast.Attribute)
                    and inner.func.attr == "query"
                    and inner.args
                    and _is_user(inner.args[0])
                ):
                    problems.append(f"{where}:{node.lineno} query(User)...delete()")
    return problems, builds


def scan() -> tuple[list[str], list[str]]:
    problems: list[str] = []
    builds: list[str] = []
    for path in sorted(APP.rglob("*.py")):
        found, built = violations(
            path.read_text(encoding="utf-8"), path.relative_to(APP).as_posix()
        )
        problems += found
        builds += built
    return problems, builds


def test_a_user_is_deleted_in_exactly_one_place() -> None:
    problems, builds = scan()

    assert problems == []
    assert builds == ["repositories/user_repository.py:UserRepository.delete_by_id"]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("def f(session, user):\n    session.delete(user)\n", "session.delete"),
        ("class A:\n    def f(self):\n        self._db.delete(x)\n", "session.delete"),
        ("def f(db):\n    db.query(User).filter(a).delete()\n", "query(User)"),
        ("def f(db):\n    db.execute('DELETE FROM users')\n", "SQL literal"),
        ("def f(db):\n    db.execute('delete from public.users where true')\n", "SQL literal"),
        ("def f(db):\n    db.execute('TRUNCATE users CASCADE')\n", "SQL literal"),
        ("def f(db):\n    db.execute('DELETE FROM ONLY users')\n", "SQL literal"),
        ("def f():\n    return User.__table__.delete()\n", "__table__.delete"),
    ],
    ids=[
        "session",
        "self-db",
        "query-chain",
        "literal",
        "literal-schema",
        "truncate",
        "only",
        "table-delete",
    ],
)
def test_each_rule_catches_its_pattern(source: str, expected: str) -> None:
    problems, _ = violations(source, "x.py")

    assert any(expected in p for p in problems), problems


@pytest.mark.parametrize(
    "source",
    [
        "def f():\n    return delete(User).where(User.id == 1)\n",
        "def f():\n    return delete(models.User)\n",
        "def f():\n    return delete(User.__table__)\n",
        "def f():\n    return sqlalchemy.delete(User)\n",
    ],
    ids=["plain", "module-attribute", "table", "qualified"],
)
def test_every_spelling_of_the_user_delete_is_counted(source: str) -> None:
    _, builds = violations(source, "x.py")

    assert builds == ["x.py:f"]


def test_other_deletions_and_harmless_text_are_not_flagged() -> None:
    source = (
        "def f(db):\n    db.execute(delete(Conversation))\n    return delete(Subject)\n"
        "def g():\n    return 'truncate long text before showing it'\n"
    )

    assert violations(source, "x.py") == ([], [])


def test_a_second_site_would_be_found_by_the_scan(monkeypatch: pytest.MonkeyPatch) -> None:
    real = pathlib.Path.read_text

    def with_extra(self: pathlib.Path, *args: object, **kwargs: object) -> str:
        text = real(self, *args, **kwargs)  # type: ignore[arg-type]
        if self.name == "subject_service.py":
            return text + "\n\ndef extra():\n    return delete(User)\n"
        return text

    monkeypatch.setattr(pathlib.Path, "read_text", with_extra)

    _, builds = scan()

    assert len(builds) == 2
