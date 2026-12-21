#!/usr/bin/env bash
# Runs the real-backend Playwright specs against the DISPOSABLE stack only (ports 15173/18000).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
eval "$(python - <<'PY'
import json, sys
sys.path.insert(0, ".")
from eavlib import load_world
w = load_world(); u = w["users"]
for role, key in (("TEACHER", "docente1"), ("STUDENT", "alumno01"), ("ADMIN", "admin1")):
    print(f"export E2E_{role}_EMAIL='{u[key]['email']}'; export E2E_{role}_PASSWORD='{u[key]['password']}'")
print(f"export E2E_ADMIN_TOTP_SECRET='{u['admin1']['totp']}'")
PY
)"
sleep $((31 - $(date +%s) % 30))   # a TOTP code is accepted once: wait for the next 30 s window
export E2E_REAL_BACKEND=1 E2E_BASE_URL=http://localhost:15173 E2E_API_URL=http://localhost:18000/api/v1
cd "$1" && shift && npm run test:e2e -- --workers=1 "$@"
