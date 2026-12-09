# Independent adversarial review (separate subagent, clean context, read-only)

Date: 2026-12-08. Verdict of the reviewer: **GO with fixes**, no blocker.

Verified by the reviewer: the four SHAs match their release tags (`gh api`); the diff of `ci.yml` touches only the six `uses:` lines; the CodeQL inputs and permissions are valid; `dependabot.yml` is schema-valid; no scope creep; `protect-main` unchanged.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | major | Rollback claims false as written: the tests assert that each control exists, so deleting only a file leaves the job `backend` red | Rollback unit redefined as files **plus** the control's own tests (design, `docs/development_guide.md`); `rollback-check.md` rerun with the tests named per control |
| 2 | major | The spec said Dependabot security updates SHALL be enabled, but the setting is off; `SECURITY.md` promises private vulnerability reporting, which is off | Spec says "once the owner authorises that setting (task 3.9)"; task 3.9 states `SECURITY.md` is not merged before private vulnerability reporting is on (or both together). **Still open for the owner** |
| 3 | minor | `patterns: ["*"]` grouped major bumps (D-S3 says minor and patch) | `update-types: [minor, patch]` added and tested; majors arrive one by one |
| 4 | minor | Tests missed `*.yaml`, composite actions and `uses:` on the next line or in flow style | Glob `*.y*ml` plus `actions/**/action.y*ml`; such `uses:` forms fail the test (mutations m8, m11) |
| 5 | minor | Secret check only matched `${{ secrets.` | Matches `secrets` inside any `${{ }}` and `secrets: inherit`, comments ignored (m9); the Python `secrets.token_urlsafe` of `ci.yml` is not a false positive |
| 6 | minor | Over-coupling to the exact job set and audit steps | `>=` the required jobs; audit steps must start with "Dependency audit" and have `continue-on-error` |
| 7 | minor | "Paid plan needed" for CodeQL and secret scanning stated as fact for private repos | `(verify)` added in `docs/development_guide.md` |
| 8 | minor | Nothing said to delete `codeql.yml` when privatising | Sentence added to design, the guide and TD-090 |
| 9 | minor | CodeQL upload for fork and Dependabot pull requests (read-only token) not tested | Marked "verify at the first Dependabot pull request" in design and guide |
| nit | nit | Public-issue fallback in `SECURITY.md`; comment-vs-SHA match; commit count | "without technical details" emphasised and tested; the comment shape-only check is documented (match recorded in `action-shas.txt`); "Five commits" |
