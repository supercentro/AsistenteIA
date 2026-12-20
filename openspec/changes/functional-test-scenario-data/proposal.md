## Why

The owner wants a realistic, fully synthetic scenario on the local stack (port 5173) to test the twelve optional functionalities by hand, find defects and missing features and judge the user experience. Stage B of `experimental-activation-verification` loaded only a minimal world (3 small subjects, 22 questions, 5 practice questions). This change loads two richer subjects and a guide per role.

## What Changes

- Two synthetic subjects, `[PRUEBA] Bases de Datos` (teacher01) and `[PRUEBA] Inteligencia Artificial` (teacher02), each with 4 PDF documents of coherent academic content, bookmarks that define the topics, and all 12 existing synthetic students enrolled (`@seed.example.com`).
- Chat activity through the temporary second API with the substitute model (no Gemini), planned so that some topics reach the minimum group of 5 students and others do not, with the catalogue phrases of the learning signals and "no material" questions.
- A bank of practice questions per document generated ONCE per document with Gemini (count 6, 8 calls in total, `CHAT_LLM_MAX_ATTEMPTS=1` so no hidden retry), published by the owning teacher.
- Saved practice attempts of student profiles (strong, medium, weak, improving, declining, irregular, reader only, no practice) so history, progress, evolution and the adaptive recommendations have data.
- Scripts and evidence under `reports/evidence/scenario/`, a scenario report and a functional test guide per role (administrator, teacher, student) with the expected results of each of the 12 functionalities.

Out of scope: application code, `docs/`, standards, skills, hooks, the installed workflow, the owner's personal accounts, the `[DEMO]` and `[EAV]` data, real students, any shift of dates, and any Gemini call beyond the budget (4 used + 8 planned of 40, at most 10 in this step).

## Capabilities

### New Capabilities
- `functional-test-scenario`: the synthetic scenario for manual functional testing: its content, its guards (domains, budget, order) and its removal procedure.

### Modified Capabilities
None.

## Impact

Writes synthetic rows to the persistent database of the owner's local stack, with a verified backup first and the existing audit and metering. No change to authorization, data isolation, privacy rules or contracts; `docs/api-spec.yml` and `docs/data-model.md` do not change. Real dates are kept (weeks Monday to Sunday UTC; a week counts as ended one hour after its Sunday): activity created before Monday 2026-12-21 00:00 UTC belongs to the week 14-20 December and the teacher aggregates show it from 01:00 UTC that day.
