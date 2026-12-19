#!/usr/bin/env bash
# Task 13.2 (backup) and the owner's requirement of 2026-12-19: a verified restore in a disposable environment.
# Same steps as the project's update scripts (dump -Fc, roles, per-table fingerprint, SHA-256 in two folders, restore into a disposable
# cluster, fingerprint equality) with ONE deliberate difference: the owner's application is NOT stopped. The dump is a single
# consistent snapshot taken in a read-only session; the fingerprint is taken before and after it, and the proof counts only if both agree
# (nobody wrote in between). Writes nothing to the owner's database; prints counts and digests only, no row content.
set -u -o pipefail
export MSYS_NO_PATHCONV=1
B1="$(cygpath -m "$USERPROFILE")/Backups/AsistenteIA"; B2="$(cygpath -m "$USERPROFILE")/Backups/AsistenteIA-copy2"
DBC=asistenteia-db-1; STAMP=$(date -u +%Y%m%dT%H%M%SZ); N="asistenteia_stageB_$STAMP"; T="eav-restore-$STAMP"; NET="eav-restore-net-$STAMP"
FP_SQL="SELECT format('SELECT %L, count(*), md5(coalesce(string_agg(to_jsonb(t)::text, chr(10) ORDER BY to_jsonb(t)::text), %L)) FROM public.%I t', relname, '', relname) FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r' AND relname <> 'operator_audit_events' ORDER BY relname \gexec"
RO='default_transaction_read_only=on'
die() { echo "FAIL $*"; exit 1; }
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else die "$2"; fi; }
fingerprint() { printf '%s\n' "$FP_SQL" | docker exec -i -e PGOPTIONS="-c $RO" "$DBC" psql -X -q -U asistente -d asistenteia -At -v ON_ERROR_STOP=1 | sort; }
cleanup() { docker rm -f -v "$T" >/dev/null 2>&1; docker network rm "$NET" >/dev/null 2>&1; }
trap cleanup EXIT
[ -d "$B1" ] && [ -d "$B2" ] || die "backup folders missing"
[ ! -e "$B1/$N.dump" ] || die "name taken"
echo "## backup $N"
before=$(fingerprint) || die "fingerprint before"; printf '%s\n' "$before" > "$B1/$N.fingerprint.txt"
docker exec -e PGOPTIONS="-c $RO" "$DBC" pg_dump -U asistente -d asistenteia -Fc > "$B1/$N.dump"; ok $? "dump (read-only session)"
docker exec -e PGOPTIONS="-c $RO" "$DBC" pg_dumpall -U asistente --globals-only > "$B1/${N}_globals.sql"; ok $? "roles"
after=$(fingerprint) || die "fingerprint after"
[ "$before" = "$after" ]; ok $? "nothing was written between the fingerprints, so the dump matches them"
( cd "$B1" && sha256sum "$N.dump" "${N}_globals.sql" "$N.fingerprint.txt" > "$N.sha256" ) || die "checksums"
for f in "$N.dump" "${N}_globals.sql" "$N.fingerprint.txt" "$N.sha256"; do [ ! -e "$B2/$f" ] && cp "$B1/$f" "$B2/$f" || die "copy of $f"; done
( cd "$B1" && sha256sum -c --quiet "$N.sha256" ) && ( cd "$B2" && sha256sum -c --quiet "$N.sha256" ); ok $? "checksums match in both folders"
echo "size: $(wc -c < "$B1/$N.dump") bytes; tables fingerprinted: $(printf '%s\n' "$before" | wc -l)"
docker run --rm -v "$B1:/backup:ro" pgvector/pgvector:0.8.7-pg15 pg_restore --list "/backup/$N.dump" >/dev/null; ok $? "pg_restore --list reads the dump"
echo "## restore proof in a disposable cluster (internal network, no published port, memory only)"
docker network create --internal --label eav.restore=1 "$NET" >/dev/null; ok $? "isolated network"
docker run -d --name "$T" --label eav.restore=1 --network "$NET" -e POSTGRES_DB=postgres -e POSTGRES_USER=asistente -e POSTGRES_PASSWORD="$(python -c 'import secrets;print(secrets.token_urlsafe(24))')" --tmpfs /var/lib/postgresql/data -v "$B1:/backup:ro" pgvector/pgvector:0.8.7-pg15 >/dev/null; ok $? "cluster"
for i in $(seq 1 60); do docker exec "$T" pg_isready -h 127.0.0.1 -U asistente >/dev/null 2>&1 && break; sleep 1; done
docker exec "$T" pg_isready -h 127.0.0.1 -U asistente >/dev/null; ok $? "cluster ready"
docker exec "$T" psql -X -q -U asistente -d postgres -f "/backup/${N}_globals.sql" >/dev/null 2>&1; ok $? "roles restored"
docker exec "$T" pg_restore -U asistente -d postgres --create --exit-on-error "/backup/$N.dump"; ok $? "restore"
restored=$(printf '%s\n' "$FP_SQL" | docker exec -i "$T" psql -X -q -U asistente -d asistenteia -At -v ON_ERROR_STOP=1 | sort)
[ "$restored" = "$before" ]; ok $? "restored data equals the database, table by table (count and digest)"
echo "revision of the restored copy: $(docker exec "$T" psql -X -q -U asistente -d asistenteia -At -c 'select version_num from alembic_version')"
cleanup; trap - EXIT
[ -z "$(docker ps -aq --filter label=eav.restore=1)" ] && [ -z "$(docker network ls -q --filter label=eav.restore=1)" ]; ok $? "the disposable cluster and its network are removed"
echo "BACKUP AND RESTORE PROOF DONE: $N"
