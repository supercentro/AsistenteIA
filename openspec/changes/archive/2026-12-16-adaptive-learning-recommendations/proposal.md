# Proposal

## Why

`student-learning-progress` shows a student what happened in their own saved practice (evolution, coverage, overview) and deliberately says nothing about **what to do next**. `practice-assessment` marks a topic "to reinforce" only inside one subject's history, and the practice screen suggests pages to re-read only for the visit in progress. A student who has practised several documents still has to read three screens and decide alone where to go. The owner asked for personalised learning recommendations based on performance, progress and difficulties, so that the existing figures answer "what should I practise now, and why".

## What Changes

- **One read route per subject** that returns, for the calling student only, a short ordered list of what to practise next, each item with the fixed rule that produced it and the figures behind it. It is **derived on reading** from the saved practice that already exists; nothing is stored, no model is called and nothing is sent to a provider.
- **Four fixed rules**, in this priority: *reinforce* (a topic with at least 3 distinct published questions and half or more wrong in their latest answer, the thresholds `practice-assessment` already uses), *look* (a topic with something wrong in a published question that does not reach that bar, with the notice of too few answers when it applies), *continue* (a document of the subject with published questions the student has not answered at their current revision) and *start* (a document with published questions and no saved answer by the student). At most 5 items are shown.
- **A panel in the saved-practice page** of the subject, "what to practise next", with the rule and the figures of each item in words, a link to the existing practice page of the document, a notice of what the list is not (no grade, no level, no prediction), and an empty state with no saved practice.
- **A fifth switch** `ADAPTIVE_RECOMMENDATIONS_ENABLED` / `VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED`, off by default, effective only with the four existing practice and progress switches.
- **A new privacy-policy version `2026-12-v3`** that names this use (functional approval of the owner, not a legal opinion), with the same re-acceptance flow as `2026-12-v2`.
- No migration, no table, no new dependency, no new privilege.

The roadmap name `adaptive-learning-recommendations` is kept. The behaviour is **not adaptive** in the machine-learning sense: the rules are fixed and explainable. The capability is named `student-practice-recommendations` so that the name does not promise more than it does.

## Capabilities

### New Capabilities
- `student-practice-recommendations`: a student reads, per enrolled subject, an ordered, explained and bounded list of what to practise next, derived on reading from their own saved practice.

### Modified Capabilities
- None. `student-learning-progress` (its requirement "No evaluation, ranking or recommendation") and `practice-assessment` stay as they are: the recommendation is a separate capability behind its own switch, and the sentence of `student-learning-progress` is about the progress routes only. If the owner prefers to amend it, that is decision D10.

## Out of Scope

Any model call, any text written by a model, generating new questions for a weak topic (`adaptive-exercises`, Feature 6, needs its own decision), a stored profile, level, score, goal, streak, badge, reminder or notification, a ranking of subjects or any comparison with other people, a view for teachers or administrators, recommendations from the chat history or preferences, use of the trend (`change_points`), a "practise again after N days" rule, per-topic series, data export, a retention rule, and enabling any switch or real students (R-D10, TD-003, TD-063 and TD-064 still block them).

## Impact

- **Authorization and isolation:** one student-only `GET`; the student comes from the token and every statement carries it, as in `practice-assessment`; unenrolled, foreign and malformed identifiers give the same `404`. No teacher, administrator, worker or command-line access.
- **Personal data:** it reads the student's own saved answers and writes nothing. It is profiling-adjacent (it suggests an action about a person from their results), so it needs R-D10 deferred for fictitious data, the owner's explicit decision and the new policy version. The output carries counts and kinds only: no free text, no level label.
- **External services:** none. Gemini stays the provider of the chat and of the question generation and is not called by this change.
- **Contracts and documents to change when implemented:** `docs/api-spec.yml` (one route, schemas, switch), `docs/data-model.md` only if it lists switches or privileges (no table changes), `docs/development_guide.md`, `docs/base-standards.md` section 8 and `openspec/config.yaml` (the authorisation, after the owner approves), `docs/roadmap.md`, `docs/technical-debt.md` (a new entry that links TD-104, TD-106 and TD-110), `docs/lessons-learned.md` if the review shows a lesson.
- **Debts:** TD-104, TD-106, TD-110 and R-D10 stay open; this change inherits and does not close any of them.
