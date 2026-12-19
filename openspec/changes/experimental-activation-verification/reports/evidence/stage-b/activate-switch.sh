#!/usr/bin/env bash
# Stage B tool (rehearsed in stage A on the disposable stack; NOT authorised for the owner's stack yet).
# Turns on exactly the switches given (cumulative list, in the order of design D8) by writing an override file
# OUTSIDE the repository and recreating ONLY backend and frontend:
#   docker compose -p $PROJECT -f <base> [-f <more>] -f $OVERRIDE up -d --no-deps --no-build backend frontend
# With no switch it writes an override that sets everything false; rollback.sh runs the same command WITHOUT the override.
# Environment: PROJECT, COMPOSE_FILES (space separated, each -f), OVERRIDE (file to write), HEALTH_URL,
#              GUARD_CONTAINERS (space separated names whose container id must not change, e.g. the database and the worker).
set -euo pipefail
: "${PROJECT:?}" "${COMPOSE_FILES:?}" "${OVERRIDE:?}" "${HEALTH_URL:?}"
ORDER="metering activity topics signals recommendations preferences questions practice history progress adaptive dashboard"
pair() { case "$1" in
  activity) echo "TEACHER_ACTIVITY_ENABLED|VITE_TEACHER_ACTIVITY_ENABLED";; topics) echo "TEACHER_TOPICS_ENABLED|VITE_TEACHER_TOPICS_ENABLED";;
  signals) echo "TEACHER_SIGNALS_ENABLED|VITE_TEACHER_SIGNALS_ENABLED";; recommendations) echo "|VITE_TEACHER_RECOMMENDATIONS_ENABLED";;
  preferences) echo "STUDENT_PREFERENCES_ENABLED|VITE_STUDENT_PREFERENCES_ENABLED";; questions) echo "PRACTICE_QUESTIONS_ENABLED|VITE_PRACTICE_QUESTIONS_ENABLED";;
  practice) echo "STUDENT_PRACTICE_ENABLED|VITE_STUDENT_PRACTICE_ENABLED";; history) echo "PRACTICE_HISTORY_ENABLED|VITE_PRACTICE_HISTORY_ENABLED";;
  progress) echo "LEARNING_PROGRESS_ENABLED|VITE_LEARNING_PROGRESS_ENABLED";; adaptive) echo "ADAPTIVE_RECOMMENDATIONS_ENABLED|VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED";;
  metering) echo "LLM_USAGE_METERING_ENABLED|";; dashboard) echo "LLM_USAGE_DASHBOARD_ENABLED|VITE_LLM_USAGE_DASHBOARD_ENABLED";; *) return 1;; esac; }
for s in "$@"; do pair "$s" >/dev/null || { echo "FAIL unknown switch $s"; exit 1; }; done
FILES=(); for f in $COMPOSE_FILES; do FILES+=(-f "$f"); done
before=""; for c in ${GUARD_CONTAINERS:-}; do before+="$c=$(docker inspect -f '{{.Id}}' "$c") "; done
{ echo "services:"; echo "  backend:"; echo "    environment:"
  for n in $ORDER; do p=$(pair "$n"); b=${p%%|*}; [ -n "$b" ] || continue; v=false; for s in "$@"; do [ "$s" = "$n" ] && v=true; done; echo "      $b: \"$v\""
  done
  echo "  frontend:"; echo "    environment:"
  for n in $ORDER; do p=$(pair "$n"); f=${p##*|}; [ -n "$f" ] || continue; v=false; for s in "$@"; do [ "$s" = "$n" ] && v=true; done; echo "      $f: \"$v\""
  done; } > "$OVERRIDE"
docker compose -p "$PROJECT" "${FILES[@]}" -f "$OVERRIDE" up -d --no-deps --no-build backend frontend >/dev/null
for i in $(seq 1 90); do [ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] && break; sleep 1; done
[ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] || { echo "FAIL api not healthy"; exit 1; }
after=""; for c in ${GUARD_CONTAINERS:-}; do after+="$c=$(docker inspect -f '{{.Id}}' "$c") "; done
[ "$before" = "$after" ] || { echo "FAIL a guarded container changed"; exit 1; }
echo "PASS switches on: ${*:-none}; guarded containers unchanged: ${GUARD_CONTAINERS:-none}"
