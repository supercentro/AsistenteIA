#!/usr/bin/env bash
# The mandatory PostgreSQL privilege gate (change `database-least-privilege`, decision D5, task 10.1).
#
# usage: privilege_gate.sh <step>
#   prerequisites    every variable the gate needs is present; ephemeral credentials are generated
#   clusters         both clusters are the exclusive, empty, local pgvector clusters of this job
#   flow             the real commands: db-bootstrap, db-migrate (0006 + grants), db-verify, alembic check
#   drift-selfcheck  a deliberate drift must make db-verify fail, and db-grants must heal it
#   privilege-unit   the matrix, inventory and workflow unit tests
#   role-suites      the role-bound integration suites (marker role_bound), the `tests` cluster
#   roles-mode       the existing API and ingestion tests under the production roles (--least-privilege)
#   browser-flow     the browser flow (change `main-flow-e2e`) on the `flow` cluster: API, worker and
#                    web server under the restricted roles, test model, no external service
#   summary          every report is clean, complete and not skipped; prints the number of tests
#
# Every step runs with `set -euo pipefail`: a failing command fails the step and the job. Nothing
# here ignores an exit code. The administrator credentials of each cluster reach only the commands
# that create roles and the tests that build clusters; the API and worker processes of the role-bound
# tests get their own role URLs from the tests themselves. Secrets generated here are masked and
# written to a private file in the runner temp directory, never to an artifact.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$HERE/../../backend"
cd "$BACKEND"

RUNNER_TEMP_DIR="${RUNNER_TEMP:-/tmp}"
REPORTS="${GATE_REPORTS:-$RUNNER_TEMP_DIR/privilege-reports}"
SECRETS_FILE="${GATE_SECRETS:-$RUNNER_TEMP_DIR/privilege-gate-secrets.env}"
PYRUN="${PYRUN:-uv run --frozen python}"
FLOW_HOST="${FLOW_HOST:-${GATE_HOST:-127.0.0.1}}"
TESTS_HOST="${TESTS_HOST:-${GATE_HOST:-127.0.0.1}}"
APP_DATABASE="asistenteia_ci"

fail() { echo "::error::$*"; exit 1; }

require() {
  local name
  for name in "$@"; do
    [ -n "${!name:-}" ] || fail "missing prerequisite $name"
  done
}

admin_url() { # $1 = host, $2 = port, $3 = database
  echo "postgresql+psycopg://${PG_ADMIN_USER}:${PG_ADMIN_PASSWORD}@${1}:${2}/${3}"
}

role_url() { # $1 = role, $2 = password, $3 = host, $4 = port, $5 = database
  echo "postgresql+psycopg://${1}:${2}@${3}:${4}/${5}"
}

load_secrets() {
  [ -f "$SECRETS_FILE" ] || fail "missing prerequisite: the ephemeral credentials (step prerequisites)"
  # shellcheck disable=SC1090
  source "$SECRETS_FILE"
}

step_prerequisites() {
  require PG_ADMIN_USER PG_ADMIN_PASSWORD FLOW_PORT TESTS_PORT APP_ENV
  [ "$APP_ENV" = "test" ] || fail "APP_ENV must be test"
  [ "$FLOW_PORT" != "$TESTS_PORT" ] || [ "$FLOW_HOST" != "$TESTS_HOST" ] \
    || fail "the two clusters need different ports"
  mkdir -p "$REPORTS"
  umask 077
  local name value
  : > "$SECRETS_FILE"
  while read -r name value; do
    echo "::add-mask::$value"
    printf '%s=%s\n' "$name" "$value" >> "$SECRETS_FILE"
  done < <($PYRUN - <<'PY'
import secrets
for name in ("DB_MIGRATOR_PASSWORD", "DB_APP_PASSWORD", "DB_WORKER_PASSWORD", "DB_CLI_PASSWORD"):
    print(name, secrets.token_urlsafe(24))
PY
  )
  [ "$(wc -l < "$SECRETS_FILE")" -eq 4 ] || fail "the ephemeral credentials were not generated"
  echo "prerequisites present; four ephemeral role credentials generated and masked"
}

step_clusters() {
  require PG_ADMIN_USER PG_ADMIN_PASSWORD FLOW_PORT TESTS_PORT
  export CI_ALLOWED_HOSTS="${CI_ALLOWED_HOSTS:-127.0.0.1,localhost}"
  local flow tests
  flow="$(admin_url "$FLOW_HOST" "$FLOW_PORT" postgres)"
  tests="$(admin_url "$TESTS_HOST" "$TESTS_PORT" postgres)"
  FLOW_ADMIN_URL="$flow" $PYRUN "$HERE/assert_disposable_cluster.py" check flow FLOW_ADMIN_URL
  TESTS_ADMIN_URL="$tests" $PYRUN "$HERE/assert_disposable_cluster.py" check tests TESTS_ADMIN_URL
  FLOW_ADMIN_URL="$flow" TESTS_ADMIN_URL="$tests" \
    $PYRUN "$HERE/assert_disposable_cluster.py" distinct FLOW_ADMIN_URL TESTS_ADMIN_URL
}

roles_environment() { # the four role passwords, for the commands that need them
  echo "DB_MIGRATOR_PASSWORD=$DB_MIGRATOR_PASSWORD DB_APP_PASSWORD=$DB_APP_PASSWORD DB_WORKER_PASSWORD=$DB_WORKER_PASSWORD DB_CLI_PASSWORD=$DB_CLI_PASSWORD"
}

migrator_url() {
  role_url asistente_migrator "$DB_MIGRATOR_PASSWORD" "$FLOW_HOST" "$FLOW_PORT" "$APP_DATABASE"
}

bootstrap() {
  # shellcheck disable=SC2046
  env ADMIN_DATABASE_URL="$(admin_url "$FLOW_HOST" "$FLOW_PORT" postgres)" $(roles_environment) \
    $PYRUN -m app.cli db-bootstrap --database "$APP_DATABASE"
}

migrate() {
  env MIGRATION_DATABASE_URL="$(migrator_url)" $PYRUN -m app.cli db-migrate
}

verify() {
  # shellcheck disable=SC2046
  env MIGRATION_DATABASE_URL="$(migrator_url)" $(roles_environment) $PYRUN -m app.cli db-verify
}

step_flow() {
  require PG_ADMIN_USER PG_ADMIN_PASSWORD FLOW_PORT
  load_secrets
  bootstrap
  migrate
  verify
  env MIGRATION_DATABASE_URL="$(migrator_url)" $PYRUN "$HERE/alembic_check.py"
  echo "second pass: bootstrap, migrate and verify are idempotent"
  bootstrap
  migrate
  verify
}

step_drift_selfcheck() {
  require PG_ADMIN_USER PG_ADMIN_PASSWORD FLOW_PORT
  load_secrets
  # Give the application role a privilege the matrix does not have: db-verify must detect it.
  ADMIN_TO_APP_DATABASE="$(admin_url "$FLOW_HOST" "$FLOW_PORT" "$APP_DATABASE")" $PYRUN - <<'PY'
import os
import psycopg

url = os.environ["ADMIN_TO_APP_DATABASE"].replace("postgresql+psycopg", "postgresql")
with psycopg.connect(url, autocommit=True) as conn:
    conn.execute('GRANT UPDATE ("role") ON TABLE "public"."users" TO "asistente_app"')
PY
  local report
  if report="$(verify 2>&1)"; then
    fail "db-verify did not detect a privilege outside the matrix: the gate cannot see drift"
  fi
  echo "$report"
  case "$report" in
    *"that the matrix does not grant"*) ;;
    *) fail "db-verify failed, but not because of the privilege outside the matrix" ;;
  esac
  echo "drift detected as expected; healing it with db-grants"
  env MIGRATION_DATABASE_URL="$(migrator_url)" $PYRUN -m app.cli db-grants
  verify
}

step_privilege_unit() {
  mkdir -p "$REPORTS"
  $PYRUN -m pytest -p no:cacheprovider -rs --junitxml="$REPORTS/unit.xml" \
    tests/unit/test_db_privileges_matrix.py tests/unit/test_db_privileges_inventory.py \
    tests/unit/test_db_admin_sql.py tests/unit/test_fetched_value_columns.py \
    tests/unit/test_ci_workflow.py tests/unit/test_ci_gate_scripts.py
}

tests_environment() { # the `tests` cluster, for the pytest steps
  # The flag that allows destructive cluster-wide operations exists only here, only after the
  # cluster proved again that it is the exclusive, empty, local one this job created.
  export CI_ALLOWED_HOSTS="${CI_ALLOWED_HOSTS:-127.0.0.1,localhost}"
  local tests
  tests="$(admin_url "$TESTS_HOST" "$TESTS_PORT" postgres)"
  TESTS_ADMIN_URL="$tests" $PYRUN "$HERE/assert_disposable_cluster.py" check tests TESTS_ADMIN_URL
  export DATABASE_URL
  DATABASE_URL="$(role_url asistente_unused unused "$TESTS_HOST" "$TESTS_PORT" asistenteia)"
  export TEST_DATABASE_URL
  TEST_DATABASE_URL="$(admin_url "$TESTS_HOST" "$TESTS_PORT" tstdb_ci_test)"
  export TEST_ADMIN_DATABASE_URL="$tests"
  export TEST_CLUSTER_IS_DISPOSABLE=true
}

step_role_suites() {
  require PG_ADMIN_USER PG_ADMIN_PASSWORD TESTS_PORT
  mkdir -p "$REPORTS"
  tests_environment
  $PYRUN -m pytest tests/integration -m role_bound -p no:cacheprovider -rs \
    --junitxml="$REPORTS/role-suites.xml"
}

step_roles_mode() {
  require PG_ADMIN_USER PG_ADMIN_PASSWORD TESTS_PORT
  mkdir -p "$REPORTS"
  tests_environment
  # The mode builds the guarded test database itself; it must exist (the suites above drop it).
  $PYRUN - <<'PY'
import os
import psycopg

admin = os.environ["TEST_ADMIN_DATABASE_URL"].replace("postgresql+psycopg", "postgresql")
with psycopg.connect(admin, autocommit=True) as conn:
    if conn.execute("SELECT 1 FROM pg_database WHERE datname = 'tstdb_ci_test'").fetchone() is None:
        conn.execute('CREATE DATABASE "tstdb_ci_test"')
PY
  $PYRUN -m pytest tests/integration --least-privilege -m least_privilege -p no:cacheprovider -rs \
    --junitxml="$REPORTS/roles-mode.xml"
}

# ---- the browser flow (change `main-flow-e2e`) -------------------------------------------------

E2E_PIDS=()

require_free_port() { # $1 = port: the run must never test a server it did not start
  $PYRUN - "$1" <<'PY' || fail "port $1 is already taken: the end-to-end run needs its own servers"
import socket
import sys

with socket.socket() as probe:
    probe.settimeout(1)
    sys.exit(1 if probe.connect_ex(("127.0.0.1", int(sys.argv[1]))) == 0 else 0)
PY
}

wait_for_url() { # $1 = url, $2 = process id, $3 = its log
  $PYRUN - "$1" "$2" <<'PY' || { tail -n 40 "$3"; fail "no answer from $1"; }
import os
import sys
import time
import urllib.error
import urllib.request

url, pid = sys.argv[1], int(sys.argv[2])
for _ in range(120):
    try:
        os.kill(pid, 0)
    except OSError:
        sys.exit(1)
    try:
        urllib.request.urlopen(url, timeout=2)  # noqa: S310 - a local http URL of this run
        sys.exit(0)
    except urllib.error.HTTPError:
        sys.exit(0)
    except OSError:
        time.sleep(0.5)
sys.exit(1)
PY
}

refuse_local_env_files() {
  # The processes read these files from their working directory even with an empty environment: a
  # developer checkout that has them would hand the run other credentials, switches or a provider key.
  local name
  for name in .env .env.worker .env.cli ../frontend/.env ../frontend/.env.local; do
    [ ! -e "$BACKEND/$name" ] || fail "move $name away: the browser flow runs on a clean checkout"
  done
}

stop_e2e() {
  local status=$? pid
  for pid in "${E2E_PIDS[@]}"; do
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid"
      local waited=0
      while kill -0 "$pid" 2>/dev/null && [ "$waited" -lt 20 ]; do
        sleep 0.5
        waited=$((waited + 1))
      done
      if kill -0 "$pid" 2>/dev/null; then
        kill -9 "$pid"
      fi
    fi
  done
  if [ "$status" -ne 0 ]; then
    local log
    for log in "$REPORTS"/e2e-*.log; do
      echo "== $log"
      tail -n 60 "$log"
    done
  fi
  return "$status"
}

step_browser_flow() {
  require FLOW_PORT APP_ENV
  [ "$APP_ENV" = "test" ] || fail "APP_ENV must be test"
  load_secrets
  mkdir -p "$REPORTS"
  local api_port="${E2E_API_PORT:-18000}" web_port="${E2E_WEB_PORT:-15173}"
  local web="http://127.0.0.1:$web_port" api="http://127.0.0.1:$api_port/api/v1"
  local app_url worker_url cli_url jwt teacher password
  local frontend="$BACKEND/../frontend"
  app_url="$(role_url asistente_app "$DB_APP_PASSWORD" "$FLOW_HOST" "$FLOW_PORT" "$APP_DATABASE")"
  worker_url="$(role_url asistente_worker "$DB_WORKER_PASSWORD" "$FLOW_HOST" "$FLOW_PORT" "$APP_DATABASE")"
  cli_url="$(role_url asistente_cli "$DB_CLI_PASSWORD" "$FLOW_HOST" "$FLOW_PORT" "$APP_DATABASE")"
  jwt="$($PYRUN -c 'import secrets; print(secrets.token_urlsafe(48))')"
  password="$($PYRUN -c 'import secrets; print(secrets.token_urlsafe(24))')"
  echo "::add-mask::$jwt"
  echo "::add-mask::$password"
  teacher="e2e-teacher-$$-$RANDOM@example.com"
  refuse_local_env_files
  require_free_port "$api_port"
  require_free_port "$web_port"
  local python_bin
  python_bin="$($PYRUN -c 'import sys; print(sys.executable)')"
  # Every process starts from an empty environment and gets only its own variables.
  local base=("PATH=$PATH" "HOME=$HOME" "APP_ENV=test")

  echo "$password" | env -i "${base[@]}" CLI_DATABASE_URL="$cli_url" \
    "$python_bin" -m app.cli create-teacher --email "$teacher" --password-stdin

  trap stop_e2e EXIT
  env -i "${base[@]}" DATABASE_URL="$app_url" JWT_SECRET="$jwt" CORS_ORIGINS="$web" \
    LLM_BACKEND=fake EMBEDDER_BACKEND=fake \
    "$python_bin" -m uvicorn tests.e2e_app:factory --factory --no-proxy-headers \
    --host 127.0.0.1 --port "$api_port" > "$REPORTS/e2e-api.log" 2>&1 &
  E2E_PIDS+=("$!")
  wait_for_url "$api/health" "${E2E_PIDS[0]}" "$REPORTS/e2e-api.log"

  env -i "${base[@]}" DATABASE_URL="$worker_url" EMBEDDER_BACKEND=fake \
    "$python_bin" -m app.worker > "$REPORTS/e2e-worker.log" 2>&1 &
  E2E_PIDS+=("$!")

  (cd "$frontend" && exec env -i "${base[@]}" VITE_API_URL="$api" \
    node node_modules/vite/bin/vite.js --host 127.0.0.1 --port "$web_port" --strictPort) \
    > "$REPORTS/e2e-web.log" 2>&1 &
  E2E_PIDS+=("$!")
  wait_for_url "$web" "${E2E_PIDS[2]}" "$REPORTS/e2e-web.log"

  local browser=("${base[@]}" "CI=true" "E2E_REAL_BACKEND=1" "E2E_BASE_URL=$web" "E2E_API_URL=$api")
  [ -z "${PLAYWRIGHT_BROWSERS_PATH:-}" ] || browser+=("PLAYWRIGHT_BROWSERS_PATH=$PLAYWRIGHT_BROWSERS_PATH")
  # The main flow first: the authentication cases end by using up the login rate limit.
  (cd "$frontend" && env -i "${browser[@]}" E2E_TEACHER_EMAIL="$teacher" \
    E2E_TEACHER_PASSWORD="$password" PLAYWRIGHT_JUNIT_OUTPUT_NAME="$REPORTS/e2e-main.xml" \
    npm run test:e2e -- e2e/main-flow.real-backend.spec.ts \
    --workers=1 --reporter=list,junit --output="$REPORTS/e2e-results")
  # The expiry case needs a second server with one-minute tokens: excluded by title, not skipped.
  (cd "$frontend" && env -i "${browser[@]}" PLAYWRIGHT_JUNIT_OUTPUT_NAME="$REPORTS/e2e-auth.xml" \
    npm run test:e2e -- e2e/real-backend.spec.ts \
    --grep-invert "token expiry" --workers=1 --reporter=list,junit --output="$REPORTS/e2e-results")
  kill -0 "${E2E_PIDS[1]}" 2>/dev/null || fail "the worker did not survive the run"
}

step_summary() {
  $PYRUN "$HERE/check_results.py" \
    "privilege unit tests=$REPORTS/unit.xml:${MIN_UNIT:-60}" \
    "role-bound suites=$REPORTS/role-suites.xml:${MIN_ROLE_SUITES:-400}" \
    "roles mode=$REPORTS/roles-mode.xml:${MIN_ROLES_MODE:-480}" \
    "browser main flow=$REPORTS/e2e-main.xml:${MIN_BROWSER_MAIN:-2}" \
    "browser authentication=$REPORTS/e2e-auth.xml:${MIN_BROWSER_AUTH:-5}"
}

case "${1:-}" in
  prerequisites) step_prerequisites ;;
  clusters) step_clusters ;;
  flow) step_flow ;;
  drift-selfcheck) step_drift_selfcheck ;;
  privilege-unit) step_privilege_unit ;;
  role-suites) step_role_suites ;;
  roles-mode) step_roles_mode ;;
  browser-flow) step_browser_flow ;;
  summary) step_summary ;;
  *) fail "unknown step '${1:-}' (see the header of this file)" ;;
esac
