#!/usr/bin/env bash
# FOR THE OWNER ONLY, in the owner's own terminal. The agent never runs it and never sees what it handles.
# It refuses to run without a terminal on both stdin and stdout, or inside Claude Code (CLAUDECODE is set there).
# What it does, one subcommand at a time (block F of the stage B plan, after the owner authorises the block):
#   make-key <file>            creates <file> with one line MFA_MASTER_KEY=<random>, mode 600; refuses an existing file or a
#                              place inside a git work tree. Prints no value. The same file feeds activate-switch.sh
#                              (MFA_ENV_FILE) and the enrolment below.
#   create-admin <email>       creates the administrator (this script asks for the password in your terminal, hidden); <email> must end in
#                              @seed.example.com
#   enroll <email>             runs admin-mfa-enroll with the key from <file>; the otpauth:// URI and the Base32 secret appear
#                              ONLY in your terminal, once: add them to your authenticator app. Nothing is written or logged.
#   (recovery: the CLI has admin-mfa-reset; the window plan says when to use it)
# Environment (all yours): PROJECT, PROJECT_DIR, COMPOSE_FILES (separated by |, the chain that includes the cli image of 0019),
#                          MFA_ENV_FILE (the file made by make-key).
set -euo pipefail
if [ ! -t 0 ] || [ ! -t 1 ] || [ -n "${CLAUDECODE:-}" ]; then echo "REFUSED: run this in your own terminal, not through the agent"; exit 2; fi
cmd="${1:-}"; arg="${2:-}"
git_free() { ! git -C "$(dirname "$1")" rev-parse --is-inside-work-tree >/dev/null 2>&1; }
compose() { IFS='|' read -ra CF <<< "$COMPOSE_FILES"; F=(); for f in "${CF[@]}"; do F+=(-f "$f"); done
  [ -z "${PROJECT_DIR:-}" ] || F=(--project-directory "$PROJECT_DIR" "${F[@]}"); docker compose -p "$PROJECT" "${F[@]}" "$@"; }
domain_ok() { case "$1" in *@seed.example.com) ;; *) echo "REFUSED: only @seed.example.com addresses"; exit 2;; esac; }
case "$cmd" in
  make-key)
    [ -n "$arg" ] || { echo "usage: $0 make-key <file>"; exit 2; }
    [ ! -e "$arg" ] || { echo "REFUSED: $arg exists; this script never overwrites a key"; exit 2; }
    git_free "$arg" || { echo "REFUSED: the file must be outside any git work tree"; exit 2; }
    ( umask 077; printf 'MFA_MASTER_KEY=%s\n' "$(python -c 'import secrets; print(secrets.token_hex(32))' 2>/dev/null || python3 -c 'import secrets; print(secrets.token_hex(32))')" > "$arg" )
    echo "created $arg (value not shown). Keep a copy somewhere safe: without it the administrator cannot sign in.";;
  create-admin)
    : "${PROJECT:?}" "${COMPOSE_FILES:?}"; domain_ok "$arg"
    # The password is typed here, in your terminal (no echo), and goes to the command on its standard input: no Docker terminal is needed.
    read -rsp "Password for the administrator (not shown): " pw1; echo; read -rsp "Repeat it: " pw2; echo
    [ -n "$pw1" ] && [ "$pw1" = "$pw2" ] || { echo "REFUSED: empty or different passwords"; exit 2; }
    printf '%s\n' "$pw1" | compose --profile cli run --rm --no-deps -T cli create-admin --email "$arg" --name "Administrador sintetico" --password-stdin; unset pw1 pw2;;
  enroll)
    : "${PROJECT:?}" "${COMPOSE_FILES:?}" "${MFA_ENV_FILE:?}"; domain_ok "$arg"
    [ -f "$MFA_ENV_FILE" ] || { echo "REFUSED: MFA_ENV_FILE does not exist"; exit 2; }
    ( set -a; . "$MFA_ENV_FILE"; set +a; compose --profile cli run --rm --no-deps -T -e MFA_MASTER_KEY cli admin-mfa-enroll --email "$arg" );;
  *) echo "usage: $0 make-key <file> | create-admin <email> | enroll <email>"; exit 2;;
esac
