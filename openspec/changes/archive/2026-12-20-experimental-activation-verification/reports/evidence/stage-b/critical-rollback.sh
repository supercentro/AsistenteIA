#!/usr/bin/env bash
# Advance-authorised rollback of the FEATURES on a critical failure (owner decision of 2026-12-19, task 13.17 note).
# Usage: critical-rollback.sh <reason>
# It runs rollback.sh (backend and frontend recreated without the override: every switch off; database, worker, purge task and
# revision untouched; the rows already written stay) and appends one line (UTC time, reason) to $INCIDENT_LOG, a file outside
# the repository. Only these reasons are accepted; anything else is refused, because the advance authorisation covers them only:
#   guarded-container-changed api-unhealthy foreign-address per-student-data new-route-5xx metering-mismatch
#   provider-error provider-429 budget-reached owner-absent
# It NEVER restores a backup, deletes rows or changes the database: that always needs the owner's explicit authorisation at the
# moment, with a fresh backup first. Environment: the same as rollback.sh, plus INCIDENT_LOG.
set -euo pipefail
: "${INCIDENT_LOG:?INCIDENT_LOG is required (a file outside the repository)}"
REASON="${1:-}"
case "$REASON" in
  guarded-container-changed|api-unhealthy|foreign-address|per-student-data|new-route-5xx|metering-mismatch|provider-error|provider-429|budget-reached|owner-absent) ;;
  *) echo "FAIL '$REASON' is not a reason covered by the advance authorisation; ask the owner"; exit 2;;
esac
if git -C "$(dirname "$INCIDENT_LOG")" rev-parse --is-inside-work-tree >/dev/null 2>&1; then echo "FAIL INCIDENT_LOG must be outside any git work tree"; exit 1; fi
printf '%s rollback-started reason=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$REASON" >> "$INCIDENT_LOG"
if bash "$(dirname "$0")/rollback.sh"; then
  printf '%s rollback-done reason=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$REASON" >> "$INCIDENT_LOG"
  echo "DONE features rolled back for '$REASON'. The database was not touched; a restore is the owner's decision."
else
  printf '%s rollback-FAILED reason=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$REASON" >> "$INCIDENT_LOG"
  echo "FAIL the rollback did not complete: stop and tell the owner; do not improvise"; exit 1
fi
