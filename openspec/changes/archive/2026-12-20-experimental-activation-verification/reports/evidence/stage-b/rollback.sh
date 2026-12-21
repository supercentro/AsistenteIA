#!/usr/bin/env bash
# Rollback of stage B: the same command WITHOUT the override file. Every switch returns to its default (off).
# Hardened for task 13.19: GUARD_CONTAINERS is required, and after the recreation the environment of backend and frontend is
# read back: no *_ENABLED variable may be "true" (backend and the browser-only switch of the frontend alike).
set -euo pipefail
: "${PROJECT:?}" "${COMPOSE_FILES:?}" "${HEALTH_URL:?}" "${GUARD_CONTAINERS:?GUARD_CONTAINERS is required (database and worker names)}"
# COMPOSE_FILES is separated by "|" (the owner's folder path contains a space). PROJECT_DIR is optional (--project-directory).
IFS='|' read -ra CF <<< "$COMPOSE_FILES"; FILES=(); for f in "${CF[@]}"; do FILES+=(-f "$f"); done
[ -z "${PROJECT_DIR:-}" ] || FILES=(--project-directory "$PROJECT_DIR" "${FILES[@]}")
before=""; for c in $GUARD_CONTAINERS; do id=$(docker inspect -f '{{.Id}}' "$c" 2>/dev/null) || { echo "FAIL guarded container $c does not exist"; exit 1; }; before+="$c=$id "; done
docker compose -p "$PROJECT" "${FILES[@]}" up -d --no-deps --no-build --force-recreate backend frontend >/dev/null
for i in $(seq 1 90); do [ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] && break; sleep 1; done
[ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] || { echo "FAIL api not healthy"; exit 1; }
after=""; for c in $GUARD_CONTAINERS; do after+="$c=$(docker inspect -f '{{.Id}}' "$c") "; done
[ "$before" = "$after" ] || { echo "FAIL a guarded container changed"; exit 1; }
for svc in backend frontend; do
  on=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$(docker compose -p "$PROJECT" "${FILES[@]}" ps -q "$svc")" | grep -E '_ENABLED=true$' || true)
  [ -z "$on" ] || { echo "FAIL after the rollback $svc still has a switch on: $(printf '%s' "$on" | sed 's/=true//' | tr '\n' ' ')"; exit 1; }
done
echo "PASS rolled back: backend and frontend recreated without the override; no switch is on in either; guarded containers unchanged"
