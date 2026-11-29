# Design

## Context

Observed in `main` (f57bc46):

- A chat turn writes the question and the answer in one transaction, so both share `created_at`;
  history orders by `(created_at, role)`. A question can be paired with its answer without new data.
- An answer's cited sources give document and page, hence topics, when `attribution_of` is `cited`
  (the rule of the topic ranking). `retrieved` and no-material answers give no topic.
- Retrieval embeds the question alone, without history. A short follow-up often retrieves nothing,
  and may retrieve a fragment of an unrelated topic.
- The activity repository reads questions as `(student, time)` only: no text, no conversation.
- A question holds at most 2000 characters.
- The ranking applies: whole ended weeks, at most 12, after the last unenrolment, enrolled students,
  minimum group 5, page-range changes counting forward, computed on read, nothing stored.
- Retrieval limits (`docs/roadmap.md`, Feature 1): follow-ups Hit@5 75 %; 60 % of the unanswerable
  questions pass the threshold.

## Goals / Non-Goals

**Goals:** separate "consulted often" from "declared as not understood"; rules a teacher can read; reuse
existing data with no migration and no model; no weaker privacy rule than the ranking.

**Non-Goals:** measuring understanding; classifying or profiling students for anyone to see;
predicting; ranking topics by difficulty; changing retrieval, prompt, chat, dashboard or ranking.

## Owner decisions (2026-11-28)

| ID | Decision |
|---|---|
| D1 | R-D1 extended to Feature 4 only, for tests with fictitious data |
| D2 | Question text may be analysed in memory; it is not sent to any external provider |
| D3 | First signals: explicit declarations and follow-up chains |
| D4 | Provisionally keep the aggregate figures, with at least 5 students with a signal and 5 without |
| D5 | Initial thresholds: three follow-ups and 30 minutes, subject to validation. Clarified: an initial question plus three follow-ups (four questions) |
| D7 | Declarations are the first candidate signal; follow-up chains stay subject to an independent validation |
| D6 | A Spanish catalogue reviewable by a teacher; no editor |
| — | Legal evaluation stays a condition for real data; dashboard and Top 5 unchanged; embeddings and AI classification are possible later evolutions |

Later on 2026-11-29, after the independent review (verdict FAIL), the owner decided: correct the
negations; reduce the cost of long or adversarial input without widening the architecture; keep
declarations as the first signal and chains for later; keep "explicámelo más fácil" and "no me sale"
as candidate expressions, subject to validation; **analyse the text of questions only** and use
answers only for their citations; keep the legal and pedagogical validation pending for real data;
make the copy describe the corrected behaviour without claiming that signals show difficulty.

**Final decisions (2026-11-29, `reports/2026-11-29-step-12-owner-decisions.md`):** the performance
risk is accepted only to integrate and test the experimental feature with fictitious data and the
switches off, not for real use; the analysis by catalogue matches is approved with its false
positives and negatives as experimental limitations; the profiling exception stays limited to this
feature and authorises no real data; the Spanish copy is approved; answers are used only to extract
their citation metadata; TD-078 to TD-082 stay open; the pedagogical and legal reviews stay pending.

On 2026-11-29 the owner authorised the experimental implementation, the two new settings, the
wording of DD9 (with a profiling exception limited to this change) and the in-memory analysis of
fictitious questions, and accepted the synthetic validation as preliminary technical evidence and
the low coverage as a functional restriction. The Spanish copy is approved before the feature is
finished, not before it is coded. The pedagogical validation stays pending before real students.

## Decisions

### DD1. Which questions are read
Turns of the subject's conversations of **students currently enrolled**, with the question inside the
window of the ranking. A turn is the user message and the assistant message with the same
`(conversation_id, created_at)`; a group that is not exactly one of each is **not a turn**: it gives
no topic and ends any chain and any inheritance. Nothing outside the window is read, so a
conversation that crosses its edge is seen only from the edge. `created_at` is the start of the
transaction that persists the turn, after generation: gaps are measured between persisted turns, and
failed model calls, which persist nothing, are invisible.

### DD2. Reading a question
The catalogue holds lists: **declarations** (the signal; version `v3-draft` splits them into
statements and requests, with the same 385 entries as the validated `v2-draft`), **excluded phrases**
("si no entiendo mal", "me perdí la clase"), **negators**, **negating frames** and **refusals**,
**context-dependent** phrases (not a signal; they only say that a question has no subject of its own)
and **filler** words. `examples/catalogue.json` keeps `v2-draft`, the planning version.

Text is case folded and stripped of accents by a fixed per-character table, **without Unicode
decomposition**: decomposing turned one character into up to eighteen and made the teacher's read
fifteen times dearer. Fullwidth and other compatibility forms are therefore no longer matched. Every
other character that is not a letter or digit separates words; punctuation also ends a **clause**.
Entries match whole word sequences inside one clause. No regular expression is built from user text.
Matching uses a word trie.

**Negation** (added after the review): a declaration preceded in its clause by a negating frame is
dropped; a statement of difficulty that does not begin with "no" is also dropped after a negator,
allowing "ya", "mas" or "yo" in between; a request is dropped only by a refusal. It is a short list,
not a grammar: a negation written without the comma ("no estoy perdido" meaning "no, estoy perdido")
is read literally, as a denial; a negation after the phrase or with other words in between is missed;
a difficulty already solved ("ayer no entendí") still counts.

**Bound** (added after the review): of a question longer than 600 characters only the whole words of
the first and last 300 are read. The database returns only those parts, so the rest does not leave
it. A declaration in the middle of a long message is missed.

The catalogue is **not validated pedagogically**: no teacher has reviewed it. In the product it is a
versioned constant of the backend; changing it or the reading rules is a code change with review and
a new held-out measurement.
`examples/` is planning material: tests use copies under `backend/tests/`.

A question **declares** when it holds a declaration. It is **context-dependent** when it holds a
declaration or a context-dependent phrase and, after removing those and the filler words, no word
is left ("no entendí, ¿me das un ejemplo?" is; "no entiendo la 3FN" is not).

### DD3. Which topics a question belongs to
Own topics: the topics of the current page ranges that contain the page of a source of its answer,
only when the answer is `cited`, the document exists and is ready, and the answer is on or after the
document's counting start (as the ranking). Inherited topics: the topics **of the immediately
preceding turn of the same conversation**, when that turn has topics and is at most 30 minutes
before; otherwise none.

In order, for each question:

1. context-dependent: **inherited** (its own citation is ignored, because retrieval without history
   can cite anything);
2. otherwise: **own** topics, possibly none.

A question with a subject of its own never takes another turn's topics, even when it declares and its
answer cites nothing: it then counts for no topic.

**Property (required and tested):** whether a turn belongs to a topic depends only on stored messages
and on that topic's own document. Deleting, editing or defining the topics of one document never
changes the figures of a topic of another. An earlier draft also inherited topics whenever a
declaring question had no topic of its own, which broke this (planning review, F2) and was removed.

A question over several topics counts for each, so one "no entendí" after an answer citing three
topics counts for three; bookmarks on the same page give identical rows. Inheritance goes one turn
back, so it passes along consecutive context-dependent questions and stops at any turn without a
topic. A page-range change counts only forward. Every save of topics replaces their identifiers, so
`topic_id` is not stable between reads.

### DD4. Signals
**First slice, the only one this change implements: declaration.** For a student and a topic inside
the window: at least one question of that topic declares. A student counts once per topic however
many questions or conversations match. A student **asked about** a topic when at least one of their
questions belongs to it. Neither volume, follow-ups nor returning on another day is a signal.

The declaration signal is a **candidate**: no pedagogical precision has been shown for it.

**Candidate kept apart: follow-up chain.** An initial question and three follow-ups (at least four
consecutive turns of one conversation that each belong to the topic, each at most 30 minutes after
the previous one; a turn without the topic ends it). It is **not** in the spec delta nor in the
tasks. It needs its own held-out validation (below) and, if it passes, an owner decision and a later
change that adds it. The measured evidence below is against it today. The 30 minutes of this slice
apply only to inheriting a topic (DD3).

### DD5. What is shown
A topic is listed only when, among the students who asked about it, **at least 5 have a signal and
at least 5 do not**. This stops a listed row with fewer than 5 students on either side, as long as nobody
controls accounts or compares reads. **It does not prevent
inference** (see Risks). Shown: topic, document, page range, counting start, students who asked,
students with a signal. Not shown: which rule applied to a topic, any figure of a withheld topic,
how many topics were withheld, question text or any identifier. Order: file name, document, start
page, title, identifier; never by intensity. No limit of five.

Consequences the view MUST state: the list is not complete; a topic needs at least 10 students; a
topic with fewer than 5 students without a signal is withheld, so one where **almost everyone** has a signal may be, which is exactly the case a teacher would
most want to see; the count with a signal is **not exact**: it can miss students who did not understand and can include
some who did not mean that.

### DD6. Window, guards and consistency
The same function and rules as the ranking: whole ended weeks, at most 12, after
`last_unenrolment_at`, per-document counting start, no message text read when fewer than 10
enrolled students asked in the window or the subject has no topic, no request parameter, one `REPEATABLE READ`
read-only snapshot on one pooled connection. Computed on read; no table, counter or event. Of an answer the repository keeps only its citation
markers; the service never sees its text.

### DD7. Interface
`GET /subjects/{subject_id}/activity/signals`, owner only, 404 while `TEACHER_ACTIVITY_ENABLED`,
`TEACHER_TOPICS_ENABLED` or `TEACHER_SIGNALS_ENABLED` is false (default). The response holds the
window, the minimum group, the thresholds, the catalogue version, the number of topics defined, the
listed topics and, as the ranking does, the documents without topics and the documents counted from
a later week. `docs/api-spec.yml` is the contract. The schema does not change (`docs/data-model.md` only gains
the note of DD9).

### DD8. Teacher view
Route `/subjects/:id/activity/signals`, offered only when the activity, topics and signals public
switches are on (`VITE_TEACHER_SIGNALS_ENABLED` is a public variable approved on 2026-11-29,
`docs/frontend-standards.md` §5). The entry point is one link on the teacher's subject page;
the activity dashboard and the topic ranking pages are **not modified**. A table, no chart and no colour of alarm. The rule is written once above the table,
with how a question is linked to a topic. A fixed note: signals to check with the class, not evidence that students did
not understand; other explanations (an answer that did not help, missing material, assessment week,
curiosity or study habits, ways of writing); only some students say they do not understand;
aggregated, not anonymous. It also says, with or without rows, that the list is incomplete, a
topic needs 10 students, a topic where almost everyone has a signal may not be shown, signal counts can
miss students and can include some who did not mean it, and one question can count for several topics. The empty state says that there is not enough to show and never that
there are no difficulties. The Spanish copy was approved by the owner on 2026-11-29. The tests that
forbid judgement words in the dashboard and the ranking stay unchanged.

### DD9. Wording of the standards (D1 and D2)
A first version of the applied wording also let the text of answers be read for the aggregate. The
owner narrowed it on 2026-11-29: only the text of questions is analysed; an answer is used only to obtain its
citation markers.
**The list below is the wording as first planned, kept as history.** What applies is the text of the
named documents, which describes the catalogue match approved on 2026-11-29.
Applied on 2026-11-29 in the feature branch. The profiling exception is stated once, in
`docs/base-standards.md` §8, with its conditions; the other documents point to it. As planned:

- `docs/base-standards.md` §8: "Also planned, switched off by default and with fictitious data only:
  aggregate per-topic signals of possible non-understanding for the owning teacher (change
  `learning-difficulty-signals`)."
- `docs/base-standards.md` §9.4 and `docs/backend-standards.md` §9: "The text of a student's
  question may be read in memory only to derive that aggregate; it is never returned, stored, logged
  or sent to a provider."
- The same scope line in `openspec/config.yaml` and `docs/roadmap.md` (R-D1).
- `base-standards.md` §8 and `openspec/config.yaml` exclude profiling and this derives a state per
  student in memory, so add: "This in-memory derivation per student, of which only aggregates leave,
  is the one exception, for fictitious data."
- `docs/frontend-standards.md` §5: the public variable `VITE_TEACHER_SIGNALS_ENABLED`.
- `docs/roadmap.md` R-D10 (marked as blocking Feature 4): record that the legal opinion is deferred
  to the use of real data.
- `docs/backend-standards.md` §9: a MUST bullet for the capability and its switch.
  `docs/data-model.md`: teacher statistics now read question text (no schema change).

### Alternatives considered

| Alternative | Why not now |
|---|---|
| Only order and citations, no text | a study session and a struggle look the same |
| Embedding similarity (reformulations) | spike: no clean threshold (below); about 47 s per 10,000 questions with 2 CPUs on read (extrapolated); later evolution |
| Store signals or embeddings | migration, new personal data, retention |
| A model classifies questions | sends questions to a provider for a new purpose; not explainable; rejected by D2 |
| Repeated no-material near a topic | a coverage gap, not a difficulty; separate change |

## Evidence from the planning spikes

**Embeddings** (local model, offline container, fictitious pairs by one author; failure modes, not
accuracy): cosine median 0.70 for the same doubt said otherwise, 0.33 for another question of the
topic, 0.19 for context-dependent follow-ups, 0.20 for unrelated ones. At 0.65: 7 of 12 caught, 3 of
12 wrongly caught.

**Rules with catalogue `v1`** (superseded; disposable check of DD2 to DD4, `reports/spikes/rules_check.py`; it keeps only a-z and
digits, and counts a turn with both signals as a declaration). Figures **after** the planning-review
corrections:

| Measure | `examples/` (author of the rules) | `reports/reviewer-blind/` (reviewer) |
|---|---|---|
| Declarations: sentences | 45 | 50 |
| Declarations: precision / recall | 0.68 / 0.60 | 0.93 / 0.45 |
| Conversations | 30 | 44 |
| Student x topic against the human reading: precision / recall | 0.67 / 0.71 | 0.75 / 0.75 |
| Precision of the declaration signal | 8 of 9 | 12 of 13 |
| Precision of the chain signal | 2 of 6 | 6 of 11 |

Before the corrections: declarations 0.71/0.60 (author set) and 0.93/0.45 (reviewer set); chain 2 of
6 and 6 of 11. The reviewer's examples were written without seeing the catalogue, but they are now
visible and **cannot serve as held-out data**. Neither set estimates real use. On both, **the chain
is far below 0.8**: it cannot tell curiosity or exam study from difficulty, and the reviewer found no
length (3, 4 or 5) that reaches it. Declarations miss many ordinary ways of saying it. These figures belong to `v1` and
no longer reproduce, because the script reads the current catalogue; `v2` was later completed knowing
these misses (see Validation). In `v1`, restricting the hedge to whole phrases made
conditionals such as "si no me queda claro, ¿puedo preguntar?" count as declarations (one more false
positive in the author set); it is left for the teacher review.

## Validation

### Technical validation (done, 2026-11-28)

| Step | Result |
|---|---|
| Matching, inheritance, signal and figures rules (not citation status, document state, counting start, page ranges, window, enrolment or authorization), catalogue integrity, hostile input, cross-topic property on 100,000 random conversations | 49 checks, none failed (`reports/validation/technical_checks.py`) |
| Held-out set: 150 sentences and 180 conversations in the protocol composition, written by an **AI agent that had not seen the catalogue or the change**, labels by that agent | `examples/held-out/`, hashes in `reports/validation/held-out.sha256` |
| One measurement, catalogue unchanged | `reports/validation/measurement.txt` |

| Measure on the held-out set | Positives | Precision (95 % Wilson) | Recall |
|---|---|---|---|
| Student x topic x conversation (protocol unit) | 30 | **0.90** (0.74 to 0.97); 27 of 30 | 0.36 (0.47 without the cases that never say it) |
| Single sentences | 29 | 0.83 (0.65 to 0.92) | 0.51 |

**Protocol verdict: pass** (precision at least 0.8 with at least 30 positives), with these limits:

- it is a **proxy**: the writer is a language model of the same family as the author of the rules,
  not a teacher or a student; its Spanish, its idea of confusion and its labels are not independent
  evidence of how students write;
- exactly the minimum of positives, from 27 conversations, so they are not 30 independent
  observations; the interval goes below the bar;
- five other complaint or off-topic declarations count for nothing only because the writer gave them
  no citation: had four of them had a topic, precision would be 27 of 34 = 0.79, below the bar;
- by sentences there are 29 positives, which under the protocol's own minimum is "not shown";
- the writer's blindness rests on its instructions, which cannot be verified, and some of its
  sentences follow the templates of the development sets;
- precision depends on the chosen composition, which is not a measured mix of real use;
- **recall is low**: of the conversations where the student says it, about half are missed. 21 of the
  29 missed ones use wording the catalogue does not hold ("es chino básico", "me hago un lío",
  "no la saco"); in 8 the words are recognised but the topic is lost or wrong;
- false positives come from complaints about the app or logistics that begin like a declaration, and
  from a declaration linked to the topic of a stray citation.

The author and reviewer sets used earlier are **development** sets (the catalogue was completed
knowing their misses): 0.89 (8 of 9) and 0.92 (12 of 13); they are not evidence.

### Pedagogical validation (not done)

No teacher and no student have taken part. Before the view is used for any decision, or with data
that is not fictitious: a teacher reviews the catalogue (`examples/review/catalogue-review.md`) and a
person labels a new held-out set. By the owner's instruction of 2026-11-28 this does not block
development with fictitious data and the capability switched off. Even then, labels on text do not
show real difficulty: that needs a check against something other than the chat.

### Validation of the corrected rules (round 2, 2026-11-29)

The figures above are of the first version. After the corrections the rules were frozen and measured
once on a **new** set written by another agent (`reports/2026-11-29-validation-round-2.md`):
precision 0.93 (42 positives, Wilson 0.81 to 0.98) and recall 0.47 by conversation; 0.84 and 0.41 by
sentence; protocol verdict pass. Denials still counted: 6 of 60 (12 with the previous rules on the
same set). The writer's blindness is limited (its starting context held project files, none about
detection). The same limits as above apply: a language model is a proxy, not a teacher or a student.

**The chain** stays a later evolution with its own validation.

## Cost

No model call, no external service, no migration. One more read of at most 12 weeks that also
fetches the conversation and the parts of each question that are read. The first version was measured
at up to 15 times the ranking (39 s for 50,000 long hostile questions). After removing decomposition,
bounding what is read, doing negation work only where a declaration appears and reading the markers of
answers with the ranking's own pattern (`reports/2026-11-29-round-2-corrections.md`): ordinary
questions about 1.4 times the ranking and less memory; long or bracket-heavy answers 1.1 to 1.3 times;
hostile questions up to 5.7 times, **15.1 s for one read of 50,000, at the limit the browser waits**;
eight concurrent reads pass it (25 s at 10,000, 128 s at 50,000). The limit of task 3.4 (half more
than the ranking) is exceeded with hostile input and the ranking reads no question text, so reading it
cannot meet that limit. **Not mitigated.** The owner accepted it only for experimental integration with
fictitious data and the switches off; it is not accepted for real use (TD-082 stays open).

## Risks / Trade-offs

| Risk | Mitigation | State |
|---|---|---|
| **Controlled accounts:** with 10 accounts, 5 signalling and 5 not, the row is always listed and `asked - 10` and `signal - 5` are the exact real figures, even for one student; the 5 and 5 rule does nothing here | none inside this change | TD-078; open |
| **Weekly delta:** while no week with data leaves the window, two reads differ only by the new week (`10/5` then `10/6`: one student who had asked gained a signal) | only ended weeks | open |
| **Disappearance:** a row that vanishes (`11/6` to `11/7`) reveals a change of one student's state | none | open |
| Deleting a conversation between reads moves a figure by one; `active_students` of the dashboard, or a topic in the Top 5 but missing here, bounds withheld figures | guards of the ranking | open (family of TD-069, TD-074) |
| Per-student derivation in memory is profiling even if only aggregates leave | nothing stored; legal evaluation before real data | open |
| An unhelpful answer makes a student ask again | stated on screen | open until `rag-retrieval-quality` |
| **Negation is a short list, not a grammar:** 6 of 60 denials of the new set still count ("yo no diría que no entiendo"), and without a comma a phrase can be read the other way round | some forms are not counted, some real difficulties are dropped; said on screen and in TD-081 | accepted by the owner as an experimental limitation only; TD-081 open |
| Only the start and end of a question over 600 characters are read | said on screen | open |
| Curiosity and study read as difficulty | stated on screen; validation bar | accepted by the owner as an experimental limitation only; TD-081 open |
| Students who do not say it, other expressions, typos, other languages | stated on screen | accepted by the owner as an experimental limitation only; TD-081 open |
| A topic hard for almost everyone can be withheld (DD5) | none | open |
| Students can trigger or avoid signals on purpose | one count per student | open |
| Question text in logs or errors | never logged; tests with a marker string | mitigated by test |
| Cost and memory at volume | measure; TD-076 | TD-082 open; accepted only for experimental integration with fictitious data, switches off |

While these risks stay open and unaccepted the change is **expected not to be closable or
archivable** (`docs/base-standards.md` §9.8), like the activity changes. The view shows one merged
figure and the rules once, while `docs/roadmap.md` asks that each signal state its rule and figures:
a divergence for the owner. "Fictitious data only" has no technical control.

## Migration Plan

No schema change. Rollback is switching the capability off or reverting the code.

## Open questions

- A topic needs at least 10 students: is it acceptable that a small class never sees anything?
- Authorise a separate validation of the chain, or leave it for later? (recommended: later)
- Name, before any use with real students, the teacher and the person of the pedagogical validation.
