"""`create-admin`: the only way an administrator account exists (change `admin-role`)."""

from app.core.security import PasswordService
from tests.integration.test_cli import STRONG, Cli, accounts
from tests.integration.test_cli import cli as cli  # noqa: F401  (fixture)


def test_it_creates_an_administrator_and_prints_no_secret(cli: Cli) -> None:
    code = cli(["create-admin", "--email", "Admin@Example.com"])

    assert code == 0
    ((email, role, password_hash),) = accounts(cli.database_url)
    assert (email, role) == ("admin@example.com", "admin")
    assert PasswordService().verify(STRONG, password_hash)
    assert STRONG not in cli.output and password_hash not in cli.output
    assert "Created administrator" in cli.output


def test_an_existing_account_is_not_promoted(cli: Cli) -> None:
    assert cli(["create-teacher", "--email", "t@example.com"]) == 0
    before = accounts(cli.database_url)

    assert cli(["create-admin", "--email", "t@example.com"]) == 1

    assert accounts(cli.database_url) == before


def test_a_weak_password_or_an_unsafe_name_creates_nothing(cli: Cli) -> None:
    assert cli(["create-admin", "--email", "a@example.com", "--password-stdin"], stdin="x\n") == 1
    assert cli(["create-admin", "--email", "a@example.com", "--name", "a‮b"]) == 1

    assert accounts(cli.database_url) == []
