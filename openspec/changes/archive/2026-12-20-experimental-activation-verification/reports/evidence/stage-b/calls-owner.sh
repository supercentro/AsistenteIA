#!/usr/bin/env bash
# Call counter for the OWNER'S stack (stage B window): prints one integer, the Gemini calls recorded so far (all time).
# Read-only (a transaction that cannot write), a count and no row content; the same access state.sh already uses.
set -euo pipefail
export MSYS_NO_PATHCONV=1
docker exec -i asistenteia-db-1 psql -X -q -U asistente -d asistenteia -At -v ON_ERROR_STOP=1 \
  -c "set default_transaction_read_only=on" -c "select coalesce(sum(coalesce(attempts,1)),0) from llm_usage_events where backend='gemini'" | grep -E '^[0-9]+$' | tail -1
