#!/usr/bin/env bash
# Task 13.22 (B0-e): read-only preflight of the stage B window. Writes nothing, starts nothing, prints no row content and no secret.
#   WINDOW_NOT_BEFORE_UTC  optional ISO 8601 UTC instant; the window must not start before it (design D11: the cut-off of the week)
#   EXPECTED_SEED_TEACHERS / EXPECTED_SEED_STUDENTS  baseline of seed.example.com accounts (default 1 and 6: the demo data)
#   REFERENCE_STATE        optional state file to compare with (default: state-after-stageA.txt next to state.sh)
# Exit 0 only if every hard check passes; the comparison with the reference is informational but any difference is printed.
set -uo pipefail
export MSYS_NO_PATHCONV=1
HERE="$(cd "$(dirname "$0")/.." && pwd)"; fails=0
ok() { echo "PASS $*"; }; ko() { echo "FAIL $*"; fails=$((fails+1)); }
echo "## time"; echo "local: $(date '+%Y-%m-%d %H:%M:%S %z')"; echo "utc:   $(date -u '+%Y-%m-%d %H:%M:%S')"
if [ -n "${WINDOW_NOT_BEFORE_UTC:-}" ]; then
  [ "$(date -u +%s)" -ge "$(date -u -d "$WINDOW_NOT_BEFORE_UTC" +%s)" ] && ok "now is not before $WINDOW_NOT_BEFORE_UTC" || ko "the window must not start before $WINDOW_NOT_BEFORE_UTC"
fi
echo "## owner's stack (state.sh, read only)"
STATE=$(bash "$HERE/state.sh" 2>&1); echo "$STATE" | grep -E '^/asistenteia|^## revision|^[0-9]{4}$' | cut -c1-150
for c in asistenteia-db-1 asistenteia-backend-1 asistenteia-worker-1 asistenteia-frontend-1; do
  [ "$(docker inspect -f '{{.State.Status}}' $c 2>/dev/null)" = running ] && ok "$c is running" || ko "$c is not running"; done
echo "$STATE" | grep -A1 '^## revision' | tail -1 | grep -qx 0019 && ok "revision is 0019" || ko "revision is not 0019"
if echo "$STATE" | sed -n '/^## switches/,/^## audit purge/p' | grep -E '_ENABLED=true' >/dev/null; then ko "a switch is on"; else ok "no switch is on in backend, worker or frontend"; fi
echo "$STATE" | grep -E '^llm_usage_events\|' | grep -q '|0|' && ok "llm_usage_events has 0 rows (nothing metered yet)" || echo "NOTE llm_usage_events is not empty (window already started?): $(echo "$STATE" | grep -E '^llm_usage_events\|' | cut -d'|' -f2) rows"
echo "$STATE" | grep -E '^student_metrics_eligibility\|' | cut -d'|' -f1,2
echo "## accounts by role and domain (no addresses)"; echo "$STATE" | sed -n '/^## accounts/,$p' | tail -n +2
# Baseline of the owner's data: the demo data loaded on 2026-11-28 (1 teacher and 6 students at seed.example.com, subjects marked [DEMO]) stays
# untouched and unapproved. The window adds 2 teachers and 12 students; before it starts the counts must still be the baseline.
SEEDT=$(echo "$STATE" | grep -E '^teacher\|seed.example.com\|' | cut -d'|' -f3); SEEDS=$(echo "$STATE" | grep -E '^student\|seed.example.com\|' | cut -d'|' -f3)
[ "${SEEDT:-0}" = "${EXPECTED_SEED_TEACHERS:-1}" ] && [ "${SEEDS:-0}" = "${EXPECTED_SEED_STUDENTS:-6}" ] && ok "seed.example.com holds the baseline (${SEEDT:-0} teacher, ${SEEDS:-0} students: the demo data of 2026-11-28)" || ko "seed.example.com is not at the baseline: teachers ${SEEDT:-0}, students ${SEEDS:-0}"
echo "## audit purge"
PURGE="$(cygpath -m "$LOCALAPPDATA")/AsistenteIA/audit-purge"; PYEXE="$(cygpath -m "$USERPROFILE")/AppData/Roaming/uv/python/cpython-3.12-windows-x86_64-none/python.exe"
"$PYEXE" "$PURGE/audit_purge_runner.py" --config "$PURGE/config.json" --status 2>&1 | head -3
powershell.exe -NoProfile -Command "Get-ScheduledTask -TaskName 'AsistenteIA audit purge' | ForEach-Object { \$i = Get-ScheduledTaskInfo \$_; \"task: \$(\$_.State) last=\$(\$i.LastRunTime) result=\$(\$i.LastTaskResult) next=\$(\$i.NextRunTime)\" }" | tee /tmp/eav-task.$$ | cat
grep -q 'State\|task: Ready' /tmp/eav-task.$$ && grep -q 'result=0' /tmp/eav-task.$$ && ok "the purge task is Ready and its last result is 0" || ko "the purge task is not Ready or failed last time"; rm -f /tmp/eav-task.$$
echo "## repository"
MAIN=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8-sig'))['project_directory'])" "$PURGE/config.json")
echo "main folder status (untracked personal files expected, nothing else):"; git -C "$MAIN" status --porcelain | sed 's/^/  /' | head -12
[ -z "$(git -C "$MAIN" status --porcelain | grep -v '^??')" ] && ok "the main folder holds no tracked change" || ko "the main folder has tracked changes"
echo "worktrees:"; git -C "$MAIN" worktree list | sed 's#.*/##' | sed 's/^/  /'
echo "## containers of the harness and of rehearsals (none should be left)"
left=$(docker ps -a --format '{{.Names}}' | grep -E '^(eav-|eavreal|eavreh|eav-loader)' || true); [ -z "$left" ] && ok "no rehearsal container is left" || { echo "$left" | sed 's/^/  /'; ko "rehearsal containers are left"; }
echo "## difference with the reference state"
REF="${REFERENCE_STATE:-$HERE/state-after-stageA.txt}"
if [ -f "$REF" ]; then diff <(grep -vE '^## audit purge' "$REF" | sed -E 's/ [0-9a-f]{64} / ID /') <(echo "$STATE" | grep -vE '^## audit purge' | sed -E 's/ [0-9a-f]{64} / ID /') >/dev/null && ok "identical to the reference state (stage A, after)" || { echo "DIFFERENCE with $(basename "$REF"):"; diff <(grep -vE '^## audit purge' "$REF") <(echo "$STATE" | grep -vE '^## audit purge') | cut -c1-140 | head -12; }; else echo "NOTE no reference file"; fi
echo "## result: $fails hard failure(s)"; [ "$fails" = 0 ]
