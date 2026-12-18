# Validation of the corrected rules (round 2)

- Date: 2026-11-29
- Change: learning-difficulty-signals
- No rule or phrase was changed to follow the result. `signal_rules.py` **was** edited afterwards: a
  type and format fix (so `validation/frozen-r2.sha256` no longer matches the file) and, after the
  review, the cut of long questions at a combining mark. Readings of 200,000 random texts are
  identical, and the measurement was run again on the later code with the same result. No model API
  of the product was used.

## Order of events

1. Negation, clause and bound rules written test-first with the implementer's own examples.
2. Rules frozen (`validation/frozen-r2.sha256`, 2026-11-29T18:27:24Z).
3. Measurement script written (`validation/measure_product.py`; it runs the **product** functions).
4. A new AI agent wrote 270 sentences and 200 conversations (`../examples/held-out-r2/`,
   `validation/held-out-r2.sha256`), told not to open anything. It reported two files written and one
   check of them.
5. Hashes of the rules verified, then **one** measurement (`validation/measurement-r2.txt`).
6. The previous rules were run on the same set only to compare (`validation/comparison-r2.txt`).

**Blindness is limited**, as the writer itself reported: its starting context held the project's
`CLAUDE.md`, `docs/base-standards.md` of the main branch, a memory index and a git status naming this
change's folder. It says it opened none of the referenced files and saw nothing about how difficulty
is detected. It is a language model of the same family as the author of the rules.

## Result

| Measure | Positives | Precision (95 % Wilson) | Recall |
|---|---|---|---|
| Student x topic x conversation (protocol unit) | 42 | **0.93** (0.81 to 0.98) | 0.47 (0.62 without cases never stated) |
| Single sentences, all | 63 | 0.84 (0.73 to 0.91) | 0.41 |
| Single sentences not marked ambiguous | 58 | 0.90 (0.79 to 0.95) | 0.49 |

Protocol verdict: **pass** (precision at least 0.8 with at least 30 positives).

| Sentence kind | n | Labelled yes | Predicted yes | False positives | False negatives |
|---|---|---|---|---|---|
| states | 60 | 60 | 27 | 0 | 33 |
| asks again | 30 | 18 | 6 | 1 | 13 |
| denies | 60 | 0 | 6 | **6** | 0 |
| negation but trouble | 30 | 30 | 16 | 0 | 14 |
| ambiguous | 30 | 15 | 1 | 1 | 15 |
| plain | 30 | 0 | 0 | 0 | 0 |
| noise | 20 | 0 | 2 | 2 | 0 |
| long (over 600 characters) | 10 | 6 | 5 | 0 | 1 (wording not in the catalogue, missed with no bound too) |

## Before and after, same set

| | Previous rules | Corrected rules |
|---|---|---|
| Denials counted (of 60) | 12 | 6 |
| Sentence precision / recall | 0.77 / 0.42 | 0.84 / 0.41 |
| Conversation precision / recall | 0.87 / 0.47 | 0.93 / 0.47 |

One true case was lost to the correction: "no estoy perdido en todo, pero con BCNF sí".

## What is still wrong

- **Denials still counted (6 of 60):** "ni ahi estoy trabado", "yo no diría que no entiendo", "no
  vayas a creer que estoy perdido", "Antes de que pienses que no entendí: sí entendí", "no entendí mal
  entonces", and one marked ambiguous ("no entiendo de qué sirve preocuparse, si está facilísimo").
  They are ways of negating outside the short lists. Adding them from this set would make it
  development data; it needs a further set.
- **Low recall:** about half of the stated difficulties are missed, mostly wording that the
  catalogue does not hold.
- **Candidate expressions** ("explicámelo más fácil", "no me sale") are kept by the owner's decision.
  The set gives no separate figure for each. Among requests to explain again, 6 were predicted, 5 of
  them labelled as difficulty, and 13 labelled ones were missed.

The independent review found more cases outside this set: denials still counted ("no se me confunde
nada", "no creas que estoy perdido", "no quiero que me lo explicas de nuevo", "estoy perdido? no") and
difficulties now dropped ("la explicación no sirve para nada me confunde más", "no es que no entiendo
la teoría sino la práctica"). How common either kind of negation is has not been measured. They were
**not** added to the rules, which would turn this set's measurement stale.

## What this does not show

Behaviour with real students, pedagogical precision, other subjects, or that a listed topic is
difficult. The pedagogical validation with a teacher is still pending. The first held-out set
(`../examples/held-out/`) is development data and was not used as evidence here.
