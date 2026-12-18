# Step 11 - Independent adversarial review

- Date: 2026-11-29. Reviewer: a separate agent with no context of the implementation (skill
  `adversarial-review`), working on copies; it edited nothing in the repository.

## First verdict: FAIL (no Blocker, four Major)

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | Major | One character normalises into three words: 44 s for 10,000 questions; the reported worst case was wrong | Matched text bounded; tests. The first re-measurement was false too (see second pass). **Open: owner decision (task 3.4)** |
| 2 | Major | Negated statements count ("no estoy perdido") | **Not fixed: owner decision.** The catalogue is frozen with its measurement. Recorded in TD-081, shown by a test and said in the draft copy |
| 3 | Major | Copy and spec claimed topics where almost everyone declares "are not shown"; the rule sentence did not fit the column of askers | Spec, design, debt and draft copy reworded; test |
| 4 | Major | The API contract said a follow-up with no previous turn takes its own citation | Contract corrected, types regenerated |
| 5 | Minor | The snapshot test passed without a snapshot | The turn is now written before sources and text are read; the figures differ without a snapshot |
| 6 | Minor | Scope of `sources()` untested | Assertions added; unscoped mutation detected |
| 7 | Minor | Text read with 5 to 9 askers, when nothing can be listed | Guard is 10 (spec, tests) |
| 8 | Minor | Wording: answer text is read too; "to this alone" twice; stale risk row; earlier consent versions | Corrected |
| 9 | Minor | The anonymity sentence omitted controlled accounts | Added to the draft copy |
| 10 | Minor | Task 7.1 open | Step-7 report written after the second pass |
| 11 | Question | Do requests ("explicámelo más fácil") and "no me sale" count as explicit declarations? | Owner |
| 12 | Question | R-D10 deferral and roadmap divergence were inferred | Owner |

Failing runs of the new tests before the fixes: unit collection error (`MAX_WORDS` did not exist),
integration 1 failed (text read with nine askers), component 1 failed (copy). The snapshot and
`sources()` tests passed before any change, because the code already behaved; mutations are their
evidence. After: rule and service mutations 16 of 16 and read-path mutations 10 of 10 detected;
0 differences with the planning reference.

## Second pass: FAIL, NO-GO for a Pull Request yet

| Finding | Reviewer's state | After it |
|---|---|---|
| 1 cost | partly, still Major: the corrected figures were again not the worst case (U+FDFA 9 s, Hangul 7 s per 10,000 in its set-up) | Confirmed: my row had measured the wrong text. Measured again and corrected everywhere; no code change. Open: owner |
| 2 negation | open, still Major: disclosure is not acceptance, and a negated sentence is not the "explicit declaration" that the profiling exception requires | Added to design and its risks. **Open: owner** |
| 3, 4, 5, 6, 7, 8, 9 | resolved | |
| N1 DD5 repeated the false claim of finding 3 | Minor | Corrected |
| N2 this report said the step-7 report was written | Minor | Written now |
| N3 standards and data model also name answer text, wider than the approved DD9 wording | Question | DD9 and `openspec/config.yaml` aligned and marked **to be confirmed by the owner** |
| N4 curl and e2e records older than the last changes | Minor | Both re-run on the final code: same results |

These last corrections (documents only) were **not** reviewed again.

**Open Majors: two (cost, negation).** Task 11.1 stays open.

## Incremental review of round 2 (same day): FAIL, NO-GO

A new reviewer without the implementation context, after the owner's decisions on the two Majors.

| # | Severity | Finding | After the fixes (reviewer's re-verification) |
|---|---|---|---|
| M1 | Major | Cost understated; extracting markers in PostgreSQL cost 33 s with bracket-heavy answers, never measured | partly: that problem and the figures resolved; **the cost itself stays open, waiting only for the owner** |
| m1 | Minor | Bracketed words of other alphabets reached the computation | resolved |
| m2, m3 | Minor | Validation record and a design row inaccurate | resolved |
| m4 | Minor | A word cut before a combining mark was read in half | resolved |
| m5, m6, m7, m8, m10 | Minor | Comment, spec list, mixed cost figures, copy implying a relation, task note | resolved |
| m9 | Minor | Negation errs in both directions beyond the new set | partly: disclosed; rules unchanged on purpose |
| Q | Question | With 6 of 60 denials counted, does the signal satisfy "only an explicit declaration"? | **open, owner** |
| N1 | Minor | This report did not hold this review | this section |
| N2 | Minor | The standards said only markers are "read"; whole answers are read into memory and reduced there | wording changed to the owner's: answers are used only to obtain their citation markers (**to be confirmed**) |

N1 and N2 were not reviewed again.

**Verdict: FAIL** (no Blocker, one Major: cost against task 3.4). The previous Major on negation is
downgraded to Minor with the owner question above. The reviewer asks for no further code change if
the owner records acceptance of the cost for the switched-off, fictitious-data scope. Task 11.1 stays
open.

## Final incremental review, after the owner's decisions: PASS WITH GAPS, GO to prepare a Pull Request

Same reviewer. No Blocker. **One Major, performance: accepted risk, not mitigated** (TD-082, open),
only to integrate and test the experimental feature with fictitious data and the switches off: one
read of 50,000 answers with hostile questions 15.1 s; eight concurrent reads 25 s at 10,000 and
128 s at 50,000; up to 5.7 times the ranking (recorded figures, not measured again in that pass). The
records do not go beyond the owner's decisions and the profiling exception was not widened. The
criterion of task 11.1 is met. The change stays unclosable and unarchivable while the risks are open.

| Minor | Finding | Fix (not reviewed again) |
|---|---|---|
| G1 | Roadmap R-D1 kept the older wording | aligned |
| G2 | TD-082 still said the decision was open | corrected |
| G3 | TD-078 and the planned bullets of DD9 kept the older wording | aligned; DD9 list marked historical |
| G4 | Gates recorded before the last comment and description edits | all repeated (step-7 report, last section) |

Optional suggestion applied: `base-standards.md` section 8 names the catalogue version.
