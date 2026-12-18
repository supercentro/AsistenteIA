# Technical validation of the declaration signal

- Date: 2026-11-28
- Change: learning-difficulty-signals
- No product code, database, container of the application or model API of the product was used.

## Order of events

1. Catalogue completed to `v2-draft` knowing the misses of the two earlier sets (they became
   development sets).
2. Technical checks run (49, none failed); catalogue and reference rules frozen
   (`validation/frozen.sha256`).
3. Measurement script written (`validation/measure.py`).
4. Held-out set written by a new AI agent told not to open anything in the repository; it reported
   writing its two files and checking only those (its tool use count was three).
5. Labelling doubt resolved **before** measuring: conversations where the student struggles without
   saying it keep their label (the protocol includes that category); results are also given without
   them.
6. One measurement (`validation/measurement.txt`). Neither catalogue nor labels changed afterwards.
   Errors were read only to describe them.

## Result

See `design.md`, "Validation". Precision 0.90 (27 of 30, Wilson 0.74 to 0.97), recall 0.36 by
conversation; 0.83 and 0.51 by sentence. Protocol verdict: pass, at the minimum of positives.

## What this does not show

The limits listed in `design.md` ("Validation") apply, including those added by the third review.
Pedagogical precision, behaviour with real students, other subjects, or that a signalled topic is
difficult. Blindness of the writer rests on its instructions and report, not on a technical barrier.
The pedagogical validation with a teacher is pending.

## Reproduce

From `validation/`: `python build_catalogue.py`, `python technical_checks.py`,
`python measure.py ../../examples/held-out/sentences.json ../../examples/held-out/conversations.json`.
