## Context

`vite` is a development dependency (`^8.3.5`) locked at 8.3.5. Vitest 5 and `@vitejs/plugin-react` 6 sit on it. The patched release 8.3.7 is a patch bump inside the same minor line, so peer ranges are expected to hold; this is verified, not assumed.

## Decisions

1. **Minimal bump.** `npm install vite@8.3.7 --save-dev --package-lock-only` first, then `npm ci` to prove the lock is consistent. The diff must touch `vite` and, at most, packages that the new `vite` release requires; any other change is reverted and reported.
2. **Test, not just a bump.** A unit test in `backend/tests/unit/test_repository_security.py` (the file that already parses repository files) reads the lock and checks `vite` against a table of recorded advisories. It is written first and shown failing on 8.3.5 (TDD evidence), then passing; a mutation check restores the old version in a temporary copy and shows the failure.
3. **No operational change.** The owner's frontend container runs from a bind-mounted worktree and its own image; nothing here rebuilds or restarts it. Its exposure stays loopback-only (`127.0.0.1:5173`).
4. **Out of scope:** `server.host`, Dockerfile, compose, Dependabot configuration, and the remaining vulnerable ranges of the advisory (other minor lines) because the locked line is 8.3.x.

No architecture-affecting decision is involved.

## Risks

- A regression in dev server, build or Vitest: covered by lint, `tsc`, the full Vitest run and `npm run build`.
- The lock diff drags unrelated upgrades: covered by decision 1.
