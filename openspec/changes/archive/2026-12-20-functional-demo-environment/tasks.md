## 1. Planning
- [x] 1.1 Owner approval of the isolated demo on ports 15173/18000 and of the read-only dump (2026-12-20)
- [x] 1.2 Proposal, spec, design and tasks; `openspec validate functional-demo-environment --strict`

## 2. Implementation (outside application code)
- [x] 2.1 `demo-stack.sh` (build, admin, start, stop, status, down), `purge.sql`, `spread.sql`
- [x] 2.2 Build verified: migrated to head, data copied read-only, purge assertions, spread assertions, services up
- [x] 2.3 Verified: teacher routes (activity, topics, signals) and student routes (history, progress, recommendations), CORS from the demo web origin, 11 of the 12 switches on (the administrator dashboard is optional)
- [x] 2.4 Verified: the owner's db and worker containers unchanged, 13 of 40 Gemini calls unchanged

## 3. Documentation and delivery
- [x] 3.1 Usage guide and execution report under `reports/`
- [x] 3.2 Pull request #150 opened, CI green
- [x] 3.3 Independent adversarial review (report `reports/2026-12-20-adversarial-review.md`); findings fixed in code, spec and docs
- [x] 3.4 Entries TD-116 in `docs/technical-debt.md` and L87 in `docs/lessons-learned.md` for the citation limitation (owner approved on 2026-12-20)
- [x] 3.4b Fixes validated on a second disposable demo (`DEMO_NAME=v2`), first demo untouched
- [x] 3.4d Diagnosed and corrected the involuntary reload of the demo page every 30 s: the relays left `timeout=5` on the data socket, which cut idle connections (the Vite HMR WebSocket) and made Vite reload the page. Fix in `relay()` plus the command `demo-stack.sh relays`; only the two relays of the running demo were recreated. Verify: `reports/2026-12-20-relay-reload-fix.md` and `reports/evidence/demo/relay-fix/` (before FAIL with 3 loads in 70 s, after PASS on the login page, a student and a teacher over 100 s)
- [x] 3.4e The owner's stack on 5173/8000 was only visited anonymously for 70 s as a control (no sign-in, no write); no authentication code, standard or installed workflow was changed. Verify: `reports/2026-12-20-relay-reload-fix.md`, section Scope
- [x] 3.4f The owner repeated the manual test of the demo on localhost:15173 after the relay fix and confirmed that the session is no longer lost during navigation (owner's message of 2026-12-20; accounts and duration not stated). Verify: `reports/2026-12-20-relay-reload-fix.md`, section Owner's manual validation
- [x] 3.4g Controls before closing: `openspec validate --all --strict`, CI of the fix commit `bcb17a3` (green; the CI of the later documentation commits is read in the pull request), the two automated review findings answered (relay: fixed; attempt order: latent, 0 groups affected, comment corrected) and the recommendation GO/NO-GO. Verify: `reports/2026-12-20-relay-reload-fix.md`, section Closing controls
- [x] 3.4c Owner review and authorisation to merge and archive (owner's message of 2026-12-20)
- [x] 3.5 Recorded: the running demo mounts the code of the worktree `AsistenteIA-demo-wt`, which therefore is NOT removed at closure; remove it only after `demo-stack.sh down` (listed in the closing report)
