"""`db-audit-purge`: delete expired operator audit records (change `operator-audit-and-cli-guard`).

The period is a constant, not a setting: no configuration file can shorten or extend it. Only the
migrator can run it, as no runtime role has any privilege on the table. The deletion and its own
record are one transaction.
"""

from typing import Final

from app.db_admin.connection import check_identity, connect
from app.db_admin.names import DEFAULT_NAMES, RoleNames
from app.db_admin.sql import raw

AUDIT_RETENTION_DAYS: Final = 365


def purge_audit(migrator_url: str, *, names: RoleNames = DEFAULT_NAMES) -> int:
    """Delete the records older than the retention; return how many."""
    with connect(migrator_url, autocommit=False, lock_timeout_ms=10_000) as conn:
        check_identity(conn, names.migrator, "db-audit-purge")
        deleted = conn.execute(
            raw(
                "DELETE FROM public.operator_audit_events "
                "WHERE occurred_at < now() - make_interval(days => %s)"
            ),
            (AUDIT_RETENTION_DAYS,),
        ).rowcount
        conn.execute(
            raw(
                "INSERT INTO public.operator_audit_events (db_role, operation, row_count) "
                "VALUES (session_user, 'purge_audit', %s)"
            ),
            (deleted,),
        )
        conn.commit()
        return deleted
