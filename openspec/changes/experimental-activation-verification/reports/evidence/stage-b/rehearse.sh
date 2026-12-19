#!/usr/bin/env bash
# Task 10.3: rehearse each step of section 13 (one switch at a time, in design order, smoke check each, then the rollback)
# on the disposable stack with activate-switch.sh and rollback.sh, byte for byte the scripts that stage B would use.
set -euo pipefail
cd "$(dirname "$0")"; E=..
ID=$(cat $E/current); S=${ID#run.}; RUN_DIR=$(cygpath -m "$(cd $E/runs/$ID && pwd)")
export ID RUN_DIR EAV_NET="eav-net-$S" PROJECT="eavreh-${S,,}" MSYS_NO_PATHCONV=1
export WEB_CONTAINER="eavreh-${S,,}-frontend-1"
cp "$RUN_DIR/web.env" /dev/null; grep VITE_API_URL "$RUN_DIR/web.env" > "$RUN_DIR/web.base.env"
# hand api and frontend over to compose: remove the two containers stack.sh created (database and worker stay)
docker rm -f "eav-api-$S" "eav-web-$S" >/dev/null 2>&1 || true
export COMPOSE_FILES="$(cygpath -m "$PWD/compose.rehearsal.yml")" OVERRIDE="$RUN_DIR/compose.experimental.override.yml" HEALTH_URL=http://127.0.0.1:18000/api/v1/health GUARD_CONTAINERS="eav-db-$S eav-worker-$S"
sha256sum activate-switch.sh rollback.sh compose.rehearsal.yml smoke.py > rehearsal-checksums.txt
bash rollback.sh                                   # compose now owns both services, all switches off (no override)
ON=()
for step in metering activity topics signals recommendations preferences questions practice history progress adaptive dashboard; do
  [ "$step" != metering ] && [ "$step" != recommendations ] && python smoke.py "$step" 404 | tail -1   # off before the step
  ON+=("$step"); bash activate-switch.sh "${ON[@]}"; python smoke.py "$step" 200 | tail -1
done
bash rollback.sh
for step in activity topics signals preferences questions practice history progress adaptive dashboard; do python smoke.py "$step" 404 | tail -1; done
echo "REHEARSAL DONE"; docker compose -p "$PROJECT" -f "$COMPOSE_FILES" down --remove-orphans >/dev/null 2>&1 || true
