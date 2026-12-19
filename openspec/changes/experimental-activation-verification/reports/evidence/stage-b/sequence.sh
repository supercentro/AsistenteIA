#!/usr/bin/env bash
# The stage B sequence itself (tasks 13.18, 13.19, 13.20): shared by the rehearsal on the harness stack (rehearse.sh) and the
# rehearsal on the owner's real compose files (rehearse-real.sh). It only calls the scripts the window would use.
# Required environment: PROJECT COMPOSE_FILES (|) OVERRIDE HEALTH_URL GUARD_CONTAINERS RUN_DIR CHECKSUMS
#                       SMOKE_API SMOKE_WEB SMOKE_FIXTURE SMOKE_STATE SMOKE_CALLS_CMD  (and PROJECT_DIR when needed)
set -euo pipefail
cd "$(dirname "$0")"
: "${RUN_DIR:?}" "${CHECKSUMS:?}" "${CALLS_SCRIPT:?}"
export SMOKE_ALLOW_UNMETERED_CHAT=1     # disposable stack with the substitute model only
n=0; bad=0; ok() { n=$((n+1)); echo "PASS $*"; }; ko() { n=$((n+1)); bad=$((bad+1)); echo "FAIL $*"; }
expect_fail() { local what=$1; shift; if "$@" >/dev/null 2>&1; then ko "$what (it should have failed)"; else ok "$what"; fi; }
guard_ids() { for c in $GUARD_CONTAINERS; do echo "$c=$(docker inspect -f '{{.Id}}' "$c" | cut -c1-12)"; done | tr '\n' ' '; }
echo "guarded containers before: $(guard_ids)"
bash rollback.sh                                   # compose owns both services, all switches off (no override)
python smoke_b.py init
# negative checks of the hardening (13.19): required guard, refusal outside the synthetic domains, budget abort
expect_fail "activation without GUARD_CONTAINERS is refused" env -u GUARD_CONTAINERS bash activate-switch.sh activity
expect_fail "rollback without GUARD_CONTAINERS is refused" env -u GUARD_CONTAINERS bash rollback.sh
expect_fail "activation with a guarded container that does not exist is refused" env GUARD_CONTAINERS="eav-no-such-container" bash activate-switch.sh activity
python - "$RUN_DIR" <<'PY'
import json, sys
d = sys.argv[1]; fx = json.load(open(d + "/fixture.json")); fx["users"]["student"]["email"] = "outsider" + chr(64) + "outside.invalid"   # built so that no foreign address is written in the file
json.dump(fx, open(d + "/fixture-bad.json", "w"))
PY
expect_fail "a fixture with an address outside the synthetic domains is refused before any request" env SMOKE_FIXTURE="$RUN_DIR/fixture-bad.json" python smoke_b.py check activity off
rm -f "$RUN_DIR/fixture-bad.json"
rows0=$(bash "$CALLS_SCRIPT")
set +e; SMOKE_TOTAL_BUDGET=0 python smoke_b.py check metering on >/dev/null 2>&1; rc=$?; set -e
rows1=$(bash "$CALLS_SCRIPT")
[ "$rc" = 3 ] && [ "$rows0" = "$rows1" ] && ok "a reached budget aborts with status 3 and nothing is sent" || ko "budget abort (status $rc, rows $rows0 -> $rows1)"
# mutation check of the rollback read-back: a leftover override keeps one switch on, so the rollback must fail loudly, then be repaired
printf 'services:\n  backend:\n    environment:\n      TEACHER_ACTIVITY_ENABLED: "true"\n' > "$RUN_DIR/leftover.override.yml"
expect_fail "a rollback that leaves a switch on is detected (mutation check)" env COMPOSE_FILES="$COMPOSE_FILES|$RUN_DIR/leftover.override.yml" bash rollback.sh
rm -f "$RUN_DIR/leftover.override.yml"; bash rollback.sh | tail -1
# the 12 activations in design order; each one checked off before, on after; a chat is never retried (it would spend the budget)
ON=()
for step in metering activity topics signals recommendations preferences questions practice history progress adaptive dashboard; do
  [ "$step" != metering ] && python smoke_b.py check "$step" off | tail -1
  ON+=("$step"); bash activate-switch.sh "${ON[@]}"
  tries=10; [ "$step" = metering ] && tries=1
  for try in $(seq 1 $tries); do python smoke_b.py check "$step" on >"$RUN_DIR/out" 2>&1 && break; sleep 3; done; tail -1 "$RUN_DIR/out"
  grep -q "^## .* 0 failed" "$RUN_DIR/out" && ok "switch $step" || { cat "$RUN_DIR/out" | tail -3; ko "switch $step"; }
done
python smoke_b.py calls
bash rollback.sh
for step in activity topics signals recommendations preferences questions practice history progress adaptive dashboard; do
  for try in 1 2 3 4 5 6 7 8 9 10; do python smoke_b.py check "$step" off >"$RUN_DIR/out" 2>&1 && break; sleep 3; done
  grep -q "^## .* 0 failed" "$RUN_DIR/out" && ok "off again after the rollback: $step" || ko "off again after the rollback: $step"
done
rm -f "$RUN_DIR/out"
echo "guarded containers after:  $(guard_ids)"
sha256sum -c "$CHECKSUMS" >/dev/null && ok "scripts unchanged during the rehearsal (checksums)" || ko "checksums changed"
echo "checks: $n, failed: $bad"; [ "$bad" = 0 ] || exit 1
echo "SEQUENCE DONE"
