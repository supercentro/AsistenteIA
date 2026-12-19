#!/usr/bin/env bash
# Rehearsal of the stage B sequence on the DISPOSABLE stack (tasks 13.18 and 13.19): the scripts below are byte for byte the ones
# the window would use (activate-switch.sh, rollback.sh, smoke_b.py), checked by checksum before and after.
# Order of design D8, one switch at a time, a smoke check per switch, the rollback, and the negative checks of the hardening.
# Run from eav/stage-b of the harness (the repository keeps a copy). Needs a run created with `stack.sh up` and `seed.py`.
set -euo pipefail
cd "$(dirname "$0")"; E=..
ID=$(cat $E/current); S=${ID#run.}; RUN_DIR=$(cygpath -m "$(cd $E/runs/$ID && pwd)")
export ID RUN_DIR EAV_NET="eav-net-$S" PROJECT="eavreh-${S,,}" MSYS_NO_PATHCONV=1
grep VITE_API_URL "$RUN_DIR/web.env" > "$RUN_DIR/web.base.env"
# hand api and frontend over to compose: remove the two containers stack.sh created (database and worker stay)
docker rm -f "eav-api-$S" "eav-web-$S" >/dev/null 2>&1 || true
export COMPOSE_FILES="$(cygpath -m "$PWD/compose.rehearsal.yml")" OVERRIDE="$RUN_DIR/compose.experimental.override.yml" HEALTH_URL=http://127.0.0.1:18000/api/v1/health GUARD_CONTAINERS="eav-db-$S eav-worker-$S"
SUMS="activate-switch.sh rollback.sh critical-rollback.sh owner-admin-setup.sh compose.rehearsal.yml smoke_b.py calls-rehearsal.sh sequence.sh"
sha256sum $SUMS > rehearsal-checksums.txt
export SMOKE_API=http://127.0.0.1:18000/api/v1 SMOKE_WEB=http://127.0.0.1:15173 SMOKE_FIXTURE="$RUN_DIR/fixture.json" SMOKE_STATE="$RUN_DIR/.smoke-state.json"
export MFA_ALREADY_CONFIGURED=1
export SMOKE_CALLS_CMD="bash $PWD/calls-rehearsal.sh" SMOKE_ALLOW_UNMETERED_CHAT=1
python make-fixture.py "$RUN_DIR/world.json" "$RUN_DIR/fixture.json"
export RUN_DIR CHECKSUMS="$PWD/rehearsal-checksums.txt" CALLS_SCRIPT="$PWD/calls-rehearsal.sh"
bash sequence.sh
echo "REHEARSAL DONE"; docker compose -p "$PROJECT" -f "$COMPOSE_FILES" down --remove-orphans >/dev/null 2>&1 || true
