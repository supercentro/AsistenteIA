# Proposal: topics worth reviewing

Status: **experimental implementation authorised** on 2026-11-29
(`reports/2026-11-29-step-0-authorisation.md`). Decisions D1 to D7 were taken on 2026-11-28
(`design.md`). The Spanish copy was approved on 2026-11-29
(`reports/2026-11-29-step-12-owner-decisions.md`). No
commit, Pull Request or enablement is authorised.

## Why

The topic ranking says what is consulted most, not what is hard (`docs/roadmap.md`, "Frequency is not
difficulty"). The teacher cannot tell a popular topic from one where students say they did not understand.
Roadmap Feature 4 asks for transparent rules whose result is a *possible* difficulty to check, never
a finding.

## What Changes

- A read-only, aggregate view for the owning teacher, **topics worth reviewing**, over the same
  topics and window as the topic ranking.
- First candidate signal: a question matches a catalogue of expressions of difficulty (a versioned Spanish catalogue,
  reviewable by a teacher, **not validated pedagogically**; technical validation by proxy in `design.md`). A follow-up chain (a first question and three
  follow-ups) stays a separate candidate that needs its own independent validation and is not part
  of this change's implementation.
- A topic is listed only with at least 5 students with a signal and 5 without; the view states the
  rules, the figures, what it leaves out and the other explanations. The rule does **not** stop a
  teacher with controlled accounts from learning exact figures (`design.md`, Risks).
- A third switch, off by default, on top of the activity and topics switches (new settings approved
  on 2026-11-29).
- The dashboard and the topic ranking are not modified; the entry point is on the subject page.

**Out of scope:** any per-student view, score or grade; showing or storing question text; a model or
embeddings reading questions (possible later evolution); a catalogue editor; stored signals or new
tables; topics without PDF pages; notifications; recommendations (Feature 7); anything shown to
students; any change to the dashboard, the ranking, retrieval or the chat; any use with real data.

**Scope check:** outside the approved MVP (`docs/base-standards.md` §8). The owner extended R-D1 to
this change for fictitious data only (D1); the wording of the standards was added on 2026-11-29,
with a profiling exception limited to this change.

## Capabilities

### New Capabilities
- `teacher-learning-signals`: aggregate per-topic signals of possible non-understanding for the
  teacher who owns the subject.

### Modified Capabilities
<!-- None. The activity dashboard and the topic ranking keep their requirements. -->

## Impact

- **Authorization and isolation:** owner of the subject only; enrolled students only; one subject.
- **Personal data:** a new processing of the **text of students' questions**, in memory; today the
  activity reads only answer text. The result suggests that students did not understand something,
  which is more sensitive than a count. The consent text does not name this purpose.
- **External services:** none. Gemini is not involved.
- **Contracts:** `docs/api-spec.yml` gains one read operation. `docs/data-model.md` gains a note
  on what teacher statistics read; no schema change and no migration.
- **Documentation changed with the owner's authorisation of 2026-11-29:** `docs/base-standards.md` §8 and §9.4,
  `docs/backend-standards.md` §9, `docs/frontend-standards.md` §5, `docs/data-model.md`,
  `openspec/config.yaml`, `docs/roadmap.md`.
- **Code:** a service and a repository read beside the topic ranking; one teacher page; new Spanish
  copy to approve.
- **Depends on** the topic definitions and ranking of `frequent-questions-and-topics` (merged, not
  archived).
