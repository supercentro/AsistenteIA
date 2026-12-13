"""db-verify and the operator guard objects (change `operator-audit-and-cli-guard`, PR-2)."""

import psycopg
import pytest

from app.db_admin.errors import DbAdminError
from app.db_admin.grants import apply_grants
from app.db_admin.verify import Finding, verify
from tests.db_admin_support import Cluster
from tests.db_admin_support import cluster as cluster  # noqa: F401  (fixture)
from tests.db_admin_support import scratch_database as scratch_database  # noqa: F401  (fixture)
from tests.db_roles_support import own_database as own_database

FUNCTION = "public.operator_guard_users()"
NOOP = "RETURNS trigger LANGUAGE plpgsql {extra} AS 'BEGIN RETURN NEW; END'"


def findings(cluster: Cluster, database: str) -> list[Finding]:
    return verify(cluster.migrator_url(database), cluster.passwords, names=cluster.names)


DRIFTS = {
    "missing trigger": ["DROP TRIGGER operator_guard_users ON users"],
    "missing function": [f"DROP FUNCTION {FUNCTION} CASCADE"],
    "disabled": ["ALTER TABLE users DISABLE TRIGGER operator_audit_users"],
    "replica only": ["ALTER TABLE users ENABLE REPLICA TRIGGER operator_guard_users"],
    "altered body": [
        f"CREATE OR REPLACE FUNCTION {FUNCTION} "
        + NOOP.format(extra="SET search_path = pg_catalog, pg_temp")
    ],
    "security mode": [f"ALTER FUNCTION {FUNCTION} SECURITY DEFINER"],
    "search path": [f"ALTER FUNCTION {FUNCTION} SET search_path = public"],
    "owner": [f"ALTER FUNCTION {FUNCTION} OWNER TO {{admin}}"],
    "executable by public": [f"GRANT EXECUTE ON FUNCTION {FUNCTION} TO PUBLIC"],
    "executable by cli": [f"GRANT EXECUTE ON FUNCTION {FUNCTION} TO {{cli}}"],
    "other condition": [
        "DROP TRIGGER operator_guard_users ON users",
        "CREATE TRIGGER operator_guard_users BEFORE UPDATE ON users FOR EACH ROW "
        f"WHEN (current_user = 'nobody') EXECUTE FUNCTION {FUNCTION}",
    ],
    "other events": [
        "DROP TRIGGER operator_audit_users ON users",
        "CREATE TRIGGER operator_audit_users AFTER UPDATE ON users FOR EACH ROW "
        "EXECUTE FUNCTION public.operator_audit_users()",
    ],
    "wrong table": [
        "CREATE TRIGGER operator_guard_users BEFORE UPDATE ON subjects FOR EACH ROW "
        f"EXECUTE FUNCTION {FUNCTION}"
    ],
    "extra trigger": [
        f"CREATE TRIGGER other BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION {FUNCTION}"
    ],
    "rule that silences the audit": [
        "CREATE RULE quiet AS ON INSERT TO operator_audit_events DO INSTEAD NOTHING"
    ],
    "not always enabled": ["ALTER TABLE users ENABLE TRIGGER operator_guard_users"],
    "extra overload": [
        "CREATE FUNCTION public.operator_guard_users(x integer) RETURNS integer "
        "LANGUAGE sql AS 'SELECT x'"
    ],
}


@pytest.mark.parametrize("drift", sorted(DRIFTS))
def test_verify_reports_every_drift_of_a_guard_object(
    cluster: Cluster, own_database: str, drift: str
) -> None:
    assert findings(cluster, own_database) == []
    with cluster.admin_connection(own_database) as conn:
        row = conn.execute("SELECT current_user").fetchone()
        assert row is not None
        for sql in DRIFTS[drift]:
            conn.execute(sql.replace("{admin}", str(row[0])).replace("{cli}", cluster.names.cli))

    assert any(NAMED[drift] in found.detail for found in findings(cluster, own_database))


NAMED = {
    "missing trigger": "operator_guard_users",
    "missing function": "operator_guard_users",
    "disabled": "operator_audit_users",
    "replica only": "operator_guard_users",
    "altered body": "operator_guard_users",
    "security mode": "operator_guard_users",
    "search path": "operator_guard_users",
    "owner": "operator_guard_users",
    "executable by public": "operator_guard_users",
    "executable by cli": "operator_guard_users",
    "other condition": "operator_guard_users",
    "other events": "operator_audit_users",
    "wrong table": "operator_guard_users",
    "extra trigger": "other",
    "rule that silences the audit": "quiet",
    "not always enabled": "operator_guard_users",
    "extra overload": "operator_guard_users",
}


def test_the_guards_still_act_under_replica_session_settings(
    cluster: Cluster, own_database: str
) -> None:
    with cluster.admin_connection(own_database) as conn:
        conn.execute("SET session_replication_role = replica")
        conn.execute(f'SET ROLE "{cluster.names.cli}"')
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE users SET password_hash = 'taken'")


def test_a_guard_that_cannot_be_installed_rolls_the_grants_back(
    cluster: Cluster, own_database: str
) -> None:
    with cluster.admin_connection(own_database) as conn:
        row = conn.execute("SELECT current_user").fetchone()
        assert row is not None
        conn.execute(f"ALTER FUNCTION {FUNCTION} OWNER TO {row[0]}")
        conn.execute(f'REVOKE DELETE ON llm_usage_events FROM "{cluster.names.cli}"')

    with pytest.raises(DbAdminError):
        apply_grants(cluster.migrator_url(own_database), names=cluster.names)

    with cluster.admin_connection(own_database) as conn:
        granted = conn.execute(
            "SELECT has_table_privilege(%s, 'llm_usage_events', 'DELETE')", (cluster.names.cli,)
        ).fetchone()
    assert granted == (False,)


def test_grants_repair_a_disabled_and_an_altered_guard(cluster: Cluster, own_database: str) -> None:
    with cluster.admin_connection(own_database) as conn:
        for name in ("disabled", "altered body"):
            conn.execute(DRIFTS[name][0])

    apply_grants(cluster.migrator_url(own_database), names=cluster.names)

    assert findings(cluster, own_database) == []
