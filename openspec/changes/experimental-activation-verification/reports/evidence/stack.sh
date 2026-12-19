#!/usr/bin/env bash
# Disposable verification stack of change experimental-activation-verification (stage A). Kept outside the repository.
#   stack.sh up                 create the stack (own network, temporary database, substitute LLM and embedder)
#   stack.sh flags <name>...    recreate ONLY the api and the frontend with exactly these switches on (none = all off)
#   stack.sh cli <args>         run `python -m app.cli <args>` under the CLI database role (stdin passes through)
#   stack.sh sql "<query>"      read a query as the superuser of the DISPOSABLE cluster (never the owner's)
#   stack.sh status | env       what exists / the non-secret facts of the run
#   stack.sh down               remove everything that carries the label of the run
# Switch names: activity topics signals recommendations preferences questions practice history progress adaptive metering dashboard
# Nothing here touches the owner's stack: no `asistenteia-*` container, no port 5173, 8000, 5442 or 5434.
set -u -o pipefail
export MSYS_NO_PATHCONV=1
LOCAL="$(cygpath -m "$USERPROFILE")/AsistenteIA-local"; BASE=$(cd -P -- "$LOCAL/eav/runs" && pwd -P)
. "$LOCAL/cleanup-0016.sh" || { echo "cleanup helper missing"; exit 1; }
TAG=e291c64; API_IMG=asistenteia-eav-api:$TAG; WORKER_IMG=asistenteia-eav-worker:$TAG; WEB_IMG=asistenteia-eav-frontend:$TAG
DB_IMG=pgvector/pgvector:0.8.7-pg15; API_PORT=${EAV_API_PORT:-18000}; WEB_PORT=${EAV_WEB_PORT:-15173}
die() { echo "FAIL $*"; exit 1; }
cur() { [ -f "$LOCAL/eav/current" ] && cat "$LOCAL/eav/current"; }
need_run() { ID=$(cur); [ -n "$ID" ] && safe_run_dir "$BASE/$ID" || die "no current run"; RUN="$BASE/$ID"; RUNW=$(cygpath -m "$RUN"); S=${ID#run.}; NET="eav-net-$S"; }

flag_pair() {  # short name -> "BACKEND_VAR|VITE_VAR" (either may be empty)
  case "$1" in
    activity) echo "TEACHER_ACTIVITY_ENABLED|VITE_TEACHER_ACTIVITY_ENABLED";;
    topics) echo "TEACHER_TOPICS_ENABLED|VITE_TEACHER_TOPICS_ENABLED";;
    signals) echo "TEACHER_SIGNALS_ENABLED|VITE_TEACHER_SIGNALS_ENABLED";;
    recommendations) echo "|VITE_TEACHER_RECOMMENDATIONS_ENABLED";;
    preferences) echo "STUDENT_PREFERENCES_ENABLED|VITE_STUDENT_PREFERENCES_ENABLED";;
    questions) echo "PRACTICE_QUESTIONS_ENABLED|VITE_PRACTICE_QUESTIONS_ENABLED";;
    practice) echo "STUDENT_PRACTICE_ENABLED|VITE_STUDENT_PRACTICE_ENABLED";;
    history) echo "PRACTICE_HISTORY_ENABLED|VITE_PRACTICE_HISTORY_ENABLED";;
    progress) echo "LEARNING_PROGRESS_ENABLED|VITE_LEARNING_PROGRESS_ENABLED";;
    adaptive) echo "ADAPTIVE_RECOMMENDATIONS_ENABLED|VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED";;
    metering) echo "LLM_USAGE_METERING_ENABLED|";;
    dashboard) echo "LLM_USAGE_DASHBOARD_ENABLED|VITE_LLM_USAGE_DASHBOARD_ENABLED";;
    *) return 1;;
  esac
}
ALL="activity topics signals recommendations preferences questions practice history progress adaptive metering dashboard"

write_envs() {  # api.env and web.env from base + the requested switches (all others false)
  local on=" $* " name pair b v
  . "$RUN/secrets.env"
  { cat "$RUN/api.base.env"; } > "$RUN/api.env"; : > "$RUN/web.env"
  echo "VITE_API_URL=http://localhost:$API_PORT/api/v1" >> "$RUN/web.env"
  for name in $ALL; do
    pair=$(flag_pair "$name"); b=${pair%%|*}; v=${pair##*|}; val=false; case "$on" in *" $name "*) val=true;; esac
    [ -n "$b" ] && echo "$b=$val" >> "$RUN/api.env"
    [ -n "$v" ] && echo "$v=$val" >> "$RUN/web.env"
  done
  for name in $*; do flag_pair "$name" >/dev/null || die "unknown switch $name"; done
}

start_app() {  # api and frontend only; the database, the worker and the relays are not touched
  need_run
  docker rm -f -v "eav-api-$S" "eav-web-$S" >/dev/null 2>&1
  docker run -d --label "reh.run=$ID" --name "eav-api-$S" --network "$NET" --network-alias api --env-file "$RUNW/api.env" "$API_IMG" >/dev/null || die "api start"
  docker run -d --label "reh.run=$ID" --name "eav-web-$S" --network "$NET" --network-alias web --env-file "$RUNW/web.env" "$WEB_IMG" >/dev/null || die "frontend start"
  for i in $(seq 1 60); do
    code=$(docker run --rm --network "$NET" --entrypoint python "$API_IMG" -c "import urllib.request as u;print(u.urlopen('http://api:8000/api/v1/health',timeout=3).status)" 2>/dev/null)
    [ "$code" = 200 ] && break; sleep 1
  done
  [ "$code" = 200 ] || { docker logs "eav-api-$S" 2>&1 | tail -5 | cut -c1-200; die "api did not become healthy"; }
  echo "PASS api healthy; frontend started; switches on: ${*:-none}"
}

relay() {  # published port -> container:port inside the internal network; the relay only forwards bytes
  local name=$1 port=$2 target=$3 inner=$4
  docker run -d --label "reh.run=$ID" --name "$name" -p "127.0.0.1:$port:$inner" --entrypoint python "$API_IMG" -c "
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
    try: u=socket.create_connection(('$target',$inner),timeout=5)
    except OSError: c.close(); continue
    threading.Thread(target=pipe,args=(c,u),daemon=True).start(); threading.Thread(target=pipe,args=(u,c),daemon=True).start()
" >/dev/null || die "relay $name"
  docker network connect --alias "$name" "$NET" "$name" || die "relay network"
}

case "${1:-}" in
up)
  [ -z "$(cur)" ] || die "a run already exists ($(cur)); stack.sh down first"
  for p in $API_PORT $WEB_PORT; do python -c "import socket,sys;s=socket.socket();s.bind(('127.0.0.1',$p))" 2>/dev/null || die "port $p is taken"; done
  for p in $API_PORT $WEB_PORT; do case "$p" in 5173|8000|5442|5434) die "port $p belongs to the owner's stack";; esac; done
  for im in $API_IMG $WORKER_IMG $WEB_IMG $DB_IMG; do docker image inspect "$im" >/dev/null 2>&1 || die "image $im missing"; done
  RUN=$(mktemp -d "$BASE/run.XXXXXX") || die "run dir"; ID=${RUN##*/}; RUNW=$(cygpath -m "$RUN"); S=${ID#run.}; NET="eav-net-$S"; echo "$ID" > "$LOCAL/eav/current"
  docker network ls --format '{{.Name}}' | grep -qx "$NET" && die "network name taken"
  python - "$(cygpath -m "$RUN")/secrets.env" <<'PY'
import secrets,sys
names=["PG_PASSWORD","DB_MIGRATOR_PASSWORD","DB_APP_PASSWORD","DB_WORKER_PASSWORD","DB_CLI_PASSWORD","JWT_SECRET","MFA_MASTER_KEY"]
open(sys.argv[1],"w").write("".join(f"{n}={secrets.token_hex(24)}\n" for n in names))
PY
  . "$RUN/secrets.env"
  docker network create --internal --label "reh.run=$ID" "$NET" >/dev/null || die "network"
  docker run -d --label "reh.run=$ID" --name "eav-db-$S" --network "$NET" --network-alias db -e POSTGRES_USER=asistente -e POSTGRES_DB=postgres -e POSTGRES_PASSWORD="$PG_PASSWORD" --tmpfs /var/lib/postgresql/data "$DB_IMG" >/dev/null || die "db"
  for i in $(seq 1 60); do docker exec "eav-db-$S" pg_isready -h 127.0.0.1 -U asistente >/dev/null 2>&1 && break; sleep 1; done
  docker exec "eav-db-$S" pg_isready -h 127.0.0.1 -U asistente >/dev/null || die "db not ready"
  echo "PASS isolated network and temporary database"
  U() { echo "postgresql+psycopg://$1:$2@db:5432/$3"; }
  cat > "$RUN/admin.env" <<EOT
ADMIN_DATABASE_URL=$(U asistente "$PG_PASSWORD" postgres)
DB_MIGRATOR_PASSWORD=$DB_MIGRATOR_PASSWORD
DB_APP_PASSWORD=$DB_APP_PASSWORD
DB_WORKER_PASSWORD=$DB_WORKER_PASSWORD
DB_CLI_PASSWORD=$DB_CLI_PASSWORD
EOT
  { echo "MIGRATION_DATABASE_URL=$(U asistente_migrator "$DB_MIGRATOR_PASSWORD" asistenteia)"; grep -E '^DB_.*_PASSWORD=' "$RUN/admin.env"; } > "$RUN/migrate.env"
  { echo "CLI_DATABASE_URL=$(U asistente_cli "$DB_CLI_PASSWORD" asistenteia)"; echo "MFA_MASTER_KEY=$MFA_MASTER_KEY"; } > "$RUN/cli.env"
  cat > "$RUN/api.base.env" <<EOT
APP_ENV=test
LOG_LEVEL=INFO
DATABASE_URL=$(U asistente_app "$DB_APP_PASSWORD" asistenteia)
CORS_ORIGINS=http://localhost:$WEB_PORT
JWT_SECRET=$JWT_SECRET
MFA_MASTER_KEY=$MFA_MASTER_KEY
LLM_BACKEND=fake
EMBEDDER_BACKEND=fake
REGISTER_RATE_LIMIT=1000/minute
LOGIN_RATE_LIMIT=1000/minute
CHAT_RATE_LIMIT=1000/minute
UPLOAD_RATE_LIMIT=1000/minute
PRACTICE_GENERATION_RATE_LIMIT=1000/minute
PRACTICE_SAVE_RATE_LIMIT=1000/minute
ACCOUNT_DELETE_RATE_LIMIT=1000/minute
EOT
  cat > "$RUN/worker.env" <<EOT
APP_ENV=test
LOG_LEVEL=INFO
DATABASE_URL=$(U asistente_worker "$DB_WORKER_PASSWORD" asistenteia)
EMBEDDER_BACKEND=fake
EOT
  # The image entrypoint starts a temporary server before the real one: retry until the real one answers.
  for i in 1 2 3 4 5 6 7 8 9 10; do
    out=$(docker run --rm --label "reh.run=$ID" --network "$NET" --env-file "$RUNW/admin.env" "$API_IMG" python -m app.cli db-bootstrap --database asistenteia 2>&1) && { ok_boot=1; break; }; sleep 3
  done
  [ "${ok_boot:-0}" = 1 ] || { echo "$out" | tail -6 | sed -E 's#(://[^:]+:)[^@ ]+@#\1***@#g' | cut -c1-220; die "bootstrap"; }
  echo "PASS roles and database created by db-bootstrap"
  docker run --rm --label "reh.run=$ID" --network "$NET" --env-file "$RUNW/migrate.env" "$API_IMG" python -m app.cli db-migrate 2>&1 | grep -E "Running upgrade|result=" | tail -2 | cut -c1-120
  docker run --rm --label "reh.run=$ID" --network "$NET" --env-file "$RUNW/migrate.env" "$API_IMG" python -m app.cli db-verify >/dev/null 2>&1 || die "db-verify"
  echo "PASS migrated to head and db-verify clean"
  docker run -d --label "reh.run=$ID" --name "eav-worker-$S" --network "$NET" --env-file "$RUNW/worker.env" "$WORKER_IMG" >/dev/null || die "worker"
  write_envs; start_app
  relay "eav-relay-api-$S" "$API_PORT" api 8000
  relay "eav-relay-web-$S" "$WEB_PORT" web 5173
  for i in $(seq 1 60); do curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$API_PORT/api/v1/health" | grep -q 200 && break; sleep 1; done
  curl -s -o /dev/null -w 'api via relay: %{http_code}\n' "http://127.0.0.1:$API_PORT/api/v1/health"
  for i in $(seq 1 90); do curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$WEB_PORT/" | grep -q 200 && break; sleep 1; done
  curl -s -o /dev/null -w 'frontend via relay: %{http_code}\n' "http://127.0.0.1:$WEB_PORT/"
  echo "run $ID ready"
  ;;
flags) shift; need_run; write_envs "$@"; start_app "$@";;
cli) shift; need_run; docker run --rm -i --network "$NET" --env-file "$RUNW/cli.env" "$API_IMG" python -m app.cli "$@";;
sql) need_run; . "$RUN/secrets.env"; docker exec -i "eav-db-$S" psql -X -q -U asistente -d asistenteia -At -F '|' -v ON_ERROR_STOP=1 -c "$2";;
env) need_run; echo "run=$ID net=$NET api=http://127.0.0.1:$API_PORT web=http://127.0.0.1:$WEB_PORT"; echo "images: $API_IMG $WORKER_IMG $WEB_IMG"; grep -E '_ENABLED=true' "$RUN/api.env" | sort | tr '\n' ' '; echo;;
status) ID=$(cur); echo "run: ${ID:-none}"; docker ps -a --filter "label=reh.run" --format '{{.Names}} {{.Status}}'; docker network ls --filter "label=reh.run" --format '{{.Name}}';;
down)
  ID=$(cur); [ -n "$ID" ] || die "no current run"; safe_run_dir "$BASE/$ID" || die "unsafe run dir"
  remove_labelled "$ID"
  ( cd -P -- "$BASE/$ID" && safe_run_dir "$PWD" && rm -f -- ./secrets.env ./admin.env ./migrate.env ./cli.env ./api.base.env ./api.env ./web.env ./web.base.env ./compose.experimental.override.yml ./worker.env ./world.json ./fixture.json ./.smoke-state.json && cd .. && rmdir -- "$ID" ) || die "run dir not removed"
  rm -f -- "$LOCAL/eav/current"
  echo "PASS removed run $ID: containers, network and its files"
  ;;
*) sed -n 2,10p "$0"; exit 1;;
esac
