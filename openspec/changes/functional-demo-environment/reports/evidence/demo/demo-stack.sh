#!/usr/bin/env bash
# Functional demo environment (change functional-demo-environment): an isolated, disposable copy of the synthetic [PRUEBA] scenario with
# four closed weeks of history. Nothing here writes to, stops or restarts the owner's stack; the only access to it is ONE read-only dump.
#   demo-stack.sh build     create everything and start it (database, copy, purge, spread, demo logins, services, checks)
#   demo-stack.sh admin     optional: create a DEMO administrator with its own MFA and switch the dashboard on (secret goes to the demo file only)
#   demo-stack.sh status | stop | start | down        (down removes containers, network, volume and every demo file)
#   demo-stack.sh relays    recreate only the two port relays (services, data and sessions of the database are untouched)
# Ports (loopback only): web 15173, API 18000. Never 5173, 8000, 5442 or 5434. No provider key, no outgoing network (internal network + relays).
# Reusable: `down` then `build` again recomputes the four weeks from the last closed Sunday.
set -u -o pipefail
export MSYS_NO_PATHCONV=1
HERE="$(cd "$(dirname "$0")" && pwd)"
LOCAL="$(cygpath -m "$USERPROFILE")/AsistenteIA-local"; P="eav-demo${DEMO_NAME:+-$DEMO_NAME}"  # DEMO_NAME lets a second, independent demo run beside the first
LABEL="purpose=$P"; DEMO="$LOCAL/$P"
CODE="$(cygpath -m "${DEMO_CODE_ROOT:-$(cd "$HERE" && git rev-parse --show-toplevel)}")"  # the repository root (also after the change is archived)
[ -d "$CODE/backend/app" ] || { echo "FAIL $CODE/backend/app not found (set DEMO_CODE_ROOT)"; exit 1; }
API_PORT=${DEMO_API_PORT:-18000}; WEB_PORT=${DEMO_WEB_PORT:-15173}; SOURCE_DB=${DEMO_SOURCE_DB:-asistenteia-db-1}
API_IMG=${DEMO_API_IMAGE:-asistenteia-backend:latest}; WORKER_IMG=${DEMO_WORKER_IMAGE:-asistenteia-worker:latest}; WEB_IMG=${DEMO_WEB_IMAGE:-asistenteia-frontend:latest}
DB_IMG=pgvector/pgvector:0.8.7-pg15
MIGRATE_IMG=${DEMO_MIGRATE_IMAGE:-asistenteia-migrate:0019-candidate}  # carries the Alembic revisions up to 0019 (the application image is older)
NET=$P-net; VOL=$P-db; DB=$P-db; API=$P-api; WORKER=$P-worker; WEB=$P-web; RELAY_API=$P-relay-api; RELAY_WEB=$P-relay-web
ALL="activity topics signals recommendations preferences questions practice history progress adaptive metering dashboard"
die() { echo "FAIL $*"; exit 1; }
flag_pair() { case "$1" in
  activity) echo "TEACHER_ACTIVITY_ENABLED|VITE_TEACHER_ACTIVITY_ENABLED";; topics) echo "TEACHER_TOPICS_ENABLED|VITE_TEACHER_TOPICS_ENABLED";;
  signals) echo "TEACHER_SIGNALS_ENABLED|VITE_TEACHER_SIGNALS_ENABLED";; recommendations) echo "|VITE_TEACHER_RECOMMENDATIONS_ENABLED";;
  preferences) echo "STUDENT_PREFERENCES_ENABLED|VITE_STUDENT_PREFERENCES_ENABLED";; questions) echo "PRACTICE_QUESTIONS_ENABLED|VITE_PRACTICE_QUESTIONS_ENABLED";;
  practice) echo "STUDENT_PRACTICE_ENABLED|VITE_STUDENT_PRACTICE_ENABLED";; history) echo "PRACTICE_HISTORY_ENABLED|VITE_PRACTICE_HISTORY_ENABLED";;
  progress) echo "LEARNING_PROGRESS_ENABLED|VITE_LEARNING_PROGRESS_ENABLED";; adaptive) echo "ADAPTIVE_RECOMMENDATIONS_ENABLED|VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED";;
  metering) echo "LLM_USAGE_METERING_ENABLED|";; dashboard) echo "LLM_USAGE_DASHBOARD_ENABLED|VITE_LLM_USAGE_DASHBOARD_ENABLED";; esac; }
U() { echo "postgresql+psycopg://$1:$2@db:5432/$3"; }
sql() { docker exec -i "$DB" psql -X -q -U asistente -d asistenteia -v ON_ERROR_STOP=1 "$@"; }
CM=(-v "$CODE/backend/app:/app/app:ro")  # an array: the path holds spaces

write_envs() {  # api.env and web.env; $@ = switches on
  local on=" $* " name pair b v val
  . "$DEMO/secrets.env"
  { cat <<EOT
APP_ENV=development
LOG_LEVEL=INFO
DATABASE_URL=$(U asistente_app "$DB_APP_PASSWORD" asistenteia)
CORS_ORIGINS=http://localhost:$WEB_PORT
JWT_SECRET=$JWT_SECRET
MFA_MASTER_KEY=$MFA_MASTER_KEY
LLM_BACKEND=fake
ALLOW_FAKE_LLM=true
GOOGLE_API_KEY=demo-placeholder-not-a-key
EMBEDDER_BACKEND=local
EMBEDDING_MODEL_PATH=/opt/models/paraphrase-multilingual-MiniLM-L12-v2
HF_HUB_OFFLINE=1
TRANSFORMERS_OFFLINE=1
LOGIN_RATE_LIMIT=120/minute
REGISTER_RATE_LIMIT=120/minute
CHAT_RATE_LIMIT=120/minute
UPLOAD_RATE_LIMIT=120/minute
PRACTICE_GENERATION_RATE_LIMIT=60/minute
PRACTICE_SAVE_RATE_LIMIT=120/minute
EOT
  } > "$DEMO/api.env"
  { echo "VITE_API_URL=http://localhost:$API_PORT/api/v1"; echo "CHOKIDAR_USEPOLLING=true"; } > "$DEMO/web.env"
  for name in $ALL; do
    pair=$(flag_pair "$name"); b=${pair%%|*}; v=${pair##*|}; val=false; case "$on" in *" $name "*) val=true;; esac
    [ -n "$b" ] && echo "$b=$val" >> "$DEMO/api.env"; [ -n "$v" ] && echo "$v=$val" >> "$DEMO/web.env"
  done
  cat > "$DEMO/worker.env" <<EOT
APP_ENV=development
LOG_LEVEL=INFO
DATABASE_URL=$(U asistente_worker "$DB_WORKER_PASSWORD" asistenteia)
EMBEDDER_BACKEND=local
EMBEDDING_MODEL_PATH=/opt/models/paraphrase-multilingual-MiniLM-L12-v2
HF_HUB_OFFLINE=1
TRANSFORMERS_OFFLINE=1
EOT
}
switches_on() { grep -E '=true$' "$DEMO/web.env" 2>/dev/null | sed 's/^VITE_//;s/_ENABLED=true//' | tr '[:upper:]' '[:lower:]' | tr '\n' ' '; }
DEFAULT_ON="activity topics signals recommendations preferences questions practice history progress adaptive metering"

relay() {  # published loopback port -> container:port in the internal network (only forwards bytes)
  local name=$1 port=$2 target=$3 inner=$4
  docker run -d --label $LABEL --name "$name" -p "127.0.0.1:$port:$inner" --entrypoint python "$API_IMG" -c "
import socket,threading
def pipe(a,b):
    try:
        while (d:=a.recv(65536)): b.sendall(d)
    except OSError: pass
    finally:
        for s in (a,b):
            try: s.close()
            except OSError: pass
srv=socket.socket(); srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); srv.bind(('0.0.0.0',$inner)); srv.listen(128)
while True:
    c,_=srv.accept()
    try: u=socket.create_connection(('$target',$inner),timeout=5); u.settimeout(None)  # the timeout is for connecting only; left on the socket it cut every idle connection (Vite HMR) and reloaded the page every 30 s
    except OSError: c.close(); continue
    threading.Thread(target=pipe,args=(c,u),daemon=True).start(); threading.Thread(target=pipe,args=(u,c),daemon=True).start()
" >/dev/null || die "relay $name"
  docker network connect --alias "$name" "$NET" "$name" || die "relay network $name"
}

start_app() {
  docker rm -f -v "$API" "$WEB" "$WORKER" $RELAY_API $RELAY_WEB >/dev/null 2>&1
  docker run -d --label $LABEL --name "$WORKER" --network "$NET" --env-file "$DEMO/worker.env" "${CM[@]}" "$WORKER_IMG" >/dev/null || die "worker"
  docker run -d --label $LABEL --name "$API" --network "$NET" --network-alias api --env-file "$DEMO/api.env" "${CM[@]}" "$API_IMG" >/dev/null || die "api"
  docker run -d --label $LABEL --name "$WEB" --network "$NET" --network-alias web --env-file "$DEMO/web.env" -v "$CODE/frontend:/app" -v /app/node_modules "$WEB_IMG" >/dev/null || die "frontend"
  for i in $(seq 1 90); do
    code=$(docker run --rm --network "$NET" --entrypoint python "$API_IMG" -c "import urllib.request as u;print(u.urlopen('http://api:8000/api/v1/health',timeout=3).status)" 2>/dev/null); [ "$code" = 200 ] && break; sleep 2
  done
  [ "${code:-}" = 200 ] || { docker logs "$API" 2>&1 | tail -5 | cut -c1-200; die "api did not become healthy"; }
  relay $RELAY_API "$API_PORT" api 8000; relay $RELAY_WEB "$WEB_PORT" web 5173
  for i in $(seq 1 90); do curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$WEB_PORT/" | grep -q 200 && break; sleep 2; done
  echo "api via relay $(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$API_PORT/api/v1/health"), frontend via relay $(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$WEB_PORT/")"
}

case "${1:-}" in
build)
  for p in $API_PORT $WEB_PORT; do case "$p" in 5173|8000|5442|5434) die "port $p belongs to the owner's stack";; esac; python -c "import socket;s=socket.socket();s.bind(('127.0.0.1',$p))" 2>/dev/null || die "port $p is taken"; [ -z "$(docker ps -q --filter publish=$p)" ] || die "port $p is published by a container"; done
  for im in $API_IMG $WORKER_IMG $WEB_IMG $DB_IMG $MIGRATE_IMG; do docker image inspect "$im" >/dev/null 2>&1 || die "image $im missing"; done
  docker inspect "$SOURCE_DB" >/dev/null 2>&1 || die "source database container $SOURCE_DB not found"
  [ -z "$(docker ps -aq --filter label=$LABEL)" ] && [ -z "$(docker volume ls -q --filter name=^$VOL$)" ] && [ ! -e "$DEMO/secrets.env" ] || die "a demo already exists: demo-stack.sh down first"
  mkdir -p "$DEMO"
  python - "$DEMO/secrets.env" <<'PY'
import secrets,sys
names=["PG_PASSWORD","DB_MIGRATOR_PASSWORD","DB_APP_PASSWORD","DB_WORKER_PASSWORD","DB_CLI_PASSWORD","JWT_SECRET","MFA_MASTER_KEY"]
open(sys.argv[1],"w").write("".join(f"{n}={secrets.token_hex(24)}\n" for n in names)+"DEMO_PASSWORD=Demo-"+secrets.token_urlsafe(12)+"\n")
PY
  . "$DEMO/secrets.env"
  printf "POSTGRES_USER=asistente\nPOSTGRES_DB=postgres\nPOSTGRES_PASSWORD=%s\n" "$PG_PASSWORD" > "$DEMO/db.env"
  docker network create --internal --label $LABEL "$NET" >/dev/null || die "network"
  docker volume create --label $LABEL "$VOL" >/dev/null || die "volume"
  docker run -d --label $LABEL --name "$DB" --network "$NET" --network-alias db --env-file "$DEMO/db.env" -v "$VOL:/var/lib/postgresql/data" "$DB_IMG" >/dev/null || die "db"
  for i in $(seq 1 60); do docker exec "$DB" pg_isready -h 127.0.0.1 -U asistente >/dev/null 2>&1 && break; sleep 1; done
  docker exec "$DB" pg_isready -h 127.0.0.1 -U asistente >/dev/null || die "db not ready"
  { echo "ADMIN_DATABASE_URL=$(U asistente "$PG_PASSWORD" postgres)"; grep -E '^DB_.*_PASSWORD=' "$DEMO/secrets.env"; } > "$DEMO/admin.env"
  { echo "MIGRATION_DATABASE_URL=$(U asistente_migrator "$DB_MIGRATOR_PASSWORD" asistenteia)"; grep -E '^DB_.*_PASSWORD=' "$DEMO/secrets.env"; } > "$DEMO/migrate.env"
  write_envs $DEFAULT_ON
  for i in 1 2 3 4 5 6 7 8 9 10; do
    out=$(docker run --rm --network "$NET" --env-file "$DEMO/admin.env" "${CM[@]}" "$API_IMG" python -m app.cli db-bootstrap --database asistenteia 2>&1) && { ok=1; break; }; sleep 3
  done
  [ "${ok:-0}" = 1 ] || { echo "$out" | tail -4 | sed -E 's#(://[^:]+:)[^@ ]+@#\1***@#g' | cut -c1-200; die "bootstrap"; }
  docker run --rm --network "$NET" --env-file "$DEMO/migrate.env" "$MIGRATE_IMG" python -m app.cli db-migrate 2>&1 | grep -E "result=" | tail -1 | cut -c1-100
  docker run --rm --network "$NET" --env-file "$DEMO/migrate.env" "$MIGRATE_IMG" python -m app.cli db-verify >/dev/null 2>&1 || die "db-verify"
  echo "PASS isolated database created, migrated to head, verified"
  [ "$SOURCE_DB" != "$DB" ] || die "source and target are the same"
  docker exec -e PGOPTIONS="-c default_transaction_read_only=on" "$SOURCE_DB" pg_dump -U asistente -d asistenteia --data-only --no-owner --no-privileges -Fc --exclude-table=alembic_version \
    | docker exec -i "$DB" pg_restore -U asistente -d asistenteia --data-only --disable-triggers --no-owner --single-transaction || die "data copy"
  echo "PASS data copied through a read-only session (no file written)"
  sql -f - < "$HERE/purge.sql" | tail -1 || die "purge"
  ANCHOR=$(python -c "from datetime import datetime,timedelta,timezone as z;t=(datetime.now(z.utc)-timedelta(hours=1)).date();print(t-timedelta(days=t.weekday()+1))")
  echo "four weeks that ended before $ANCHOR (UTC Sunday)"
  for salt in demo1 demo2 demo3 demo4 demo5 demo6 demo7 demo8 demo9; do
    if sql -v anchor="$ANCHOR" -v salt="$salt" -f - < "$HERE/spread.sql" > "$DEMO/spread.out" 2> "$DEMO/spread.err"; then echo "PASS spread with salt $salt"; cat "$DEMO/spread.out"; spread_ok=1; break; fi
  done
  [ "${spread_ok:-0}" = 1 ] || { tail -3 "$DEMO/spread.err"; die "no salt satisfied the rules"; }
  rm -f "$DEMO/spread.err"
  # demo logins: ONE new password for the 14 synthetic accounts (not the operational ones), hashed by the application itself
  HASH=$(printf '%s' "$DEMO_PASSWORD" | docker run --rm -i --network none "${CM[@]}" "$API_IMG" python -c "import sys;from app.core.security import PasswordService;print(PasswordService().hash(sys.stdin.read()))") || die "hash"
  [ -n "$HASH" ] || die "empty hash"
  printf "update users set password_hash = '%s', token_version = token_version + 1;\n" "$HASH" | sql || die "demo logins"
  { echo "Demo environment (disposable). Web http://localhost:$WEB_PORT  API http://localhost:$API_PORT/api/v1"
    echo "Password of every demo account: $DEMO_PASSWORD"
    echo "Accounts: teacher01@seed.example.com (Bases de Datos), teacher02@seed.example.com (Inteligencia Artificial), student01..student12@seed.example.com"; } > "$DEMO/demo-credentials.txt"
  echo "PASS demo logins set (file: $DEMO/demo-credentials.txt, outside any repository)"
  start_app
  echo "switches on: $(switches_on)"
  echo "DEMO READY"
  ;;
admin)
  . "$DEMO/secrets.env" || die "no demo"
  { echo "CLI_DATABASE_URL=$(U asistente_cli "$DB_CLI_PASSWORD" asistenteia)"; echo "MFA_MASTER_KEY=$MFA_MASTER_KEY"; } > "$DEMO/cli.env"
  printf '%s\n' "$DEMO_PASSWORD" | docker run --rm -i --network "$NET" --env-file "$DEMO/cli.env" "${CM[@]}" "$API_IMG" python -m app.cli create-admin --email demo-admin@seed.example.com --name "Administrador demo" --password-stdin 2>&1 | tail -1 | cut -c1-120
  docker run --rm --network "$NET" --env-file "$DEMO/cli.env" "${CM[@]}" "$API_IMG" python -m app.cli admin-mfa-enroll --email demo-admin@seed.example.com > "$DEMO/admin-mfa.txt" 2>&1 || die "enroll"
  { echo "Demo administrator: demo-admin@seed.example.com with the same demo password; TOTP enrolment (demo only, disposable):"; grep -E 'otpauth|[Ss]ecret' "$DEMO/admin-mfa.txt"; } >> "$DEMO/demo-credentials.txt"; rm -f "$DEMO/admin-mfa.txt"
  write_envs $DEFAULT_ON dashboard; start_app; echo "switches on: $(switches_on)"
  ;;
start) [ -e "$DEMO/secrets.env" ] || die "no demo"; start_app;;
relays) [ -e "$DEMO/secrets.env" ] || die "no demo"
  docker rm -f -v $RELAY_API $RELAY_WEB >/dev/null 2>&1
  relay $RELAY_API "$API_PORT" api 8000; relay $RELAY_WEB "$WEB_PORT" web 5173
  for i in $(seq 1 30); do curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$WEB_PORT/" | grep -q 200 && break; sleep 1; done
  echo "relays recreated (the services and the data are untouched): api via relay $(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$API_PORT/api/v1/health"), frontend via relay $(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$WEB_PORT/")";;
stop) docker rm -f -v "$API" "$WEB" "$WORKER" $RELAY_API $RELAY_WEB >/dev/null 2>&1; echo "services stopped (database and volume kept)";;
status) docker ps -a --filter label=$LABEL --format '{{.Names}} {{.Status}}'; docker volume ls --filter label=$LABEL --format 'volume {{.Name}}';;
down)
  docker rm -f -v $(docker ps -aq --filter label=$LABEL) >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1; docker volume rm "$VOL" >/dev/null 2>&1
  [ -d "$DEMO" ] && rm -rf "$DEMO"
  left=$(docker ps -aq --filter label=$LABEL | wc -l)$(docker volume ls -q --filter label=$LABEL | wc -l)$(docker network ls -q --filter label=$LABEL | wc -l)
  if [ "$left" = 000 ] && [ ! -e "$DEMO" ]; then echo "PASS the demo is removed: containers, network, volume and files"; else echo "FAIL something of the demo is left (containers/volumes/networks: $left)"; exit 1; fi
  ;;
*) sed -n 2,10p "$0"; exit 1;;
esac
