#!/usr/bin/env bash
# Read-only state of the owner's stack (task 3.1 and 10.4 of experimental-activation-verification).
# Prints no row content: counts and digests only, container ids and start times, switch values, purge hash.
#   bash eav/state.sh > state-before.txt
set -u -o pipefail
export MSYS_NO_PATHCONV=1
PURGE="$(cygpath -m "$LOCALAPPDATA")/AsistenteIA/audit-purge"
# the audit events (written by the purge) are left out; llm_usage_events ignores `purpose` as in 0017.
psqlro() { docker exec -i asistenteia-db-1 psql -X -q -U asistente -d asistenteia -At -v ON_ERROR_STOP=1 "$@"; }
echo "## containers (name id started status)"
for c in asistenteia-db-1 asistenteia-backend-1 asistenteia-worker-1 asistenteia-frontend-1 asistenteia-postgres; do
  docker inspect -f '{{.Name}} {{.Id}} {{.State.StartedAt}} {{.State.Status}}' "$c" 2>&1 | cut -c1-150
done
echo "## ports"; docker ps --format '{{.Names}} {{.Ports}}' | grep asistenteia | cut -c1-120
echo "## revision"; psqlro -c "select version_num from alembic_version"
echo "## fingerprints (table|rows|digest)"
psqlro -c "set default_transaction_read_only=on" >/dev/null
tables=$(psqlro -c "set default_transaction_read_only=on; select relname from pg_class where relnamespace='public'::regnamespace and relkind='r' order by relname" | grep -v '^SET$')
for t in $tables; do
  case "$t" in alembic_version|operator_audit_events) continue;; esac
  x=''; [ "$t" = llm_usage_events ] && x=purpose
  psqlro -c "set default_transaction_read_only=on; select '$t', count(*), md5(coalesce(string_agg((to_jsonb(t) - '$x')::text, chr(10) order by (to_jsonb(t) - '$x')::text), '')) from public.\"$t\" t" | grep -v '^SET$'
done
echo "## switches in the three application containers (names and values only)"
for c in asistenteia-backend-1 asistenteia-worker-1 asistenteia-frontend-1; do
  v=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$c" | grep -E '_ENABLED=|^LLM_BACKEND=' | sed "s/^/$c /" | sort); [ -n "$v" ] && echo "$v" || echo "$c: no *_ENABLED variable and no LLM_BACKEND set (defaults: every switch off, gemini)"
done
echo "## audit purge (hashes)"; sha256sum "$PURGE/config.json" "$PURGE/audit_purge_runner.py" | cut -c1-20,66-200
echo "## accounts by role and domain (no addresses)"
psqlro -c "set default_transaction_read_only=on; select role, split_part(email,'@',2), count(*) from users group by 1,2 order by 1,2" | grep -v '^SET$'
