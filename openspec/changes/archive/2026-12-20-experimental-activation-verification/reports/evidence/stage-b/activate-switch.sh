#!/usr/bin/env bash
# Stage B tool (rehearsed in stage A on the disposable stack; NOT authorised for the owner's stack yet).
# Turns on exactly the switches given (cumulative list, in the order of design D8) by writing an override file
# OUTSIDE the repository and recreating ONLY backend and frontend:
#   docker compose -p $PROJECT -f <base> [-f <more>] -f $OVERRIDE up -d --no-deps --no-build backend frontend
# With no switch it writes an override that sets everything false; rollback.sh runs the same command WITHOUT the override.
# Environment: PROJECT, COMPOSE_FILES (separated by |, each one a -f), OVERRIDE (file to write), HEALTH_URL,
#              GUARD_CONTAINERS (REQUIRED, space separated names whose container id must not change: the database and the worker).
# Hardened for task 13.19: GUARD_CONTAINERS is required and each guarded container must exist; the override file must be
# outside any git work tree; after the recreation the environment of backend and frontend is read back and compared
# with the requested set (no switch on that was not asked for, none missing).
# Switch 12 (dashboard) and the second step of the administrator: MFA_MASTER_KEY is created and kept by the OWNER in a file outside
# the repository (MFA_ENV_FILE, one line KEY=value). This script never reads that file: the override only names it as an
# `env_file` of the backend (only in the activation that includes the dashboard), and the read-back only tests that the variable is present (it prints no value). Asking for the
# dashboard without MFA_ENV_FILE is refused unless MFA_ALREADY_CONFIGURED=1 (a disposable stack that already has the key).
set -euo pipefail
: "${PROJECT:?}" "${COMPOSE_FILES:?}" "${OVERRIDE:?}" "${HEALTH_URL:?}" "${GUARD_CONTAINERS:?GUARD_CONTAINERS is required (database and worker names)}"
ORDER="metering activity topics signals recommendations preferences questions practice history progress adaptive dashboard"
pair() { case "$1" in
  activity) echo "TEACHER_ACTIVITY_ENABLED|VITE_TEACHER_ACTIVITY_ENABLED";; topics) echo "TEACHER_TOPICS_ENABLED|VITE_TEACHER_TOPICS_ENABLED";;
  signals) echo "TEACHER_SIGNALS_ENABLED|VITE_TEACHER_SIGNALS_ENABLED";; recommendations) echo "|VITE_TEACHER_RECOMMENDATIONS_ENABLED";;
  preferences) echo "STUDENT_PREFERENCES_ENABLED|VITE_STUDENT_PREFERENCES_ENABLED";; questions) echo "PRACTICE_QUESTIONS_ENABLED|VITE_PRACTICE_QUESTIONS_ENABLED";;
  practice) echo "STUDENT_PRACTICE_ENABLED|VITE_STUDENT_PRACTICE_ENABLED";; history) echo "PRACTICE_HISTORY_ENABLED|VITE_PRACTICE_HISTORY_ENABLED";;
  progress) echo "LEARNING_PROGRESS_ENABLED|VITE_LEARNING_PROGRESS_ENABLED";; adaptive) echo "ADAPTIVE_RECOMMENDATIONS_ENABLED|VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED";;
  metering) echo "LLM_USAGE_METERING_ENABLED|";; dashboard) echo "LLM_USAGE_DASHBOARD_ENABLED|VITE_LLM_USAGE_DASHBOARD_ENABLED";; *) return 1;; esac; }
for s in "$@"; do pair "$s" >/dev/null || { echo "FAIL unknown switch $s"; exit 1; }; done
WANT_DASHBOARD=false; for s in "$@"; do [ "$s" = dashboard ] && WANT_DASHBOARD=true; done
if [ -n "${MFA_ENV_FILE:-}" ]; then
  [ -f "$MFA_ENV_FILE" ] || { echo "FAIL MFA_ENV_FILE does not exist (the owner creates it; this script does not read it)"; exit 1; }
  if git -C "$(dirname "$MFA_ENV_FILE")" rev-parse --is-inside-work-tree >/dev/null 2>&1; then echo "FAIL MFA_ENV_FILE must be outside any git work tree"; exit 1; fi
fi
if $WANT_DASHBOARD && [ -z "${MFA_ENV_FILE:-}" ] && [ "${MFA_ALREADY_CONFIGURED:-}" != 1 ]; then
  echo "FAIL the dashboard needs MFA_MASTER_KEY in the API: set MFA_ENV_FILE (owner's file) or MFA_ALREADY_CONFIGURED=1"; exit 1
fi
# COMPOSE_FILES is separated by "|" (the owner's folder path contains a space). PROJECT_DIR is optional (--project-directory).
IFS='|' read -ra CF <<< "$COMPOSE_FILES"; FILES=(); for f in "${CF[@]}"; do FILES+=(-f "$f"); done
[ -z "${PROJECT_DIR:-}" ] || FILES=(--project-directory "$PROJECT_DIR" "${FILES[@]}")
if git -C "$(dirname "$OVERRIDE")" rev-parse --is-inside-work-tree >/dev/null 2>&1; then echo "FAIL the override file must be outside any git work tree"; exit 1; fi
before=""; for c in $GUARD_CONTAINERS; do id=$(docker inspect -f '{{.Id}}' "$c" 2>/dev/null) || { echo "FAIL guarded container $c does not exist"; exit 1; }; before+="$c=$id "; done
{ echo "services:"; echo "  backend:"
  if $WANT_DASHBOARD && [ -n "${MFA_ENV_FILE:-}" ]; then echo "    env_file:"; echo "      - \"$(printf '%s' "$MFA_ENV_FILE" | sed 's#\\#/#g')\""; fi
  echo "    environment:"
  for n in $ORDER; do p=$(pair "$n"); b=${p%%|*}; [ -n "$b" ] || continue; v=false; for s in "$@"; do [ "$s" = "$n" ] && v=true; done; echo "      $b: \"$v\""
  done
  echo "  frontend:"; echo "    environment:"
  for n in $ORDER; do p=$(pair "$n"); f=${p##*|}; [ -n "$f" ] || continue; v=false; for s in "$@"; do [ "$s" = "$n" ] && v=true; done; echo "      $f: \"$v\""
  done; } > "$OVERRIDE"
docker compose -p "$PROJECT" "${FILES[@]}" -f "$OVERRIDE" up -d --no-deps --no-build backend frontend >/dev/null
for i in $(seq 1 90); do [ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] && break; sleep 1; done
[ "$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL")" = 200 ] || { echo "FAIL api not healthy"; exit 1; }
after=""; for c in $GUARD_CONTAINERS; do after+="$c=$(docker inspect -f '{{.Id}}' "$c") "; done
[ "$before" = "$after" ] || { echo "FAIL a guarded container changed"; exit 1; }
# read back what the two recreated containers really received
envof() { docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$(docker compose -p "$PROJECT" "${FILES[@]}" ps -q "$1")"; }
BE=$(envof backend); FE=$(envof frontend)
for n in $ORDER; do p=$(pair "$n"); b=${p%%|*}; f=${p##*|}; want=false; for s in "$@"; do [ "$s" = "$n" ] && want=true; done
  if [ -n "$b" ]; then got=$(printf '%s\n' "$BE" | sed -n "s/^$b=//p"); [ "$got" = "$want" ] || { echo "FAIL backend $b is '${got:-unset}', expected $want"; exit 1; }; fi
  if [ -n "$f" ]; then got=$(printf '%s\n' "$FE" | sed -n "s/^$f=//p"); [ "$got" = "$want" ] || { echo "FAIL frontend $f is '${got:-unset}', expected $want"; exit 1; }; fi
done
if $WANT_DASHBOARD && [ -n "${MFA_ENV_FILE:-}" ]; then
  printf '%s\n' "$BE" | grep -q '^MFA_MASTER_KEY=.' || { echo "FAIL the backend has no MFA_MASTER_KEY although MFA_ENV_FILE was given"; exit 1; }
  echo "NOTE MFA_MASTER_KEY is present in the backend (value not read or printed)"
fi
echo "PASS switches on: ${*:-none}; environment read back matches; guarded containers unchanged: $GUARD_CONTAINERS"
