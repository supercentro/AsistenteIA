#!/usr/bin/env bash
# Rollback of stage B: the same command WITHOUT the override file. Every switch returns to its default (off).
set -euo pipefail
: "${PROJECT:?}" "${COMPOSE_FILES:?}" "${HEALTH_URL:?}"
FILES=(); for f in $COMPOSE_FILES; do FILES+=(-f "$f"); done
before=""; for c in ${GUARD_CONTAINERS:-}; do before+="$c=$(docker inspect -f '{{.Id}}' "$c") "; done
docker compose -p "$PROJECT" "${FILES[@]}" up -d --no-deps --no-build --force-recreate backend frontend >/dev/null
for i in $(seq 1 90); do [ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] && break; sleep 1; done
[ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] || { echo "FAIL api not healthy"; exit 1; }
after=""; for c in ${GUARD_CONTAINERS:-}; do after+="$c=$(docker inspect -f '{{.Id}}' "$c") "; done
[ "$before" = "$after" ] || { echo "FAIL a guarded container changed"; exit 1; }
echo "PASS rolled back: backend and frontend recreated without the override"
