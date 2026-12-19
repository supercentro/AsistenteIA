#!/usr/bin/env bash
# Call counter for the rehearsal on the real compose files (temporary project): total model calls recorded so far, both backends
# (the rehearsal uses the substitute model). Needs REAL_DB_CONTAINER, the database container of the TEMPORARY project.
set -euo pipefail
export MSYS_NO_PATHCONV=1
: "${REAL_DB_CONTAINER:?}"
case "$REAL_DB_CONTAINER" in asistenteia-*) echo "refused: that is the owner's stack" >&2; exit 2;; esac
docker exec -i "$REAL_DB_CONTAINER" psql -X -q -U asistente -d asistenteia -At -v ON_ERROR_STOP=1 \
  -c "select coalesce(sum(coalesce(attempts,1)),0) from llm_usage_events where backend in ('gemini','fake')" | grep -E '^[0-9]+$' | tail -1
