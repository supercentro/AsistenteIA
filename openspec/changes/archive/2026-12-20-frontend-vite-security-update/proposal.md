## Why

Dependabot alert 41 (critical, opened 2026-12-17) reports GHSA-p4f5-76q4-ffq7 (CVE-2026-140097) against `vite` 8.3.5, the version locked in `frontend/package-lock.json`: an HTTP request to a network-exposed Vite development server can run code on the server. The vulnerable range is `>= 8.3.0, < 8.3.7` and the fixed version is 8.3.7. It is the only open alert of the repository.

Assessed on 2026-12-20 (report of change `experimental-activation-verification`): the package is a development dependency, the advisory applies only when the dev server is exposed to the network, and the stack publishes it only on `127.0.0.1:5173`, so the practical risk is low. The alert is still critical, open and trivially closable, and the same lock file feeds CI and any rebuilt frontend image.

## What Changes

- Raise `vite` to 8.3.7 in `frontend/package.json` (floor `^8.3.7`) and `frontend/package-lock.json`, with the smallest possible lock diff (no other package is upgraded on purpose).
- Add one test to `backend/tests/unit/test_repository_security.py` that parses the lock file and fails when the locked `vite` falls in an advisory range recorded in the test.
- Record the verification (advisory, versions, test runs) in a report of the change.

Out of scope: any other dependency, the Vite configuration (`server.host`), the Dockerfile, the compose files, rebuilding or restarting the owner's stack (the owner's frontend container keeps running 8.3.5 until the owner authorises a rebuild), CI, the installed workflow, standards, skills, hooks and `docs/`. No change to authorization, data isolation, personal data or Gemini; no change to `docs/api-spec.yml` or `docs/data-model.md`.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `repository-security`: adds a requirement that the locked frontend toolchain does not sit in a known critical advisory range.

## Impact

Frontend build and test toolchain only. Risk: a patch release of Vite changes behaviour of the dev server, build or Vitest; mitigated by running lint, types, unit tests, the production build and the real-backend checks that do not touch the owner's ports.
