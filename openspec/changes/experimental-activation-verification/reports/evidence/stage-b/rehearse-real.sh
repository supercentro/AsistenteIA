#!/usr/bin/env bash
# Task 13.20 (B0-c): rehearse the stage B sequence against the REAL compose files of the owner, on a TEMPORARY project
# (own database volume, own network, own env files with disposable secrets, the substitute model, other host ports).
# Never touches the owner's project `asistenteia`, its volume, its ports (5173, 8000, 5442, 5434) or its env files' values.
# Owner's stack: read only (state.sh and the purge `--status`), before and after, and compared.
# Run from eav/stage-b of the harness. Output goes to the console; the caller keeps it as evidence.
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")"; E="$(cd .. && pwd)"
LOCAL="$(cygpath -m "$USERPROFILE")/AsistenteIA-local"; BASE=$(cd -P -- "$E/runs" && pwd -P)
. "$LOCAL/cleanup-0016.sh"
PURGE_DIR="$(cygpath -m "$LOCALAPPDATA")/AsistenteIA/audit-purge"
MAIN=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8-sig'))['project_directory'])" "$PURGE_DIR/config.json")
MAIN=$(cygpath -m "$MAIN"); OWNER_PROJECT=asistenteia
[ -f "$MAIN/docker-compose.yml" ] && [ -f "$LOCAL/compose.upgrade.override.yml" ] || { echo "FAIL owner's compose files not found"; exit 1; }
PYEXE="$(cygpath -m "$USERPROFILE")/AppData/Roaming/uv/python/cpython-3.12-windows-x86_64-none/python.exe"
owner_state() { bash ../state.sh 2>&1 | grep -vE '^## audit purge' ; "$PYEXE" "$PURGE_DIR/audit_purge_runner.py" --config "$PURGE_DIR/config.json" --status 2>&1; powershell.exe -NoProfile -Command "Get-ScheduledTask -TaskName 'AsistenteIA audit purge' | ForEach-Object { \$i = Get-ScheduledTaskInfo \$_; \"task: \$(\$_.State) last=\$(\$i.LastRunTime) result=\$(\$i.LastTaskResult) next=\$(\$i.NextRunTime)\" }"; sha256sum "$PURGE_DIR/config.json" "$PURGE_DIR/audit_purge_runner.py" | cut -c1-20,66-200; }
echo "## 1. owner's stack before (read only)"; owner_state > "$E/results/real-owner-before.txt"; grep -E "^/asistenteia|^task:|^last success" "$E/results/real-owner-before.txt" | cut -c1-140
OWNER_IDS_BEFORE=$(for c in asistenteia-db-1 asistenteia-backend-1 asistenteia-worker-1 asistenteia-frontend-1; do docker inspect -f '{{.Id}}' $c | cut -c1-12; done | tr '\n' ' ')
# ---- the temporary run
RUN=$(mktemp -d "$BASE/run.XXXXXX"); ID=${RUN##*/}; RUN_DIR=$(cygpath -m "$RUN"); S=${ID#run.}; P="eavreal${S,,}"
[ "$P" != "$OWNER_PROJECT" ] && [[ "$P" =~ ^eavreal[a-z0-9]{6}$ ]] || { echo "FAIL bad project name"; exit 1; }
for p in 18100 15273; do python -c "import socket;s=socket.socket();s.bind(('127.0.0.1',$p))" 2>/dev/null || { echo "FAIL port $p is taken"; exit 1; }; done
python - "$RUN_DIR" "$P" <<'PY'
import secrets, sys
d, p = sys.argv[1], sys.argv[2]
pw = {n: secrets.token_hex(24) for n in ("PG", "MIG", "APP", "WRK", "CLI", "JWT", "MFA")}
U = lambda u, w, db: f"postgresql+psycopg://{u}:{w}@db:5432/{db}"
roles = f"DB_MIGRATOR_PASSWORD={pw['MIG']}\nDB_APP_PASSWORD={pw['APP']}\nDB_WORKER_PASSWORD={pw['WRK']}\nDB_CLI_PASSWORD={pw['CLI']}\n"
files = {
 "env.db": f"POSTGRES_USER=asistente\nPOSTGRES_DB=postgres\nPOSTGRES_PASSWORD={pw['PG']}\n",
 "env.roles": f"ADMIN_DATABASE_URL={U('asistente', pw['PG'], 'postgres')}\n" + roles,
 "env.migrate": f"MIGRATION_DATABASE_URL={U('asistente_migrator', pw['MIG'], 'asistenteia')}\n" + roles,
 "env.cli": f"CLI_DATABASE_URL={U('asistente_cli', pw['CLI'], 'asistenteia')}\nMFA_MASTER_KEY={pw['MFA']}\n",
 "env.api": "APP_ENV=test\nLOG_LEVEL=INFO\nDATABASE_URL=" + U('asistente_app', pw['APP'], 'asistenteia') + f"\nCORS_ORIGINS=http://localhost:15273\nJWT_SECRET={pw['JWT']}\nMFA_MASTER_KEY={pw['MFA']}\nLLM_BACKEND=fake\nEMBEDDER_BACKEND=fake\n" + "".join(f"{n}_RATE_LIMIT=1000/minute\n" for n in ("REGISTER", "LOGIN", "CHAT", "UPLOAD", "PRACTICE_GENERATION", "PRACTICE_SAVE", "ACCOUNT_DELETE")),
 "env.worker": "APP_ENV=test\nLOG_LEVEL=INFO\nDATABASE_URL=" + U('asistente_worker', pw['WRK'], 'asistenteia') + "\nEMBEDDER_BACKEND=fake\n",
 "env.web": "VITE_API_URL=http://localhost:18100/api/v1\n",
}
for name, text in files.items():
    open(f"{d}/{name}", "w", encoding="utf-8", newline="\n").write(text)
open(f"{d}/rehearsal.override.yml", "w", encoding="utf-8", newline="\n").write(f"""# Rehearsal override of run {p}: images of the owner's stack (read only use), disposable env files, other ports, the substitute model.
services:
  db:        {{ env_file: !override ["{d}/env.db"], ports: !reset [] }}
  bootstrap: {{ image: asistenteia-bootstrap:latest, env_file: !override ["{d}/env.roles"] }}
  migrate:   {{ image: asistenteia-migrate:0019-candidate, env_file: !override ["{d}/env.migrate"] }}
  cli:       {{ image: asistenteia-cli:0019-candidate, env_file: !override ["{d}/env.cli"] }}
  backend:   {{ image: asistenteia-backend:latest, env_file: !override ["{d}/env.api"], ports: !override ["127.0.0.1:18100:8000"], environment: {{ EMBEDDER_BACKEND: fake }} }}
  worker:    {{ image: asistenteia-worker:latest, env_file: !override ["{d}/env.worker"] }}
  frontend:  {{ image: asistenteia-frontend:latest, env_file: !override ["{d}/env.web"], ports: !override ["127.0.0.1:15273:5173"] }}
""")
PY
export PROJECT="$P" PROJECT_DIR="$MAIN" COMPOSE_FILES="$MAIN/docker-compose.yml|$LOCAL/compose.upgrade.override.yml|$RUN_DIR/rehearsal.override.yml"
CF=(-p "$P" --project-directory "$MAIN" -f "$MAIN/docker-compose.yml" -f "$LOCAL/compose.upgrade.override.yml" -f "$RUN_DIR/rehearsal.override.yml")
cleanup() { docker rm -f "eav-loader-$P" >/dev/null 2>&1 || true; docker compose "${CF[@]}" --profile cli down -v --remove-orphans >/dev/null 2>&1 || true
  ( cd -P -- "$RUN" 2>/dev/null && safe_run_dir "$PWD" && rm -f -- ./env.db ./env.roles ./env.migrate ./env.cli ./env.api ./env.worker ./env.web ./rehearsal.override.yml ./compose.experimental.override.yml ./leftover.override.yml ./fixture.json ./mfa.env ./ratelimit.override.yml ./incidents.log ./fixture-nototp.json ./fixture-bad.json ./.smoke-state.json ./out && cd .. && rmdir -- "$ID" ) || echo "NOTE run dir $ID left for inspection"; }
trap cleanup EXIT
echo "## 2. temporary project $P from the owner's compose files (db volume, network and containers are its own)"
docker compose "${CF[@]}" config --quiet && echo "PASS the merged compose configuration is valid"
for try in 1 2 3; do docker compose "${CF[@]}" up -d --no-build 2>&1 | grep -E "Error|error|exited|unhealthy" | head -3 && sleep 5; docker compose "${CF[@]}" ps -q backend | grep -q . && break; done
for i in $(seq 1 120); do [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:18100/api/v1/health)" = 200 ] && break; sleep 1; done
[ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:18100/api/v1/health)" = 200 ] || { echo "FAIL temporary api not healthy"; docker compose "${CF[@]}" logs --tail 15 backend migrate bootstrap 2>&1 | sed -E 's#(://[^:]+:)[^@ ]+@#\1***@#g' | cut -c1-200; exit 1; }
echo "PASS the temporary project is up: services $(docker compose "${CF[@]}" ps --services --status running | sort | tr '\n' ' ')"
echo "## 3. bind mounts: the temporary containers mount the same sources as the owner's"
for svc in backend worker frontend; do
  mine=$(docker inspect -f '{{range .Mounts}}{{if eq .Type "bind"}}{{.Source}} -> {{.Destination}} rw={{.RW}}{{println}}{{end}}{{end}}' "$P-$svc-1" | sort)
  owner=$(docker inspect -f '{{range .Mounts}}{{if eq .Type "bind"}}{{.Source}} -> {{.Destination}} rw={{.RW}}{{println}}{{end}}{{end}}' "asistenteia-$svc-1" | sort)
  [ "$mine" = "$owner" ] && echo "PASS $svc bind mounts identical: $(echo "$mine" | sed 's#.*/AsistenteIA-upg-wt#.../AsistenteIA-upg-wt#' | tr '\n' ';')" || { echo "FAIL $svc mounts differ"; echo "temp: $mine"; echo "owner: $owner"; exit 1; }
done
echo "## 4. the owner's env files (names and switch values only, no secret is printed)"
for f in backend/.env backend/.env.worker frontend/.env backend/.env.db backend/.env.roles backend/.env.migrate backend/.env.cli; do
  if [ -f "$MAIN/$f" ]; then echo "present $f: $(wc -l < "$MAIN/$f") lines; $(grep -E '_ENABLED=|^LLM_BACKEND=' "$MAIN/$f" | tr '\n' ' ')"; else echo "absent  $f"; fi; done
echo "## 5. synthetic world and the sequence"
python seed_min.py "$RUN_DIR/fixture.json" "$(cygpath -m "$E")/material/transacciones.pdf" http://127.0.0.1:18100/api/v1 -- docker compose "${CF[@]}" --profile cli run --rm --no-deps -T cli
export OVERRIDE="$RUN_DIR/compose.experimental.override.yml" HEALTH_URL=http://127.0.0.1:18100/api/v1/health GUARD_CONTAINERS="$P-db-1 $P-worker-1" REAL_DB_CONTAINER="$P-db-1" RUN_DIR
export SMOKE_API=http://127.0.0.1:18100/api/v1 SMOKE_WEB=http://127.0.0.1:15273 SMOKE_FIXTURE="$RUN_DIR/fixture.json" SMOKE_STATE="$RUN_DIR/.smoke-state.json"
export SMOKE_CALLS_CMD="bash $PWD/calls-rehearsal-real.sh" CALLS_SCRIPT="$PWD/calls-rehearsal-real.sh" CHECKSUMS="$PWD/rehearsal-real-checksums.txt"
sha256sum activate-switch.sh rollback.sh critical-rollback.sh owner-admin-setup.sh smoke_b.py calls-rehearsal-real.sh sequence.sh second_api.py seed_min.py > rehearsal-real-checksums.txt
# the owner's key file, rehearsed with the disposable key of this run (copied without printing it); a login limit of 10/minute for the 429 check
grep '^MFA_MASTER_KEY=' "$RUN_DIR/env.api" > "$RUN_DIR/mfa.env"; export MFA_ENV_FILE="$RUN_DIR/mfa.env"
printf 'services:\n  backend:\n    environment:\n      LOGIN_RATE_LIMIT: "10/minute"\n' > "$RUN_DIR/ratelimit.override.yml"
export RATELIMIT_OVERRIDE="$RUN_DIR/ratelimit.override.yml" SMOKE_CORS_ORIGIN=http://localhost:15273
bash sequence.sh
echo "## 5b. temporary second API with the substitute model (task 13.21), rehearsed on the temporary project only"
python - "$RUN_DIR/fixture.json" <<'PY' | docker compose "${CF[@]}" --profile cli run --rm --no-deps -T cli approve-student --emails-stdin | tail -1
import json, sys
print("\n".join(u["email"] for u in json.load(open(sys.argv[1], encoding="utf-8"))["users"]["students"]))
PY
sqlp() { docker exec -i "$P-db-1" psql -X -q -U asistente -d asistenteia -At -v ON_ERROR_STOP=1 -c "$1"; }
MSG0=$(sqlp "select count(*) from messages"); USE0=$(sqlp "select count(*) from llm_usage_events")
python second_api.py start --project "$P"
python second_api.py verify --project "$P"
python second_api.py load --project "$P" --fixture "$RUN_DIR/fixture.json"
python second_api.py stop --project "$P"
MSG1=$(sqlp "select count(*) from messages"); USE1=$(sqlp "select count(*) from llm_usage_events")
[ $((MSG1 - MSG0)) = 44 ] && echo "PASS the plan of 22 questions left 44 messages (22 questions and 22 answers)" || { echo "FAIL messages $MSG0 -> $MSG1"; exit 1; }
[ "$USE0" = "$USE1" ] && echo "PASS the loader wrote no metering row (the dashboard keeps only real usage)" || { echo "FAIL metering rows $USE0 -> $USE1"; exit 1; }
[ -z "$(docker ps -aq --filter name=eav-loader)" ] && echo "PASS no loader container is left" || { echo "FAIL a loader container is left"; exit 1; }
sqlp "update messages set created_at = created_at - interval '14 days'; update conversations set created_at = created_at - interval '14 days'; update student_metrics_eligibility set approved_at = approved_at - interval '14 days'" >/dev/null
bash activate-switch.sh activity | tail -1
python - <<'PY'
import json, os, sys
sys.path.insert(0, ".")
import smoke_b as sb
fx = json.load(open(os.environ["SMOKE_FIXTURE"], encoding="utf-8"))
tok = sb.login(fx["users"]["teacher"]); s, b = sb.request("GET", f"/subjects/{fx['subject_id']}/activity", tok)
weeks = [w["count"] for w in b["questions"] if w["count"] is not None]
ok = s == 200 and b["active_students"] == 12 and sum(weeks) == 22
print(("PASS" if ok else "FAIL") + f" activity figures after a week has ended (disposable database only): active students {b.get('active_students')}, questions {sum(weeks)}; expected 12 and 22")
sys.exit(0 if ok else 1)
PY
bash rollback.sh | tail -1
echo "## 6. the same mounts after the sequence"
for svc in backend frontend; do docker inspect -f '{{range .Mounts}}{{if eq .Type "bind"}}{{.Source}}{{println}}{{end}}{{end}}' "$P-$svc-1" | sed 's#.*/AsistenteIA-upg-wt#.../AsistenteIA-upg-wt#' | sort | tr '\n' ' '; echo; done
echo "## 7. the owner's stack after (read only) and the comparison"
OWNER_IDS_AFTER=$(for c in asistenteia-db-1 asistenteia-backend-1 asistenteia-worker-1 asistenteia-frontend-1; do docker inspect -f '{{.Id}}' $c | cut -c1-12; done | tr '\n' ' ')
owner_state > "$E/results/real-owner-after.txt"
echo "owner's container ids before: $OWNER_IDS_BEFORE"; echo "owner's container ids after:  $OWNER_IDS_AFTER"
[ "$OWNER_IDS_BEFORE" = "$OWNER_IDS_AFTER" ] && echo "PASS the owner's containers were not recreated" || { echo "FAIL the owner's container ids changed"; exit 1; }
diff -q "$E/results/real-owner-before.txt" "$E/results/real-owner-after.txt" >/dev/null && echo "PASS the owner's state (containers, ports, revision, row digests, switches, purge status, task, hashes) is identical before and after" || { echo "FAIL the owner's state differs:"; diff "$E/results/real-owner-before.txt" "$E/results/real-owner-after.txt" | head -10; exit 1; }
echo "REAL COMPOSE REHEARSAL DONE (the temporary project is removed on exit)"
