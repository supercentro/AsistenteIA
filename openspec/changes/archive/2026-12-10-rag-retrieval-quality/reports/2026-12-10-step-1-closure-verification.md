# Verification of the closure branch (step 1), 2026-12-10

Branch `feature/rag-retrieval-quality-closure` from `main` e7a52ca. No file under `backend/app`.

- Tests first: `_failing_run_step1_closure.txt` (5 failed, 2 passed). The two that passed before the change (a new kind needs a split or a history) passed trivially, because the loader rejected the unknown kind; they are meaningful only after it.
- ruff check, ruff format --check, `mypy --strict app tests/evaluation`: clean. Unit suite: 2445 passed, 11 skipped, 2 xfailed.
- Historical comparability: `python -m tests.evaluation --embedder fake` on a disposable PostgreSQL, run on `main` and on the branch: both load `v0.2-draft`, 76 cases, digest `568aef76a3d0…` (the one of the earlier reports), and the two JSON reports have 0 differences. A fake embedder proves that the code path and the numbers it derives are unchanged, not the quality of retrieval.
- `--golden-set tests/evaluation/golden_set_v0_3` runs: 154 cases.
- No Gemini call; the real-request ledger is untouched.
- Not run: integration tests against the database (no production or integration code changed; CI runs them), a manual endpoint test (no endpoint changed), a new adversarial review of this branch (test data, a message and documentation; the reviews of the experiment are in this folder).
