# Proposal

## Why

Finding **F8** (TD-071, Major, confirmed end to end on 2026-11-23) lets a teacher recover what one real student asked: the registration is public, the teacher enrols any account by email, and the minimum group of 5 counts accounts, not people. The teacher pads the group with student accounts it controls, subtracts what they produced and reads the rest. `docs/base-standards.md` §9.8 does not allow a change to be closed with an open Major finding, so the five activity changes (`activity-events-and-metrics`, `teacher-activity-dashboard`, `activity-privacy-hardening`, `frequent-questions-and-topics`, `learning-difficulty-signals`) stay unarchived and the capability cannot be trusted even for tests.

On 2026-12-18 the owner rejected accepting F8 as a written residual risk as the only answer and approved option **E1** of the analysis: an **eligibility mark that only the operator can grant**. The decision that "this account is a real student of the institution" moves from the teacher to a party the teacher cannot reach through the application, with no institutional integration.

## What Changes

- A new **eligibility record per student**: a student is *eligible for teacher metrics* only after the operator approves the account. Registration, enrolment by the teacher, consent and chat never make an account eligible. Existing accounts start not eligible.
- Two **operator commands** in the existing CLI: `approve-student` and `revoke-student`, by email, with a batch form that reads emails from standard input. They leave the existing operator log line (command, result, account id or count, never an email) and a row in `operator_audit_events`. There is **no HTTP route, no screen and no change of the `admin` role**.
- One **shared eligibility condition** applied in the places where a teacher's aggregate reads count students: the `_scoped` queries of `activity_repository` (activity metrics and, through it, the topic ranking) and `signal_repository` (learning signals). Figures, rates, topics and signals then describe eligible students only; the minimum group of 5 counts eligible students. The enrolled count is deliberately not one of the sites (design D5 revised).
- A student's activity counts **from the moment of approval onwards** (assumption D6, to confirm), so approving an account never changes a week that already ended.
- **TD-071 changes status** only after implementation and independent review: from "open, not mitigated" to "mitigated for the demonstrated vector, with residuals" (operator trust and error, a revocation changes past figures, collusion). It is not closed and not accepted as a risk.
- A migration `0019` (one table, with a working downgrade), the privilege matrix and its verification, tests, and documents (`docs/data-model.md`, `docs/development_guide.md`, `docs/technical-debt.md`, `docs/roadmap.md`).

### Out of scope (not added)

Invitation-only registration (option E3, deferred), any endpoint or page for the operator or for the `admin` role, a roster or an integration with an institutional system (Moodle, LTI, SSO), a filter by consent or policy version (TD-072, kept apart), the other open inference risks (V3, F6, F7, TD-069 and its variants), any change of the policy text or of its version, any frontend change, enabling any switch, and the use of real students. Nothing here makes the capability usable with real students: R-D10, TD-003, TD-063, TD-064 and TD-072 stay open.

## Capabilities

### New Capabilities
- `metrics-student-eligibility`: who grants and revokes the eligibility of a student for teacher metrics, and the rule that every teacher aggregate counts eligible students only, from their approval onwards.

### Modified Capabilities
_None._ The metric capabilities that this rule constrains (`teacher-activity-metrics`, `teacher-topic-ranking`, `teacher-learning-signals`) exist today only as deltas of unarchived changes, so there is no main spec to modify; the rule is stated once in the new capability, and task 7.1 aligns the wording of those deltas before they are archived. `frontend-account-privacy`, `privacy-consent` and `role-based-access` do not change.

## Impact

- **Authorization:** a new write path that no HTTP caller has. Only the CLI database role (the operator) can insert or delete eligibility rows; the application role can only read them (privilege matrix, `db-verify`, the `privileges` CI job). Teacher, student and administrator tokens cannot grant, revoke or read it. The scope of the teacher reads (owner, subject, window) is unchanged; eligibility only narrows what they count.
- **Data isolation:** unchanged. The student's own reads (conversations, citations, practice, preferences) do not use the condition and are not affected: `message_repository` is a student-owned path and is not touched.
- **Personal data (Ley 25.326 / GDPR):** a new table holds the student id and the time of approval. That a student was approved by the institution is personal data: it is erased with the account (`ON DELETE CASCADE`), no email is stored, logged or returned, and it is shown to nobody. Whether the policy text must tell students that an operator approves accounts for teacher statistics, and the legal basis, are **not decided here**: they are recorded as a condition before real students (TD-003, TD-072). The data is fictitious.
- **External services (Gemini):** none; no model, no provider call, no new dependency.
- **Contracts:** `docs/api-spec.yml` does not change (no HTTP surface). `docs/data-model.md` changes (new table, privilege matrix, operator audit operations).
- **Code:** backend only (one migration, one model, the privilege matrix and the guard objects, one repository helper, two repositories, the CLI, tests). No frontend, no infrastructure, no secret.
- **Deployment:** migration `0019` needs an upgrade window of the owner's local stack (database now at `0018`); that window is a separate authorisation, not part of this change.

### Deviation from the approved defaults (approved by the owner on 2026-12-18)

The request proposed a nullable column `users.metrics_eligible_at`. Reading the code shows that the CLI database role is guarded so that it can change **only administrator accounts** (`operator_guard_users`, change `operator-audit-and-cli-guard`, TD-100). A column on `users` would force an exception for student rows in that guard and a new column grant for the operator, weakening the property that a leaked operator credential cannot touch student accounts. This change therefore uses **a separate table keyed by the student id** (design D1); the guard of `users` stays as it is. The column remains an alternative in the design.

### Corrections to the earlier analysis

The earlier analysis listed three repositories. The aggregate reads count students in two repositories (`activity_repository`, `signal_repository`; the topic ranking reuses the first) plus `enrolled_count`; `message_repository` is not an aggregate read and stays untouched.

### Assumptions (D1, D5 and D6 approved by the owner on 2026-12-18; the rest as in the design)

1. A separate table, not a column on `users` (D1).
2. Only the operator CLI grants and revokes; no HTTP and no `admin` extension (D3).
3. All figures of the three teacher capabilities count eligible students only, except the enrolled count, which counts every enrolled student so that it cannot reveal the approvals (D4, D5; revised on 2026-12-18 after the independent review).
4. Counting starts at approval (D6). The alternative, counting the whole history of an approved student, would let an approval change past weeks; it is cheaper to read but not safe.
5. The consent filter of TD-072 is not part of this change (D7).
6. Existing and new accounts start not eligible; test data is approved explicitly (D8).
