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
- [ ] 3.2 Pull request opened, CI green, owner review (no merge, no archive without authorisation)
