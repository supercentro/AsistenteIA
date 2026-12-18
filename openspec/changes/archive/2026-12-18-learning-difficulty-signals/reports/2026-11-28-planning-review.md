# Independent planning review: `learning-difficulty-signals`

- Date: 2026-11-28
- Scope: planning artifacts only (proposal, design, spec delta, tasks, examples). Nothing is implemented.
- Reviewer: independent agent that did not write the change. Method: `.claude/skills/adversarial-review/SKILL.md`.
- Sources: the change folder; `backend/app` (rag, topic ranking, activity, repositories, models, deps, prompt builder, topic services); the `frequent-questions-and-topics` design and spec delta; `docs/base-standards.md`, `docs/backend-standards.md` §9, `docs/roadmap.md`, `docs/technical-debt.md`, `docs/openspec-tasks-mandatory-steps.md`, `openspec/config.yaml`.
- Not done: no product code, no Docker, database, network or model call, no `.env` read, no state-changing git command. The only files written are in this `reports/` directory.

## 1. How phase 1 was kept blind, and its limits

- `reviewer-blind/declarations.json` (50 sentences: 29 declaring, 21 not) and `reviewer-blind/conversations.json` (44 conversations) were written before any file under the change was opened or listed. The directory was created by those writes. Neither file was edited after the measurement.
- Limits: the review brief itself disclosed the product idea, that short follow-ups often cite nothing (with "dame un ejemplo" as the example) and that a follow-up may cite an unrelated topic. The project instructions and the git status (which names the change directory) were in context. The examples are written by an AI, not by students.
- Mix: 16 of 44 conversations (36 %) are marked `HARD` in their `note` (study sessions, enumerations, wrong citations, gaps over 30 minutes, colloquial declarations). The other 28 are plain cases. This is not a prevalence estimate.
- These files are now visible to the authors. **They must not be used as the held-out set.**

## 2. Measurement

Command (script unmodified, SHA-256 `e1fee6998da43068d0f607c79e6356c14b0fd61f53bdc1ca185571b79b79f69b`):
`PYTHONIOENCODING=utf-8 python -B <scratchpad>/f4-spike/rules_check.py <declarations> <conversations>`

Reviewer set, verbatim:

```
declarations n=50: TP 13 FP 1 FN 16 | precision 0.93 recall 0.45
  false positives: ['d37']
  false negatives: ['d04', 'd05', 'd07', 'd08', 'd10', 'd16', 'd17', 'd18', 'd20', 'd21', 'd23', 'd24', 'd47', 'd48', 'd49', 'd50']
conversations n=44 | rules differ from `expect`: []
  against the human reading (student x topic): TP 18 FP 6 FN 6 | precision 0.75 recall 0.75
  precision of declaration: 12/13
  precision of chain: 6/11
```

("rules differ from `expect`: []" is vacuous here: the reviewer set has no `expect` key.)

Change's own `examples/` (same script, no arguments), which reproduces the table in `design.md`:

```
declarations n=45: TP 15 FP 6 FN 10 | precision 0.71 recall 0.60
  false positives: ['n06', 'n09', 'n11', 'n13', 'n14', 'n17']
  false negatives: ['d16', 'd17', 'd18', 'd19', 'd20', 'd21', 'd22', 'd23', 'd24', 'd25']
conversations n=30 | rules differ from `expect`: []
  against the human reading (student x topic): TP 10 FP 6 FN 4 | precision 0.62 recall 0.71
  precision of declaration: 8/10
  precision of chain: 2/6
```

Informative only, run inline after the above, nothing tuned or saved: chain length 3 / 4 / 5 gives chain precision 6/13, 6/11, 0/2 on the reviewer set and 3/7, 2/6, 0/0 on the change's set. At no tested length does the chain reach 0.8.

### Script against `design.md`

It matches DD2 to DD4 on rule order, gap `<= 30`, chain of 4 and exclusion word. Differences:

1. Normalisation: the script keeps only `[a-z0-9]`; DD2 says "non-alphanumerics to spaces". Greek or other letters vanish in the script. "no entiendo σ" (relational algebra) is context-dependent in the script and would not be under DD2.
2. A topic with both signals is counted only as `declaration`, so "precision of chain" excludes it. DD4 and the validation bar do not say how to attribute such a case.
3. Not modelled (given as input or absent): turn pairing, `cited`/`retrieved`, counting start, window, enrolment, the 5 and 5 rule.
4. The script lives in a session scratchpad, so the evidence quoted in `design.md` cannot be reproduced later.

## 3. Findings

### Blockers

**F1. Blocker. "Figures never isolate a student" is false, and the registered attack is much weaker than the real one.** (Artifacts: spec, design, tasks)

- Evidence: `specs/.../spec.md:105` (requirement title); `design.md:193` (attack: pad 5 with and 4 without, the real student decides whether the row appears); `design.md:97-101`.
- Counterexample A, controlled accounts: the teacher controls **10** accounts, 5 with a signal and 5 without. The topic is then always listed. With `n` real students asking and `s` of them signalled, the view shows `N = 10 + n`, `S = 5 + s`. Both conditions hold for every `n` and `s`. The teacher gets the exact `s` and `n` for every padded topic, including `n = 1`. The 5 and 5 rule does nothing here.
- Counterexample B, weekly delta, no controlled account: while no week with data has left the 12-week window, consecutive weekly reads differ only by the new week. Read 1: `N=10, S=5`. Read 2: `N=10, S=6`. Exactly one student who had already asked declared or chained in that week.
- Counterexample C, disappearance: `N=11, S=6` is listed. Next week one of the five without a signal gets one (`N-S=4`) and the row vanishes. The change of state of one person is visible through the absence.
- Also: a deletion between two reads of the same week lowers `S` or `N` by one; `active_students` of the dashboard (same weeks, it accepts `start`/`end`) minus `N` isolates the few who did not ask about a topic; a topic ranked by the Top 5 but missing here says that `S<5` or `N-S<5`.
- What the rule does do: it prevents a listed row in which all, or almost all, of the counted students have the same state, absent controlled accounts and comparison of reads. Nothing more.
- Fix: rename the requirement (for example "A listed topic has both groups of at least 5") and state in it that it does not prevent inference; replace the risk row with counterexample A and add B and C; make task 3.2 demonstrate A (exact figure with one real student), B and the disappearance, not one demonstration. D4 is not reopened: this is its consequence and the owner should see it written before authorising.

**F2. Blocker. A teacher action on one document moves signals to the topic of another document (new differencing channel).** (Artifacts: design DD3, spec, tests)

- Evidence: `design.md:75-77` (rule 2 own topics, else rule 3: a declaring question inherits). "No own topics" is true when the document was deleted, is not ready, the answer is before its counting start, or the cited page is in no range. A deleted chunk leaves the stored ranks, so the answer stays `cited` with `document_id` null (`activity_repository.py:91-112`, `models/conversation.py:98-102`).
- Counterexample (run on the unmodified rule functions): turns "que es una transaccion" (cites A), then two minutes later "no entiendo los indices hash" (cites B). Result: `{'B': 'declaration'}`. Delete document B, or change its page ranges: `{'A': 'declaration'}`.
- Consequence: the teacher reads, deletes B (or edits its ranges, or defines topics on B for the first time, which counts past answers), reads again. The figures of topic A, over the **same weeks**, move by exactly the students who declared on a B-citing question just after an A question. A delta of 1 is visible. This defeats the property that `frequent-questions-and-topics` D5 and `design.md:22` ("no weaker privacy rule than the ranking") rely on: in the ranking, a change on B never moves a figure of A.
- Fix: make membership of a topic depend only on that topic's document and on immutable stored facts. Either drop rule 3, or apply it only when the **stored** answer is not `cited` (`attribution_of` of stored content and ranks); a `cited` answer with no available topic then belongs to none. Add the property as a requirement with a test: deleting, editing or defining topics of one document never raises or moves a figure of another.

### Major

**F3. Major. Rule 3 gives a self-contained declaration to the wrong topic, and the spec contradicts itself.** (design, spec)

- "¿Qué es una transacción?" then "no entiendo los índices hash" with no material (a coverage gap) flags **Transactions** as declared. The question has its own subject; DD2 itself classifies it as not context-dependent. `examples/conversations.json` c16 expects this false positive, so tests would pin it.
- `spec.md:101-103` "a student repeats a question that never gets a cited answer, no topic gets a signal" is false whenever a topical turn precedes it: a repeated "no entiendo X" declares and inherits; repeated "dame un ejemplo" without material chains (c05 expects exactly that chain). It is true only for a conversation that never had a topic.
- Consequence: the chain largely measures the chat's known weakness with follow-ups (retrieval ignores history, Hit@5 75 %).
- Fix: as F2; restate the scenario with its precondition and add the opposite one.

**F4. Major. The matcher misses very common phrasing and breaks on trivial variants.** (examples/catalogue, design)

Verified on the unmodified functions:

| Text | Result | Cause |
|---|---|---|
| "no lo entiendo", "no la entendí" | not a declaration | clitic forms absent |
| "no me queda clara la 3FN", "no me quedó clara", "no me queda muy claro" | not a declaration | feminine singular and intensifier absent |
| "sí, no entiendo", "Sí no entendí" | not a declaration, not context-dependent | "sí" loses its accent and comma and equals the hedge "si" |
| "dame otro ejemplo", "me das otro ejemplo" | not context-dependent | "dame", "das" not covered; the chain and inheritance stop |
| "no entendí, ¿me das otro ejemplo?" | declares, not context-dependent | its own, possibly unrelated, citation is used |
| "no entendí profe", "no entiendo bien" | not context-dependent | "profe", "bien" not filler |

Declaration recall is 0.45 on the reviewer set (misses include "me perdí", "no cazo una", "estoy re perdido", "no me entra", "no entedí"). Since a row needs 5 signalled students, such recall means that about 11 struggling students are needed on average before 5 are seen, and the shown "with a signal" is a lower bound that depends on writing style.
Fix: the teacher review (task 1.1) should be given these classes; restrict the hedge to whole phrases ("si no entiendo mal", "si no me equivoco"); add rows for these cases to the unit tests. Do not tune on the held-out set. The view should say that the count is a minimum.

**F5. Major. The chain does not separate difficulty from study, and the view merges it with declarations.** (design, spec; owner decision)

- Chain precision 6/11 (reviewer) and 2/6 (authors); declarations 12/13 and 8/10. On both sets the chain is far below the change's own bar of 0.8. False positives: an exam study sheet, an enumeration of OSI layers, an advanced student going deeper.
- `spec.md:78-79` says "behaviour, not frequency", but the chain is a count of consecutive questions inside a conversation.
- DD5 shows one merged figure, so a teacher cannot tell a topic flagged by explicit statements from one flagged by curiosity. `docs/roadmap.md:89` asks that "each signal states the rule, the figures behind it"; the change shows rules once and no figure per signal. Report this divergence to the owner.
- The chat page starts with no selected conversation (`ChatPage.tsx:31`), so the chain also depends on interface habits.
- Fix: decide before implementation what happens if the chain fails the bar (very likely): ship declarations only. D3 and D5 stay as decided; DD "Validation" point 2 already allows removal. Record the roadmap divergence in task 0.2.

**F6. Major. The validation gate cannot show what it claims.** (design, tasks)

- No minimum number of positive predictions per signal: 0.8 can be 4 of 5. A rule that never fires has undefined precision. 40 conversations can yield very few chains.
- No prevalence or composition protocol: precision on a constructed set depends on how many hard negatives the labeller chooses, so the bar can be passed or failed by composition.
- Independence is inconsistent: `design.md:174-175` has the same teacher review the catalogue **and** label the held-out set (so the labeller has read the matched phrases); `tasks.md:16` only asks for "someone who did not write the rules" and drops the teacher. `tasks.md:15` also changes the catalogue before the labelling.
- It measures a disposable script (`tasks.md:17`) that already differs from DD2, before the product code exists, and nothing re-runs it on the product rules.
- Fix: labeller who has not seen the catalogue; at least a stated number of positive predictions per signal (for example 30) or an interval reported with an owner decision; composition fixed beforehand; define attribution when both rules fire; re-run the frozen set once on the implemented pure functions (after 2.4) and require identical results.

**F7. Major. The view can mislead by omission, and the spec does not require the disclosure.** (spec, design DD5/DD8, API)

- Topics where almost everyone has a signal are withheld (`design.md:103-105`: "the teacher view states **or** the owner accepts"). `spec.md:154-155` does not require the view to say it, and DD8's note does not include it. A teacher sees a list with a 6 of 13 topic, not the 12 of 16 one, and concludes the listed one is the worst.
- The 10-student minimum, "only students who write it are counted" and the counting start are also not required by the spec text. `spec.md:157-159` covers only the empty state, not a partial list.
- DD7's response has no `documents_without_topics` or `restarted_documents` (the ranking has both), so a document that was just edited or has no topics disappears silently, and after F2-style edits the teacher gets no hint.
- Fix: require in the view requirement, with a scenario for a non-empty list, that absent topics may include ones where nearly everyone has a signal, that a topic needs at least 10 students, that the list is not complete and the counts are minimums; include or link the two document lists.

**F8. Major. Contradictions with the standards that DD9 does not resolve.** (design, proposal, standards; owner approval)

- `docs/base-standards.md` §8 and `openspec/config.yaml:14` put "individual or **profiling**" analytics out of scope. `design.md:195` states that the per-student derivation **is** profiling. The DD9 sentence adds the view and leaves both statements contradicting each other. D1 is not reopened: the wording must say that this in-memory per-student derivation is the stated exception, for fictitious data.
- `docs/frontend-standards.md:76`: any public variable beyond the existing three needs the owner's approval. `VITE_TEACHER_SIGNALS_ENABLED` (`design.md:120`) is not in DD9, task 0.2 or the documentation task.
- `docs/roadmap.md:150` marks R-D10 (legal opinion on profiling and automated signals) as blocking Feature 4. The change defers legal evaluation to real data. That needs to be written where R-D10 lives, not only in the change.
- `docs/data-model.md:223` documents what teacher statistics read; a new reading of question text belongs there even without schema change, and `docs/backend-standards.md` §9 needs a MUST bullet for the capability and switch, as the ranking has. Task 10.1 lists neither.
- Fix: extend DD9, task 0.2 and task 10.1.

**F9. Major. Gaps between design, spec and tasks that leave behaviour untestable or untested.** (spec, tasks)

- Defined only in `design.md`, absent from the spec: what "asked about" means (it is the denominator shown to the teacher); turn pairing and ignored groups; that nothing outside the window is read; the response fields; one `REPEATABLE READ` snapshot (task 3.1 tests "one pooled connection" with no requirement); the frontend switch, link, student address and one-request behaviour (the ranking spec had scenarios for these).
- Ambiguous: an "ignored" group (`design.md:51`) may be skipped (the chain and inheritance continue across it) or may end them.
- No scenario for: a chain split across two conversations or two interleaved conversations; exactly 30 minutes (only 31); another subject; a non-enrolled or removed student (only "earlier weeks"); fewer than 5 askers; no topic; deleted document; same topic reached by two students versus two conversations.
- Task 3.1 does not require the least-privilege run as `asistente_app` (`backend-standards.md:155`).
- The 30 minutes are measured between `created_at` of persisted turns, which is the persist transaction (after generation), not the moment the student asked; failed model calls persist nothing, so retries are invisible. State it.
- Fix: add the requirements and scenarios; define the ignored group as ending the chain.

### Minor

**F10.** `design.md:81` "compared by identifier, so a rename changes nothing": every save, rename included, deletes and re-inserts `document_topics` (`topic_repository.py:189-207`, `topic_service.py:75`), so identifiers change. Harmless inside one computed read, but the claim is wrong and the response `topic_id` is not stable. Reword.

**F11.** A multi-topic answer gives the declaration or chain to every cited topic (also every inherited one), so one "no entendí" after a three-topic answer counts three times; bookmarks on the same page give identical duplicate rows. State it in the view.

**F12.** "Linked from the topic ranking" (DD8) changes the ranking page while `design.md:25-26` and the proposal say the ranking is unchanged and list no modified capability. State the one link, and which three frontend switches it needs.

**F13.** `spec.md:125` / `design.md:109-110` "read nothing when fewer than 5 students asked": counting askers needs a read. Say "no question or answer text is read". The ranking does the same (`topic_ranking_service.py:96-102`).

**F14.** DD2 makes the catalogue a backend constant, while `examples/catalogue.json` is "the catalogue file" tested against "its schema" (task 2.1, no schema exists) and `examples/conversations.json` feeds unit tests (task 2.2). Tests must not read from `openspec/changes/`, which moves on archive. Name one source and copy fixtures into `backend/tests`.

**F15.** The proposal and design leave F8-type risks open, and `base-standards.md` §9.8 does not allow closing a change with an open Major. Task 11.1 requires "no open Blocker or Major" while task 3.2 demonstrates one. Say, as the ranking design did, that the change is expected not to be closable, or record the owner's decision.

**F16.** Small accuracy points: the catalogue has 40 declarations and 22 context phrases, not "about 100" (`design.md:185`); the embedding spike has no script or report in the change; task 3.4 measures cost with no criterion for acting on it (TD-076 already shows 1.2 GB at 200,000 answers).

Claims checked and confirmed: question and answer share `created_at` (server default, no explicit value); history orders by `(created_at, role)`; retrieval embeds the question alone (`rag_service.py:139-140`); only `cited` answers give topics in the ranking; the activity repository reads questions as student and time only; 2000-character limit (`schemas/chat.py:13`); window, unenrolment marker and minimum group 5 as described.

### Questions

- **Q1.** D5 reading (four questions): the informative run in section 2 shows that neither 3, 4 nor 5 reaches the bar on these sets. Confirm D5 knowing that.
- **Q2.** A row needs at least 10 students asking one topic. Is it acceptable that a small class never sees anything, and is the fictitious demonstration data planned for it?
- **Q3.** "Fictitious data only" has no technical control. Is that accepted for this new processing, as for the ranking?
- **Q4.** Is a missing signal for students who return on other days, or after more than 30 minutes, acceptable (reviewer c13, c26)?

## 4. Verdict

Skill classification: **FAIL** (2 Blockers, 7 Major).

- **(a) Approving the planning artifacts: NO-GO as written.** Both blockers are repairable inside the artifacts without reopening D1 to D6: rewrite the figures requirement and its risks (F1), and remove the cross-document transfer (F2, which also repairs most of F3). After that, with F6 to F9 addressed and the owner having read the consequences of F1 and F5, a re-review could give GO with conditions.
- **(b) Starting implementation: NO-GO.** Needs (a), then group 0 (authorisation, D5 reading, DD9 wording extended as in F8, copy of the public variable approval), a named teacher and labeller, and the validation gate of group 1 repaired as in F6. Starting group 2 or later before the gate is not justified by the current evidence: the chain signal fails the bar on both existing sets.

Archiving: not applicable and not advisable.

## Re-verification

Sections 1 to 4 above describe the artifacts **before** correction. This section reviews the corrected proposal, design, spec delta, tasks, examples and `reports/spikes/`.

### Method and checks

- `reports/spikes/rules_check.py` (SHA-256 `f37185c169016bb83cc4bba284c045254904782f97fad3ec1ec60f15b5a97d15`) run on both example sets, plus inline probes. The reviewer-blind files are unchanged (same SHA-256 as at measurement time: `4feab2ff...` declarations, `3d78f2bf...` conversations).
- Results match the table in `design.md`: `examples/` declarations 0.68 / 0.60, student x topic 0.67 / 0.71, declaration 8/9, chain 2/6; reviewer set 0.93 / 0.45, 0.75 / 0.75, 12/13, 6/11. Chain at length 3 / 4 / 5: 3/7, 2/6, 0/0 and 6/13, 6/11, 0/2.
- F2 property: 100,000 random conversations; removing every citation of topic B changed nothing for topic A (0 differences). By reading DD3, membership of A now depends only on A's citations and on immutable text and times.
- `openspec validate learning-difficulty-signals --strict`: valid. Note: I ran the CLI without disabling its usage telemetry; I did not check whether it sent anything or wrote to the user profile, which is relevant to the "no network" limit of this review.
- Not re-run: the embedding spike (needs the model). No Docker, database or model call; no `.env` read.

### Status of the findings

| ID | Status | Evidence and what remains |
|---|---|---|
| F1 Blocker | **Closed** as an artifact defect | Requirement renamed and "SHALL NOT be presented as preventing inference"; the risk table states controlled accounts, weekly delta, disappearance, deletion and cross-view bounds; task 3.2 demonstrates three of them. The risks themselves stay **open**, unmitigated and unaccepted. |
| F2 Blocker | **Closed** | Third rule removed (design, spec, script); new requirement "One document never moves another document's figures"; task 2.2 tests it; probe above. |
| F3 Major | **Closed** | Own-subject questions never inherit; c16 now expects nothing; "Repeated no material" has its precondition and the opposite scenario was added. Consequence: "no entiendo bien" without citation now counts nothing until the filler list is reviewed. |
| F4 Major | **Partly** | Hedge is now whole phrases in design, catalogue and script; "sí, no entiendo" declares; the view says counts are minimums. The vocabulary classes are listed for the teacher and deliberately not added: open until task 1.1. The spec was not updated (N1). |
| F5 Major | **Partly** (owner decision pending) | Evidence, recommendation (declarations only), open question, roadmap divergence and task 0.2 are there. "Behaviour, not frequency" / "not from volume" still describes a count of consecutive turns. If the chain is dropped, spec, DD8 and tasks need an update first. |
| F6 Major | **Closed**, residual in N5 | Labeller who has not seen the catalogue, composition fixed beforehand, 30 positive predictions, both-fire counted for both, frozen set re-run on the product functions (tasks 1.2, 1.3, 2.4). |
| F7 Major | **Closed**, residual in N3 | New requirement "The view says what it leaves out" with a withheld-hard-topic scenario; the response carries the ranking's document lists. |
| F8 Major | **Closed** in planning; needs the owner's approval | DD9 now has the profiling exception, the public variable (section 5 of the frontend standards, reference checked), R-D10, backend standards and data model; tasks 0.2 and 10.1 follow. See N4. |
| F9 Major | **Closed** for the main gaps; minor residual | "Asked about", non-turn groups, window, snapshot, response, public switches, boundary and isolation scenarios and the application role are present. Residual: per-row fields (document, pages, counting start) are only in DD5; the "not a turn" scenario ends a chain but does not mention inheritance as DD1 does; no student-address or single-request scenario. |
| F10 Minor | **Closed** | DD3 states that `topic_id` is not stable. |
| F11 Minor | **Closed** | DD3 and the view requirement. |
| F12 Minor | **Closed** | DD8: one link, three public switches, scenario "Public switches off". |
| F13 Minor | **Partly** | Spec fixed; `design.md` DD6 still says "nothing read". |
| F14 Minor | **Partly** | DD2 and task 2.2 use copies under `backend/tests/`; task 2.1 still tests "the catalogue file against its schema", with no schema and a constant as the product source. |
| F15 Minor | **Closed** | Design states the change is expected not to be closable; task 11.1 agrees. |
| F16 Minor | **Closed**, small residual | Phrase count corrected, both spike scripts preserved, cost criterion in the design. Task 3.4 only records and does not carry the stop criterion. |

Spec scenarios: none of the earlier scenarios was lost by the corrections ("Too late" became "Gap"; "Repeated no material" was restated). Every requirement has at least one scenario.

### New findings

**N1. Major. The spec still requires the old hedge rule.** (spec, tasks)
- `specs/teacher-learning-signals/spec.md`, requirement "Questions are matched against a fixed catalogue": "when it holds a declaration **not preceded by an excluding word**". DD2, `examples/catalogue.json` (`excluded_phrases`) and the script say: a match inside a listed excluded **phrase** does not count. `tasks.md` 2.1 also says "excluding word".
- Counterexample: "sí, no entiendo" is not a declaration under the spec and is one under the design. An implementer following the spec reintroduces the F4 defect, and the existing "Hedge" scenario passes either way.
- Fix: restate the sentence with excluded phrases, change task 2.1, and add a scenario "WHEN a student writes 'sí, no entiendo' THEN it is a declaration".

**N2. Minor. The narrower hedge adds a false-positive class.** Conditionals now declare: "si no me queda claro, ¿puedo preguntar?" (`examples/declarations.json` n08; author-set precision 0.71 to 0.68). The new figure is reported, the cause is not. Add it to the list for the teacher review.

**N3. Minor. Splitting the view requirement weakened it.** "A grade" is no longer forbidden (score, level of difficulty and rule remain). "Name other explanations" became "say that other explanations exist", while DD8 lists them. The scenario "A list with rows" refers to "what the next requirement lists", which is fragile once specs are synced. DD8's fixed note and task 5.2 do not include the omission statements (incomplete list, 10 students, almost everyone, minimums, several topics) or the new view scenarios. Fix in spec, DD8 and task 5.2.

**N4. Minor. `docs/data-model.md` is both changed and unchanged.** The proposal ("Contracts: unchanged") and DD7 ("does not change") against the proposal's documentation list, DD9 and task 10.1. Say "no schema change; a privacy note is added".

**N5. Minor. The validation procedure has two soft points.** Task 1.2 asks to verify at least 30 positive **predictions** before measuring, which cannot be known without running the rules on the set that must be run once; state a minimum composition instead, or what happens if fewer than 30 result (who may add cases, before seeing any precision). The unit of measurement is not stated (sentences or student x topic), and `struggle` labels do not separate the two signals, so recall per signal is undefined.

### Final verdicts

- **(a) Approving the planning artifacts: GO with conditions.** Both Blockers are closed. Conditions: (1) correct N1 before the approval (one sentence, one task line, one scenario); (2) the owner approves knowing that the controlled-account, weekly-delta and disappearance risks are open and unmitigated, that the chain is below the bar on both sets (F5), and that the vocabulary of F4 is still pending. N2 to N5 and the residuals can be fixed in the same pass.
- **(b) Starting implementation: NO-GO today.** Group 0 is not done (authorisation, D5 reading, DD9 wording and public variable, chain-failure decision), and the teacher and the labeller are not named. Once N1 is fixed and group 0 is complete, only the validation gate (group 1) may start; product code (group 2 onwards) waits for its result.

Skill classification: **FAIL** while N1 is open. With N1 corrected, no open Blocker or Major artifact defect remains apart from F4 and F5, which wait for the teacher review and an owner decision; the registered privacy risks still keep the change unclosable and unarchivable.

## Third round

Scope: catalogue `v2-draft`, the technical validation and the artifacts after it. The owner's move of the teacher review to "before use beyond development" is not reopened.

### Checks made

- `technical_checks.py`: 49 checks, none failed. `measure.py` output is **identical** to `measurement.txt`. `frozen.sha256` and `held-out.sha256` match the current files. `build_catalogue.py` was read, not run.
- Reproduced: held-out 27/30 (0.90, Wilson 0.74 to 0.97), recall 0.36 (0.47), sentences 24/29 (0.83), recall 0.51; development sets 8/9 and 12/13; "21 of 29 missed conversations lack the wording, 8 lose the topic".
- `openspec validate --strict` with `OPENSPEC_TELEMETRY=0 DO_NOT_TRACK=1`: valid.
- Deviation of mine: one comparison step wrote a temporary file in `/tmp` and removed it at once, outside the `reports/` limit.
- No Docker, database, network, model call, `.env` or git state change.

### Validity of the measurement

- The verdict follows mechanically from the frozen files. The composition matches the protocol shares exactly (54/54/27/27/18).
- No sign of copying: exact repeats with the earlier sets are generic questions. But several held-out sentences follow the same templates as my earlier set ("che no cazo una de ...", "nunca entendí bien qué es ...", "mi compañero no entiende ..."), which `v2` was completed against. A writer of the same model family is not independent of that development data. The writer's instructions are **not recorded**, so its blindness cannot be checked.
- Labels, spot-checked: mostly sound. `s144` ("no me sale, me da 62 hosts y en la guia dice 30") is labelled as not declaring, which I would dispute; `h100:K` is debatable. Writer and labeller are the same agent. Relabelling these would not lower the verdict.
- Unit: only the `states`, `noise` and `silent` kinds can produce a positive; `plain` and `study` hold no declaration, so they do not test precision.
- Pre-registration: `measure.py` and the protocol are not in `frozen.sha256`; the protocol file's modification time is after the measurement. The unit, the bar and the minimum are consistent with `measure.py` (older than the held-out set), but this rests on file times only.

### Findings

**T1. Major. "Signal counts are minimums" is false, and the spec requires the view to say it.** (design DD5 and DD8, spec "The view says what it leaves out", task 5.2)
- A minimum would mean that every counted student meant it. Held-out precision is below 1 (3 of 30 pairs wrong, 5 of 29 sentences), and "ya no me confundo más", "no me sale el pdf" or "no me queda claro si el tp es en grupo" count.
- This corrects my own suggestion in F4, which was wrong.
- Fix: say that the count can miss students who did not understand **and** can include some who did not mean that.

**T2. Major. The evidence section of `design.md` is stale and one statement is now false.** (design, "Evidence from the planning spikes", "Rules")
- "The catalogue vocabulary was not tuned to any of these examples": `v2` was completed knowing their misses, as the Validation section and `2026-11-28-validation.md` say.
- The table does not reproduce: `reports/spikes/rules_check.py` reads the current catalogue and now gives declarations **0.75 / 0.84** (author set, not 0.68 / 0.60) and **0.95 / 0.69** (reviewer set, not 0.93 / 0.45).
- Fix: label the table as catalogue `v1` and remove the sentence, or restate it with `v2` figures marked as development figures.

**T3. Minor, changes a claim. The "pass" is more fragile than the listed limits say.**
- Six turns of the `noise` kind declare; five count for nothing only because the writer gave them no citation (`h137`, `h147`, `h157`, `h160`, `h161`). If four of them had been linked to a topic, precision would be 27/34 = 0.79, below the bar. Whether real complaints of this kind get cited answers is unknown.
- The 30 positive pairs come from **27 conversations**; they are not 30 independent observations.
- By sentences there are 29 positives, which under the protocol's own minimum would be "not shown". The table gives 0.83 without saying so.
- Fix: add the three points to the limits.

**T4. Minor, changes a number. Cost and size are stale.** `design.md` "Cost" says about 70 short phrases; the catalogue has 385 declarations, 9 excluded phrases, 28 context phrases and 32 filler words. "69 s" for the entry-by-entry scan has no script or output in `reports/`.

**T5. Minor. Catalogue `v2` false positives.** Of 30 non-material sentences that I wrote **after reading the catalogue** (adversarial, not a rate), 28 declare. Classes: app and logistics with "no me sale / entra / cierra / queda claro"; negated or past ("ya no me confundo más", "ahora ya no me pierdo"); conditionals ("si no entiendo algo, ¿a quién le escribo?"); logistics next to an excluded phrase ("me perdí la última clase", "las clases", "el audio", "el recuperatorio"). In the other direction, the exclusion swallows "me pierdo la clase entera cuando hablan de bloqueos". Section C of the review sheet does not cover all of these. They matter only when the turn has a topic. Add the classes to the teacher review; any change needs a new held-out set.

**T6. Minor, changes a claim. "Written rules against the spec scenarios" overclaims.** The reference rules cover matching, inheritance, the signal and the figures. They do not cover `cited`/`retrieved`, ready documents, counting start, page ranges, window, enrolment or authorization.

**T7. Minor. Leftovers of the removed chain and of the old entry point.** Spec Purpose "declared or repeated non-understanding"; design Goals "asked again and again"; proposal "Why" ("keep trying again") and "next to the topic ranking"; risk row "validation bar" for curiosity; "merged figure and the rules once" and the roadmap divergence of task 0.2; the response's "thresholds" are no longer named.

**T8. Minor. Tasks.**
- Group 1 is marked done while the header says nothing starts until group 0 is complete, and Step 0 (branch) must be first. Say that group 1 was planning work.
- Task 2.4 "reproduce `measurement.txt` exactly": the file holds hash lines about the reference files. Require identical predictions per item, and say that the held-out set is copied under `backend/tests/` and is development data from then on.
- No task adds a contract test for the new operation; activity and topics each have one in `backend/tests/unit/test_api_contract.py`.
- Section B of `examples/review/catalogue-review.md` quotes held-out misses. It says an addition needs a new measurement; also say that the current set is thereby used up.

### Earlier findings

N1, N4, N5, F5, F9, F13, F14, F16: closed. N3: closed except the cross-reference "what the next requirement lists". N2: open, covered by T5. F4: recall remains low (partly, left to the teacher review). F6: replaced by the owner's instruction on the gate, with the proxy recorded as a deviation.

### What is missing to start implementation

Nothing technical. Pending owner items, all already named in the artifacts: authorisation to implement; the settings `TEACHER_SIGNALS_ENABLED` and `VITE_TEACHER_SIGNALS_ENABLED`; the DD9 wording (including the profiling exception, `frontend-standards.md` section 5 and R-D10); acceptance of the proxy validation and of a recall of about one third; then branch `feature/learning-difficulty-signals`. The Spanish copy is needed before group 5. No teacher is needed for development with fictitious data and switches off. Features 2 and 3: the design adds a read beside theirs and one link on the subject page; tasks 3.3 and 5.3 require their tests, and the dashboard and ranking files, to stay unchanged.

### Verdicts

- **(a) Planning: GO with conditions.** Correct T1 and T2 before approval (wording only; no rule, catalogue or measurement changes). T3, T4, T6 and T7 should be fixed in the same pass because they affect what the owner is asked to accept. Skill classification: FAIL only while T1 and T2 are open.
- **(b) Implementation: NO-GO today**, only because the owner approvals of group 0 are missing. Once (a) is met and group 0 is complete: **GO** for groups 2 to 4, with fictitious data and switches off; group 5 after the copy is approved. Use beyond development stays NO-GO until the pedagogical validation, and real data until the legal and risk conditions.
