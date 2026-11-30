# Proposal: pedagogical recommendations for the owning teacher (experimental)

Status: planned and, on 2026-11-30, **authorised for implementation** by the owner. Commit, push,
Pull Request, merge, deployment, enablement and any use with real students are not authorised.

## Why

The teacher can see which topics are cited most (Feature 3) and where students wrote that something
was not understood (Feature 4), but not what could be done about either (roadmap Feature 7,
`docs/roadmap.md`). Both figures already exist and are aggregate, so a first increment needs no new
reading of data.

## What Changes

- A new read-only teacher view, **recommendations**, built in the browser from the two existing
  reads: the topic ranking and the topics worth reviewing.
- Three kinds of suggestion with **fixed Spanish texts**: deepen a content, reinforce a concept and
  propose practice. No model, no generated text.
- The two kinds of evidence stay apart: **frequency of consultation** supports only "deepen";
  **possible difficulty** supports only "reinforce". Each suggestion comes with its own evidence and
  an idea of practice on the pages of the topic.
- No score, no priority order, no combined verdict, nothing inferred from the absence of a topic,
  and nothing stored (no decision of the teacher either).
- A switch of its own for the view, **off by default** (approved by the owner on 2026-11-30 as a
  new public frontend variable, design D6), on top of the three existing backend switches.
- Scope wording added to `docs/base-standards.md` §8 and `openspec/config.yaml` (authorised).

**Out of scope:** any backend, API, database or retrieval change; any new request parameter,
threshold or figure; any per-student view or reading of messages; models, embeddings or external
services; generating exercises (Feature 6); anything shown or sent to students; storing, rating or
dismissing suggestions; any change to the dashboard, the ranking or the signals views; real data.

**Scope check:** outside the approved MVP. The owner extended R-D1 to this experimental scope alone,
with fictitious data and switched off.

## Capabilities

### New Capabilities

- `teacher-recommendations`: what the owning teacher is suggested about the topics of a subject,
  from which published figures, and what the view must say about their limits.

### Modified Capabilities

None. `teacher-topic-ranking` and `teacher-learning-signals` (changes not yet archived) are consumed
as they are.

## Impact

- **Code (at implementation):** `frontend/` only: a page, a route, a pure rules module, strings, a
  feature switch, a link on the subject page, tests.
- **`docs/api-spec.yml`, `docs/data-model.md`:** no change.
- **Authorization and isolation:** none new. The backend keeps deciding: only the owning teacher
  reads the two sources, and only while `TEACHER_ACTIVITY_ENABLED`, `TEACHER_TOPICS_ENABLED` and
  `TEACHER_SIGNALS_ENABLED` are on. The frontend switch hides the view; it protects nothing.
- **Personal data (GDPR / Ley 25.326):** no new data is read, derived about a person, stored or
  sent. The source figures are **not anonymous** (open risks TD-069, TD-071, TD-073, TD-074,
  TD-078, TD-079); presenting them as advice can make a conclusion about a small group easier to act on.
- **External services (Gemini):** none.
- **Depends on:** Features 3 and 4, merged in `main` (PR #39 and #40), switched off, not archived.
- **Blocked for real students:** legal evaluation, pedagogical validation of the signal and of the
  suggestions, and the conditions already registered (TD-003, TD-063, TD-064, TD-072).
