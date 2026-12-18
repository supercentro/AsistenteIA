"""The guard and audit objects of the CLI database role (change `operator-audit-and-cli-guard`).

Declared once: `db-grants` creates them in the same transaction as the privileges, because only it
knows the role names, and `db-verify` compares the live catalog with these declarations.

* `operator_guard_users` refuses, for the CLI role, any change of an account that is not an
  administrator, a lower token version and a second-factor generation that goes back.
* `operator_audit_users`, `operator_audit_eligibility` and `operator_audit_usage_purge` record what
  the CLI role writes (the last two: the eligibility of students and the purge of usage), by
  command or by direct statement. They are SECURITY DEFINER with a fixed search path; only the
  names of the changed columns are kept, never a value.

A role that owns the tables (the migrator) or the database administrator can remove all of this:
the guards protect against the CLI credential, not against them.
"""

from dataclasses import dataclass
from typing import Final

from app.db_admin.names import RoleNames
from app.db_admin.sql import quote_ident, quote_literal

AUDIT_TABLE: Final = "operator_audit_events"
SEARCH_PATH: Final = "pg_catalog, pg_temp"

_GUARD_BODY: Final = """
BEGIN
    IF OLD.role IS DISTINCT FROM 'admin' THEN
        RAISE EXCEPTION 'operator guard: only administrator accounts may be changed'
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF NEW.token_version < OLD.token_version THEN
        RAISE EXCEPTION 'operator guard: the token version cannot go back'
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF NEW.mfa_generation IS DISTINCT FROM OLD.mfa_generation AND (
        NEW.mfa_generation = -abs(OLD.mfa_generation)
        OR NEW.mfa_generation = abs(coalesce(OLD.mfa_generation, 0)) + 1
    ) IS NOT TRUE THEN
        RAISE EXCEPTION 'operator guard: the second factor generation cannot go back'
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    RETURN NEW;
END
"""

_AUDIT_USERS_BODY: Final = """
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO public.operator_audit_events (db_role, operation, account_id, account_role)
        VALUES (session_user, 'insert', NEW.id, NEW.role::text);
    ELSE
        INSERT INTO public.operator_audit_events (db_role, operation, account_id, changed_columns)
        SELECT session_user, 'update', NEW.id, coalesce(
            array_agg(n.key::varchar ORDER BY n.key)
                FILTER (WHERE n.value IS DISTINCT FROM o.value),
            '{}')
        FROM jsonb_each(to_jsonb(NEW)) AS n
        JOIN jsonb_each(to_jsonb(OLD)) AS o ON o.key = n.key;
    END IF;
    RETURN NULL;
END
"""

_AUDIT_ELIGIBILITY_BODY: Final = """
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO public.operator_audit_events (db_role, operation, account_id, account_role)
        VALUES (session_user, 'eligibility_add', NEW.student_id, 'student');
    ELSE
        INSERT INTO public.operator_audit_events (db_role, operation, account_id, account_role)
        VALUES (session_user, 'eligibility_del', OLD.student_id, 'student');
    END IF;
    RETURN NULL;
END
"""

_AUDIT_PURGE_BODY: Final = """
BEGIN
    INSERT INTO public.operator_audit_events (db_role, operation, row_count)
    SELECT session_user, 'purge_usage', count(*) FROM removed;
    RETURN NULL;
END
"""


@dataclass(frozen=True)
class GuardFunction:
    name: str
    body: str
    security_definer: bool


@dataclass(frozen=True)
class GuardTrigger:
    """A trigger named as its function; it fires only for the CLI role."""

    name: str
    table: str
    timing: str  # "BEFORE UPDATE", "AFTER INSERT OR UPDATE" ...
    level: str  # "ROW" or "STATEMENT"
    referencing: str = ""

    def definition(self, names: RoleNames) -> str:
        """The statement as `pg_get_triggerdef` prints it under `search_path = pg_catalog`."""
        referencing = f"REFERENCING {self.referencing} " if self.referencing else ""
        return (
            f"CREATE TRIGGER {self.name} {self.timing} ON public.{self.table} {referencing}"
            f"FOR EACH {self.level} WHEN ((CURRENT_USER = {quote_literal(names.cli)}::name)) "
            f"EXECUTE FUNCTION public.{self.name}()"
        )


FUNCTIONS: Final = (
    GuardFunction("operator_guard_users", _GUARD_BODY, security_definer=False),
    GuardFunction("operator_audit_users", _AUDIT_USERS_BODY, security_definer=True),
    GuardFunction("operator_audit_usage_purge", _AUDIT_PURGE_BODY, security_definer=True),
    GuardFunction("operator_audit_eligibility", _AUDIT_ELIGIBILITY_BODY, security_definer=True),
)

TRIGGERS: Final = (
    GuardTrigger("operator_guard_users", "users", "BEFORE UPDATE", "ROW"),
    GuardTrigger("operator_audit_users", "users", "AFTER INSERT OR UPDATE", "ROW"),
    GuardTrigger(
        "operator_audit_eligibility",
        "student_metrics_eligibility",
        "AFTER INSERT OR DELETE",
        "ROW",
    ),
    GuardTrigger(
        "operator_audit_usage_purge",
        "llm_usage_events",
        "AFTER DELETE",
        "STATEMENT",
        referencing="OLD TABLE AS removed",
    ),
)


def guard_statements(names: RoleNames) -> list[str]:
    """Create or replace everything, without an exclusive lock on the tables.

    The triggers are ENABLE ALWAYS: a replica session setting cannot switch them off. Running this
    again enables a disabled one.
    """
    statements: list[str] = []
    runtime = ", ".join(quote_ident(role) for role in names.runtime())
    for function in FUNCTIONS:
        qualified = f"public.{function.name}()"
        mode = "DEFINER" if function.security_definer else "INVOKER"
        statements.append(
            f"CREATE OR REPLACE FUNCTION {qualified} RETURNS trigger LANGUAGE plpgsql "
            f"SECURITY {mode} SET search_path = {SEARCH_PATH} "
            f"AS $operator${function.body}$operator$"
        )
        statements.append(f"REVOKE ALL ON FUNCTION {qualified} FROM PUBLIC, {runtime}")
    for trigger in TRIGGERS:
        definition = trigger.definition(names)
        statements.append(definition.replace("CREATE TRIGGER", "CREATE OR REPLACE TRIGGER", 1))
        statements.append(
            f"ALTER TABLE public.{trigger.table} ENABLE ALWAYS TRIGGER {trigger.name}"
        )
    return statements
