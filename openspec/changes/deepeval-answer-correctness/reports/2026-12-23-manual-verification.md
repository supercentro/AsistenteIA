# Manual verification (tasks 5.2, 9.1, 9.2)

No real provider call was made.

## Offline checks (`--network none`)

`python verify_offline.py` in the DeepEval image, after the last change: all checks passed. Requests received equal
requests counted in every scenario (normal 88, cap 5, passing error 89, server error 6, wrong shape 4, out of range
4); gates E4 to E6 true in the normal and passing-error runs and not measured in the others; no file opened for
writing; only `127.0.0.1` looked up. The RAGAS `verify_offline.py` also passed with only `127.0.0.1`, run after the
gate change.

## By hand

1. `python -m tests.evaluation.judge export --create-schema --source <2026-12-05 answers> --out scoring-input.json`
   (disposable database): 32 cases, 32 with an approved reference.
2. `score.py --input scoring-input.json --max-requests 200 --stub-url <stand-in>`: exit 0, 88 requests, gates passed.
3. `compare` of that trial against itself: exit 0.
4. `export-results` of that trial: 32 cases, `trial_passed` true.
5. `export-results` of the archived RAGAS baseline (`ragas-baseline-quality-results.json`, 32 cases); `compare` of the
   baseline against itself: 0 incompatible, 0 regressions, 96 judged figures. The archived report is unchanged.

The figures of a stand-in run measure nothing about the answers. The archived RAGAS report has a path longer than
Windows accepts in this worktree unless it is passed as an absolute path.

## Not applicable

curl and Playwright E2E: no endpoint, and no file under `frontend/` or `backend/app`, changed.
