# Verification report: frontend-vite-security-update (2026-12-20)

## Advisory
GHSA-p4f5-76q4-ffq7 (CVE-2026-140097), Dependabot alert 41, critical, open since 2026-12-17. Package `vite`, ranges `>= 8.3.0 < 8.3.7` (this line), also `>= 8.2.0 < 8.2.5`, `>= 8.0.0 < 8.1.7`, `>= 7.0.0 < 7.3.8`, `>= 4.0.0 < 6.4.6`. The repository locked 8.3.5 (`^8.3.5`). Condition to be exploitable: the dev server is exposed to the network. Fixed version for this line: 8.3.7 (published on npm, checked with `npm view`). It is the only open alert.

## Minimal update
- `frontend/package.json`: `vite` `^8.3.5` -> `^8.3.7`.
- `frontend/package-lock.json`: `vite` 8.3.5 -> 8.3.7. Other entries that changed are exactly what Vite 8.3.7 requires (`rolldown` `~1.2.18`; lock resolves 1.2.19): `rolldown` and its 15 platform bindings 1.2.15 -> 1.2.19, `@oxc-project/types` 0.155.0 -> 0.156.0, and the optional WASM binding with its dependencies (`@rolldown/binding-wasm32-wasi`, `@napi-rs/wasm-runtime`, `@emnapi/core`, `@emnapi/runtime`, `@emnapi/wasi-threads`, `@tybys/wasm-util`, `tslib`, all optional and not installed on Windows or Linux x64 glibc). No other package changed. `vitest`, `@vitejs/plugin-react`, `@tailwindcss/vite` and `msw` dedupe to the same Vite 8.3.7.

## TDD evidence (backend test run in a throwaway container of an existing project image with `pytest`, `ruff` installed in a temporary folder; the host blocks the new virtual environment (Application Control, os error 4551), which was not worked around)
- Failing first, on 8.3.5: `AssertionError: GHSA-p4f5-76q4-ffq7: vite 8.3.5 is affected; use 8.3.7 or later`; 1 failed, 10 passed.
- After the update: `tests/unit/test_repository_security.py` 11 passed.
- Mutation check: the previous lock file in a copy (`REPO_UNDER_TEST`) makes the new test fail with the same message.
- `ruff check --no-cache` and `ruff format --check --no-cache` on the changed file: clean. `mypy` was not run (also blocked on this host). `mypy --strict` covers `backend/app`, not `backend/tests`, so the new test has no type check; ruff covers it.

## Frontend gates (host, no port of the owner's stack used)
`npm ci` from the lock; `eslint` clean; `prettier --check` clean; `tsc -b --noEmit` clean; `vitest run`: 71 files passed, 1193 passed and 1 skipped; `npm run build` succeeded (Vite 8.3.7).

## Manual check of the patched dev server
A throwaway dev server (`--host 127.0.0.1 --port 5199`, started and stopped by its process id, which matched the start time) reported `VITE v8.3.7`. `GET /` gave 200; `GET /@fs/<decoy file outside the project>` gave 403; the injection request of the advisory (`/@id/__vite-browser-external:` with the crafted suffix) did not serve the decoy file: a later `GET /@fs/<decoy>` gave 403 and its body did not contain the canary text. The decoy folder was removed. This shows no file was served by 8.3.7; no negative control on 8.3.5 was run, so it does not prove that the request detects the flaw (the advisory's own proof of concept is the reference). The owner's port 5173 kept answering 200 throughout and was not touched.

## Not done, by design
- Owner's stack not rebuilt or restarted: its frontend container keeps running 8.3.5 on loopback only until the owner authorises a rebuild.
- Playwright E2E suite not run: no application code changed and the suite would hit the owner's ports; the Vitest suite, type check and production build cover the toolchain change. CI runs the same gates.
- `docs/` unchanged (nothing in the API, data model or standards is affected). `docs/technical-debt.md` not edited.

## Adversarial review (independent subagent, 2026-12-20)
Verdict PASS WITH GAPS, no blocker or major. Verified: advisory ranges and patched version, `vite` 8.3.7 integrity and provenance, every changed lock entry required by vite 8.3.7 (all `resolved` URLs on registry.npmjs.org, no new install script, WASM chain optional), Node engines compatible with `node:24-slim`, no scope creep. Minor gaps and their handling: (1) only the 8.3.x range was enforced -> the test now records all five vite ranges of the advisory; (2) pre-release versions parsed as releases -> now rejected; (3) nested `vite` copies and a missing key -> the test now scans every `vite` entry and fails with a clear message; (4) the manual check had no negative control -> wording softened above; (5) mypy wording -> corrected above; (6) CI conclusion re-checked before the GO/NO-GO.
