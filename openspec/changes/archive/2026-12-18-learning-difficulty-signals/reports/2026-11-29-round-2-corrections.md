# Corrections after the independent review (round 2)

- Date: 2026-11-29
- Change: learning-difficulty-signals
- Owner's instruction: correct negation and the cost of long or adversarial input without widening
  the architecture; analyse question text only; keep the candidate expressions; revalidate.

## What changed

| Area | Change |
|---|---|
| Negation | Declarations are matched inside one clause; negating frames, single negators (statements) and refusals (requests) drop them |
| Reading | Accents removed per character, without Unicode decomposition; of a question over 600 characters only the whole words of the first and last 300 |
| Answers | The repository reduces each answer to the numbers it cites, with the pattern of the chat and the ranking |
| Questions | The database returns of a long question only one character beyond each part that is read |
| Work | Clauses, exclusions and negation only where a declaration appears; identical readings on 200,000 random texts before and after this step |
| Copy | Column and sentences no longer say "dijeron no entender"; say what is counted, denials, and the 600 characters (draft) |

No migration, no new dependency, setting, route or status code.

## Failing runs before the code

| Command | Result |
|---|---|
| `pytest tests/unit/test_signal_rules.py` | collection error: `MAX_READ_CHARS` did not exist |
| `pytest tests/integration/test_learning_signals_endpoint.py` | 3 failed, 28 passed (answer text and whole long questions returned) |
| `vitest` of the signals page | 1 failed, 22 passed (copy) |

The test that an answer quoting a declaration gives no signal passed before the change, because the
service never matched answers; it stays as a regression test.

## Mutations

Rules of this round 14 of 14, earlier rules and service 14 of 14, read path 13 of 13 detected. Two
mutations of the first run survived (words between negator and phrase; cut word at the end of the
start); tests were added.

## Second review of this round and its fixes

The incremental review (`2026-11-29-step-11-adversarial-review.md`) found that extracting the markers
inside PostgreSQL cost 33 s with 50,000 answers full of brackets (never measured here), returned
bracketed words of other alphabets, and that a long question cut before a combining mark kept half a
word. Fixed test-first (failing runs: unit 2 failed; integration 1 failed; component 1 failed). The
markers are now read in the repository. The negation lists were **not** extended with the review's
examples.

## Cost (final code)

Disposable PostgreSQL, 4 CPUs, real Uvicorn, 100 students, answers of about 520 characters unless
said (the long ones about 4,000). "Worst" means worst found, not a proven maximum.

Single read, median of 5:

| Answers | Questions | Signals | Ranking | Ratio |
|---|---|---|---|---|
| 10,000 | ordinary | 0.79 s | 0.53 s | 1.5 |
| 50,000 | ordinary | 3.56 s | 2.60 s | 1.4 |
| 200,000 | ordinary | 14.20 s | 11.10 s | 1.3 |
| 50,000 | U+FDFA | 6.45 s | 2.58 s | 2.5 |
| 50,000 | short words | 5.49 s | 2.64 s | 2.1 |
| 50,000 | many commas | 6.04 s | 2.60 s | 2.3 |
| 50,000 | accented letters | 7.58 s | 2.65 s | 2.9 |
| 50,000 | Hangul | 8.13 s | 2.62 s | 3.1 |
| 50,000 | repeated denials | 11.30 s | 2.56 s | 4.4 |
| 50,000 | repeated declaration between Cyrillic letters | 15.08 s | 2.64 s | 5.7 |
| 10,000 | ordinary; answers full of `[α]` | 0.93 s | 0.74 s | 1.3 |
| 50,000 | ordinary; answers full of `[α]` | 4.55 s | 3.72 s | 1.2 |
| 50,000 | ordinary; answers full of `[1]` | 14.78 s | 13.14 s | 1.1 |
| 50,000 | ordinary; long prose answers | 3.81 s | 2.94 s | 1.3 |

Eight concurrent reads, slowest:

| Answers | Questions | Signals | Ranking | Ratio |
|---|---|---|---|---|
| 10,000 | ordinary | 6.93 s | 4.70 s | 1.5 |
| 10,000 | U+FDFA | 10.81 s | 4.59 s | 2.4 |
| 10,000 | Hangul | 14.02 s | 4.82 s | 2.9 |
| 10,000 | repeated denials | 19.51 s | 5.38 s | 3.6 |
| 10,000 | repeated declaration between Cyrillic letters | 25.27 s | 4.86 s | 5.2 |
| 50,000 | ordinary | 34.90 s | 24.41 s | 1.4 |
| 50,000 | repeated declaration between Cyrillic letters | 128.45 s | 24.81 s | 5.2 |

Peak memory of the signals stays below the ranking's. No request failed on the server. The browser
waits 15 s: **the worst single read at 50,000 reaches it (15.1 s)** and eight concurrent reads pass it.
Not measured: mixed load and the effect on other requests. The first version took 39 s for the U+FDFA
case. **Task 3.4 stays open.**

## Validation

`2026-11-29-validation-round-2.md`.
