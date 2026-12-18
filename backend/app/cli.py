"""Administrative commands. Run with `python -m app.cli <command>`.

These commands are the only way to create teacher and administrator accounts and to recover,
disable and sign out an administrator (change `admin-security`); nothing here is reachable over
HTTP.
Passwords are never accepted as arguments and never printed.
Every command that writes, and every refusal, leaves one line on standard error with the command,
the result and at most an account id or a count (change `operator-audit-and-cli-guard`).
"""

import argparse
import getpass
import logging
import os
import sys
import uuid
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime, time, timedelta
from typing import NoReturn, TextIO

from dotenv import dotenv_values
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import CliSettings, ConfigurationError, load_cli_settings
from app.core.database import create_db_engine, create_session_factory
from app.core.errors import ConflictError
from app.core.security import PasswordService
from app.models.user import User, UserRole
from app.repositories.llm_usage_repository import LLMUsageRepository
from app.repositories.student_eligibility_repository import StudentEligibilityRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    Email,
    ensure_no_control_characters,
)
from app.services.llm_usage_report import build_report, parse_prices
from app.services.student_eligibility_service import (
    EligibilityRefused,
    StudentEligibilityService,
    parse_batch,
)
from app.services.user_admin_service import UserAdminService

SEED_VARIABLES = (
    "SEED_TEACHER_EMAIL",
    "SEED_TEACHER_PASSWORD",
    "SEED_STUDENT_EMAIL",
    "SEED_STUDENT_PASSWORD",
)
SEED_ALLOWED_ENVIRONMENTS = ("development", "test")
PASSWORD_RULE = f"must be {MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_LENGTH} characters long"

# Named, not `__name__`: run with `python -m app.cli` the module is `__main__`.
logger = logging.getLogger("app.cli")
# One line per command: the first result stands (after a commit, a later failure does not undo it).
_recorded: ContextVar[bool] = ContextVar("recorded", default=False)

_email_adapter: TypeAdapter[str] = TypeAdapter(Email)


class CliError(Exception):
    """A user-facing failure; the message never contains passwords or hashes."""


def _record(
    command: str, result: str, *, account_id: uuid.UUID | None = None, count: int | None = None
) -> None:
    """The one log line of a command. Only these values: never an argument, an email or a URL."""
    if _recorded.get():
        return
    _recorded.set(True)
    detail = "" if account_id is None else f" id={account_id}"
    detail += "" if count is None else f" count={count}"
    logger.info("operator command=%s%s result=%s", command, detail, result)


@contextmanager
def _operator_log() -> Iterator[None]:
    """Send the lines of `_record` to standard error while a command runs. Only this logger is
    configured, so no library starts printing statements or values; its state is restored."""
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    level, propagate = logger.level, logger.propagate
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.addHandler(handler)
    _recorded.set(False)
    try:
        yield
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
        logger.propagate = propagate


def _valid_email(raw: str, label: str) -> str:
    try:
        return _email_adapter.validate_python(raw)
    except (ValidationError, ValueError):
        raise CliError(f"{label} is not a valid email address") from None


def _valid_password(password: str, label: str) -> str:
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise CliError(f"{label} {PASSWORD_RULE}")
    return password


class SafeArgumentParser(argparse.ArgumentParser):
    """Argument errors never repeat supplied values (a typed password stays unprinted)."""

    def error(self, message: str) -> NoReturn:
        if message.startswith("unrecognized arguments"):
            message = (
                "unrecognized arguments (values hidden; passwords are never accepted as arguments)"
            )
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {message}\n")


# Database administration commands (change `database-least-privilege`, implemented in
# `app/db_admin`). They never load the API settings.
DATABASE_COMMANDS = (
    "db-bootstrap",
    "db-adopt",
    "db-migrate",
    "db-grants",
    "db-verify",
    "db-audit-purge",
)
DATABASE_HELP = {
    "db-bootstrap": "create the database roles and close access (administrator)",
    "db-adopt": "change ownership of an existing database; a dry run unless --apply",
    "db-migrate": "run Alembic as the migrator, then the privilege grants",
    "db-grants": "apply the privilege matrix in one transaction (migrator)",
    "db-verify": "compare the live database with the design; exit 1 on any difference",
    "db-audit-purge": "delete operator audit records older than 365 days (migrator)",
}


# Operator commands on an existing administrator (change `admin-security`, PR-1): the action word
# of the output. Only role `admin`; a teacher, a student and a missing account get one refusal.
ADMIN_ACTIONS = {
    "admin-reset-password": "Reset the password of",
    "admin-disable": "Disabled",
    "admin-enable": "Enabled",
    "admin-revoke-sessions": "Revoked the sessions of",
    # PR-2: the second factor. Enrolment is the only place a secret is ever shown.
    "admin-mfa-enroll": "Enrolled the second factor of",
    "admin-mfa-reset": "Reset the second factor of",
}
NO_ADMINISTRATOR = "No administrator account matches this email; nothing was changed"

# Operator commands on the eligibility of students for teacher aggregates (change
# `activity-student-eligibility`, F8): the word of the output. Only role `student`; anything else,
# known or not, gets one refusal. Never an email in the output, the log or the audit.
ELIGIBILITY_ACTIONS = {"approve-student": "Approved", "revoke-student": "Revoked"}

# Commands of the CLI role that are neither account creations nor administrator operations.
OTHER_COMMANDS = ("llm-usage-report", "llm-usage-purge", "seed")

# Command: the role it gives and the word its output uses. HTTP creates students only.
ACCOUNT_COMMANDS = {
    "create-teacher": (UserRole.TEACHER, "teacher"),
    "create-admin": (UserRole.ADMIN, "administrator"),
}


def build_parser() -> argparse.ArgumentParser:
    parser = SafeArgumentParser(prog="python -m app.cli", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)

    for command, (_, label) in ACCOUNT_COMMANDS.items():
        account = commands.add_parser(
            command, help=f"create an account: {label}", allow_abbrev=False
        )
        account.add_argument("--email", required=True)
        account.add_argument("--name", help="defaults to the part of the email before '@'")
        account.add_argument(
            "--password-stdin",
            action="store_true",
            help="read the password from the first line of standard input instead of prompting",
        )

    for command in ADMIN_ACTIONS:
        manage = commands.add_parser(
            command,
            help="administrator account: " + command[6:].replace("-", " "),
            allow_abbrev=False,
        )
        manage.add_argument("--email", required=True)
        if command == "admin-reset-password":
            manage.add_argument(
                "--password-stdin",
                action="store_true",
                help="read the new password from the first line of standard input",
            )

    for command in ELIGIBILITY_ACTIONS:
        eligibility = commands.add_parser(
            command,
            help=f"{command[:-8]} student accounts for teacher aggregates (operator only)",
            allow_abbrev=False,
        )
        source = eligibility.add_mutually_exclusive_group(required=True)
        source.add_argument("--email", help="one student account")
        source.add_argument(
            "--emails-stdin",
            action="store_true",
            help="read the emails from standard input, one per line (all or nothing)",
        )

    usage = commands.add_parser(
        "llm-usage-report", help="model consumption and estimated cost", allow_abbrev=False
    )
    usage.add_argument("--days", type=int, default=30, choices=range(1, 367), metavar="1..366")
    commands.add_parser(
        "llm-usage-purge", help="delete usage records older than the retention", allow_abbrev=False
    )

    commands.add_parser(
        "seed",
        help="create one demo teacher and one demo student from SEED_* variables "
        "(development and test only)",
        allow_abbrev=False,
    )
    for name in DATABASE_COMMANDS:
        sub = commands.add_parser(name, help=DATABASE_HELP[name], allow_abbrev=False)
        if name in {"db-bootstrap", "db-adopt"}:
            sub.add_argument("--database", default="asistenteia", help="application database")
        if name == "db-adopt":
            sub.add_argument("--apply", action="store_true", help="really change ownership")
            sub.add_argument("--rollback", action="store_true", help="give the objects back")
            sub.add_argument(
                "--remove-roles",
                action="store_true",
                help="with --rollback: also drop the four roles (refused while they own anything)",
            )
        if name == "db-migrate":
            sub.add_argument(
                "--downgrade", metavar="REVISION", help="downgrade instead (no grants)"
            )
    return parser


def _create_account(
    args: argparse.Namespace,
    session: Session,
    passwords: PasswordService,
    stdin: TextIO,
    prompt_password: Callable[[str], str],
    out: Callable[[str], None],
) -> None:
    role, label = ACCOUNT_COMMANDS[args.command]
    email = _valid_email(args.email, "--email")
    name = (args.name or email.split("@", 1)[0]).strip()
    try:
        ensure_no_control_characters(name)
    except ValueError:
        raise CliError("--name must not contain control or direction characters") from None
    if not 1 <= len(name) <= 100:
        raise CliError("--name must be 1-100 characters long")

    if args.password_stdin:
        password = stdin.readline().rstrip("\r\n")
    else:
        password = prompt_password("Password: ")
        if prompt_password("Repeat password: ") != password:
            raise CliError("The passwords do not match")
    _valid_password(password, "The password")

    service = UserAdminService(UserRepository(session), passwords)
    if service.exists(email):
        raise CliError("An account with this email already exists; nothing was changed")
    try:
        user = service.create_account(name, email, password, role)
    except ConflictError:
        raise CliError("An account with this email already exists; nothing was changed") from None
    session.commit()
    _record(args.command, "ok", account_id=user.id)
    out(f"Created {label} id={user.id} email={user.email}")


def _enroll_factor(
    service: UserAdminService,
    administrator: User,
    settings: CliSettings,
    session: Session,
    out: Callable[[str], None],
) -> None:
    key = settings.mfa_master_key
    if key is None:
        raise CliError("MFA_MASTER_KEY is not set for this command; nothing was changed")
    provisioned = service.enroll_factor(administrator, key.get_secret_value().encode("utf-8"))
    if provisioned is None:
        raise CliError("This administrator already has a second factor; reset it first")
    session.commit()  # what is shown below is what is stored
    uri, secret = provisioned
    _record("admin-mfa-enroll", "ok", account_id=administrator.id)
    out(f"Enrolled the second factor of administrator id={administrator.id}")
    out(f"Provisioning URI (shown once): {uri}")
    out(f"Secret, Base32 (shown once): {secret}")


def _manage_administrator(
    args: argparse.Namespace,
    session: Session,
    passwords: PasswordService,
    stdin: TextIO,
    prompt_password: Callable[[str], str],
    out: Callable[[str], None],
    settings: CliSettings,
) -> None:
    """Reset, disable, enable or sign out one administrator. Nothing is printed but its id, except
    that `admin-mfa-enroll` shows the provisioning data of the factor, once."""
    email = _valid_email(args.email, "--email")
    service = UserAdminService(UserRepository(session), passwords)
    administrator = service.find_administrator(email)
    if administrator is None:
        raise CliError(NO_ADMINISTRATOR)
    if args.command == "admin-reset-password":
        if args.password_stdin:
            password = stdin.readline().rstrip("\r\n")
        else:
            password = prompt_password("New password: ")
            if prompt_password("Repeat password: ") != password:
                raise CliError("The passwords do not match")
        _valid_password(password, "The password")
        changed = service.reset_password(administrator, password)
    elif args.command == "admin-disable":
        changed = service.disable(administrator)
    elif args.command == "admin-enable":
        changed = service.enable(administrator)
    elif args.command == "admin-mfa-enroll":
        _enroll_factor(service, administrator, settings, session, out)
        return
    elif args.command == "admin-mfa-reset":
        changed = service.reset_factor(administrator)
    else:
        changed = service.revoke_sessions(administrator)
    if not changed:
        raise CliError(NO_ADMINISTRATOR)  # deleted meanwhile
    session.commit()
    _record(args.command, "ok", account_id=administrator.id)
    out(f"{ADMIN_ACTIONS[args.command]} administrator id={administrator.id}")


def _manage_eligibility(
    args: argparse.Namespace, session: Session, stdin: TextIO, out: Callable[[str], None]
) -> None:
    """Approve or revoke student accounts. All or nothing: a refusal changes nothing and names the
    lines of a batch, never an email."""
    try:
        if args.emails_stdin:
            entries = parse_batch(stdin.read())
        else:
            entries = [(1, str(args.email).strip().lower())]
        service = StudentEligibilityService(StudentEligibilityRepository(session))
        if args.command == "approve-student":
            result = service.approve(entries)
        else:
            result = service.revoke(entries)
    except EligibilityRefused as exc:
        where = f" (lines {', '.join(map(str, exc.lines))})" if args.emails_stdin else ""
        raise CliError(f"{exc}{where}") from None
    session.commit()
    _record(args.command, "ok", count=result.changed)
    if result.changed == 0:
        out(f"Nothing was changed: {result.unchanged} account(s) already in that state")
    else:
        out(
            f"{ELIGIBILITY_ACTIONS[args.command]} {result.changed} student account(s); "
            f"{result.unchanged} already in that state"
        )


def _seed(
    settings: CliSettings,
    session: Session,
    passwords: PasswordService,
    env: Mapping[str, str],
    out: Callable[[str], None],
) -> None:
    if settings.app_env not in SEED_ALLOWED_ENVIRONMENTS:
        raise CliError(f"seed is disabled when APP_ENV={settings.app_env}")

    values = {name: env.get(name) for name in SEED_VARIABLES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise CliError("Missing seed variables: " + ", ".join(missing))

    teacher_email = _valid_email(str(values["SEED_TEACHER_EMAIL"]), "SEED_TEACHER_EMAIL")
    student_email = _valid_email(str(values["SEED_STUDENT_EMAIL"]), "SEED_STUDENT_EMAIL")
    if teacher_email == student_email:
        raise CliError("SEED_TEACHER_EMAIL and SEED_STUDENT_EMAIL must differ")
    teacher_password = _valid_password(
        str(values["SEED_TEACHER_PASSWORD"]), "SEED_TEACHER_PASSWORD"
    )
    student_password = _valid_password(
        str(values["SEED_STUDENT_PASSWORD"]), "SEED_STUDENT_PASSWORD"
    )

    service = UserAdminService(UserRepository(session), passwords)
    plan = (
        ("teacher", "Demo Teacher", teacher_email, teacher_password, UserRole.TEACHER),
        ("student", "Demo Student", student_email, student_password, UserRole.STUDENT),
    )
    created = 0
    for label, name, email, password, role in plan:
        if service.exists(email):
            out(f"Skipped {label}: an account with this email already exists")
            continue
        user = service.create_account(name, email, password, role)
        created += 1
        out(f"Created {label} id={user.id}")
    session.commit()
    _record("seed", "ok", count=created)


THRESHOLD_PASSED_EXIT_CODE = 3


def _usage_report(
    args: argparse.Namespace,
    settings: CliSettings,
    session: Session,
    out: Callable[[str], None],
) -> int:
    try:
        prices = parse_prices(settings.llm_usage_prices)
    except ValueError as exc:
        raise CliError(str(exc)) from None
    today = datetime.now(UTC).date()
    first_shown = today - timedelta(days=args.days - 1)
    # The monthly threshold needs the whole month even when fewer days are shown.
    since = min(first_shown, today.replace(day=1))
    records = LLMUsageRepository(session).list_since(datetime.combine(since, time(), UTC))
    report = build_report(
        records,
        prices,
        today=today,
        daily_attempts_limit=settings.llm_usage_daily_attempts_limit,
        monthly_cost_limit_usd=settings.llm_usage_monthly_cost_limit_usd,
        by_purpose=True,
    )
    out(
        "day model backend calls failures requests latency_avg/max_ms tokens_in/out "
        "unmeasured estimated_usd purpose"
    )
    for row in report.rows:
        if row.day < first_shown:
            continue
        requests = f"{row.attempts}"
        if row.calls_without_attempts:
            requests += f"+{row.calls_without_attempts}_uncounted"
        cost = "unknown" if row.estimated_cost_usd is None else f"{row.estimated_cost_usd:.4f}"
        out(
            f"{row.day} {row.model} {row.backend} {row.calls} {row.failures} {requests} "
            f"{row.latency_avg_ms}/{row.latency_max_ms} {row.input_tokens}/{row.output_tokens} "
            f"{row.unmeasured_calls} {cost} {row.purpose}"
        )
    for note in report.notes:
        out(f"note: {note}")
    out("note: costs are estimates from configured prices, not a bill")
    for breach in report.breaches:
        out(f"THRESHOLD: {breach}")
    return THRESHOLD_PASSED_EXIT_CODE if report.breaches else 0


def _usage_purge(settings: CliSettings, session: Session, out: Callable[[str], None]) -> None:
    days = settings.llm_usage_retention_days
    deleted = LLMUsageRepository(session).delete_before(datetime.now(UTC) - timedelta(days=days))
    session.commit()
    _record("llm-usage-purge", "ok", count=deleted)
    out(f"deleted {deleted} usage records older than {days} days")


def run(
    argv: list[str],
    *,
    settings: CliSettings,
    session_factory: sessionmaker[Session],
    passwords: PasswordService,
    env: Mapping[str, str],
    stdin: TextIO,
    prompt_password: Callable[[str], str],
    out: Callable[[str], None],
    err: Callable[[str], None],
) -> int:
    """Execute one command and return the process exit code (argparse errors exit with 2)."""
    args = build_parser().parse_args(argv)
    _recorded.set(False)
    session = session_factory()
    try:
        if args.command in ACCOUNT_COMMANDS:
            _create_account(args, session, passwords, stdin, prompt_password, out)
        elif args.command in ADMIN_ACTIONS:
            _manage_administrator(args, session, passwords, stdin, prompt_password, out, settings)
        elif args.command in ELIGIBILITY_ACTIONS:
            _manage_eligibility(args, session, stdin, out)
        elif args.command == "llm-usage-report":
            return _usage_report(args, settings, session, out)
        elif args.command == "llm-usage-purge":
            _usage_purge(settings, session, out)
        else:
            _seed(settings, session, passwords, env, out)
        return 0
    except CliError as exc:
        _record(args.command, "refused")  # before the rollback, which can itself fail
        session.rollback()
        err(f"Error: {exc}")
        return 1
    except BaseException:  # an interrupt included
        _record(args.command, "failed")
        raise
    finally:
        session.close()


def main(argv: list[str] | None = None) -> int:
    with _operator_log():
        return _main(sys.argv[1:] if argv is None else argv)


def _known_command(arguments: list[str]) -> str:
    """The command name for a refused command line; anything else typed there is not repeated."""
    known = {
        *ACCOUNT_COMMANDS,
        *ADMIN_ACTIONS,
        *ELIGIBILITY_ACTIONS,
        *DATABASE_COMMANDS,
        *OTHER_COMMANDS,
    }
    return arguments[0] if arguments and arguments[0] in known else "unknown"


def _main(arguments: list[str]) -> int:
    try:
        args = build_parser().parse_args(arguments)
    except SystemExit as exc:
        if exc.code:  # not `--help`
            _record(_known_command(arguments), "refused")
        raise
    command = str(args.command)
    try:
        return _execute(args, command, arguments)
    except BaseException:  # settings files, engine or an interrupt: never without its line
        _record(command, "failed")
        raise


def _execute(args: argparse.Namespace, command: str, arguments: list[str]) -> int:
    if command in DATABASE_COMMANDS:
        from app.db_admin.commands import run_database_command

        return run_database_command(
            args,
            print,
            lambda message: print(message, file=sys.stderr),
            lambda result: _record(command, result),
        )
    try:
        settings = load_cli_settings()
    except ConfigurationError as exc:
        _record(command, "refused")
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    # Seed variables: backend/.env (host use) below backend/.env.cli, both below the environment.
    env = {k: v for k, v in dotenv_values(".env").items() if v is not None}
    env.update({k: v for k, v in dotenv_values(".env.cli").items() if v is not None})
    env.update(os.environ)
    engine = create_db_engine(
        settings.cli_database_url.get_secret_value(), settings.db_connect_timeout_seconds
    )
    try:
        return run(
            arguments,
            settings=settings,
            session_factory=create_session_factory(engine),
            passwords=PasswordService(),
            env=env,
            stdin=sys.stdin,
            prompt_password=getpass.getpass,
            out=print,
            err=lambda message: print(message, file=sys.stderr),
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
