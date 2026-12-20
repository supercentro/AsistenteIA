## 1. Preparation
- [x] 1.0 Step 0: branch `feature/functional-test-scenario-data` from `main` (worktree `AsistenteIA-fts-wt`).
- [x] 1.1 Verify the week boundary against the code (`activity_service.py`) and record it in the report. *(report section 2)*
- [x] 1.2 Write the academic material (4 PDFs per subject with bookmarks) and the loaders under `reports/evidence/scenario/`; test the loaders and the PDF reading on a disposable stack or by dry run before touching the persistent database. *(PDFs read back with the worker image's `pypdf`: 3 pages, 3 bookmarks each; loaders ran on the owner's stack step by step because every step was additive and resumable)*

## 2. Persistent database (owner authorised 2026-12-20)
- [x] 2.1 Preflight (state, switches, budget, guarded containers) and a fresh verified backup with a disposable restore proof. *(backup `asistenteia_stageB_20261220T152302Z`; the preflight reports two expected differences: switches on and the synthetic accounts)*
- [x] 2.2 Create the two `[PRUEBA]` subjects, upload the documents, enrol the 12 students, verify the topics.
- [x] 2.3 Chat activity through the temporary second API (no Gemini), then remove it.
- [ ] 2.4 Generate the question bank with the provider (8 calls, `CHAT_LLM_MAX_ATTEMPTS=1`), publish, restore the default. *(PARTIAL 2026-12-20: 6 of 8 generations done and published; the 7th timed out (502), not retried; default restored. Open: documents 3 and 4 of Inteligencia Artificial, 2 calls, pending the owner's authorisation to retry)*
- [ ] 2.5 Saved practice of the student profiles; verify the student views. *(PARTIAL: 55 attempts saved for the documents that have questions; the practice of the two pending documents is resumable with deterministic keys)*
- [x] 2.6 Final state: switches, guarded containers, calls counted, rows per subject.

## 3. Deliverables
- [x] 3.1 Scenario report with evidence (no credentials, no addresses beyond the synthetic domain).
- [x] 3.2 Functional test guide per role with the expected results of the 12 functionalities and what appears only after the week closes.
- [x] 3.3 Review of existing unit tests (none affected), documentation check (`docs/` unchanged), `openspec validate --strict`. *(no unit test or doc affected; `docs/` unchanged)*
- [x] 3.4 Publish the pull request for the owner's review; no merge, no archive. *(PR opened; no merge, no archive)*
