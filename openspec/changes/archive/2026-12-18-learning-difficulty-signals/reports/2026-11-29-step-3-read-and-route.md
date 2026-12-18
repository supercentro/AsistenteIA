# Group 3 - Read and route (tasks 3.1 to 3.4)

- Date: 2026-11-29. Disposable PostgreSQL 15 + pgvector on `tmpfs`, internal network, worktree
  read-only. Fictitious data only; no model called.

## Failing run before the route

`pytest tests/integration/test_learning_signals_endpoint.py`: 23 failed (the route did not exist).
The risk demonstrations (`test_signal_residual_risks.py`, 2 passed) show behaviour of the service
written in group 2.

## After the code

Signals, ranking and activity integration tests: 69 passed. Activity and ranking code and tests
unchanged.

## Mutations of the read path (on a copy)

8 of 8 detected: signals switch ignored; topics switch not required; enrolment not joined; subject
not filtered; window end open; window start open; default isolation; unenrolment marker ignored.

A first round was **invalid** and was repeated: a new test failed by itself (its connection was in
autocommit, where a server-side cursor cannot be declared), so three mutations looked detected.
Before it, three mutations survived (subject filter and both window bounds); the repository test
`test_the_text_read_stays_inside_the_subject_the_enrolment_and_the_window` closes that gap.

## Cost (task 3.4, open)

Real Uvicorn with the production arguments, superuser connection, 4 CPUs, one subject, 100 students,
20 topics, 5 sources per answer, median of 5 sequential requests; signals against the ranking.

| Answers | Questions | Signals | Ranking | Ratio | Peak memory signals / ranking |
|---|---|---|---|---|---|
| 10,000 | ordinary (86 characters) | 0.66 s | 0.54 s | 1.22 | 164 / 164 MB |
| 50,000 | ordinary | 3.33 s | 2.69 s | 1.24 | 245 / 385 MB |
| 200,000 | ordinary | 13.02 s | 11.40 s | 1.14 | 655 / 1179 MB |
| 10,000 | all 2000 characters, hostile | 2.22 s | 0.53 s | **4.2** | 164 / 164 MB |
| 50,000 | all hostile | 11.11 s | 2.67 s | **4.2** | 246 / 385 MB |
| 10,000, 8 concurrent | ordinary | 6.25 s slowest | 4.89 s | 1.28 | 235 / 371 MB |
| 50,000, 8 concurrent | ordinary | 31.27 s slowest | 25.17 s | 1.24 | 722 / 1365 MB |

Memory is never above the ranking's. Time stays within 1.5 times with ordinary questions and **exceeds
it when every question is of maximum length**, because the ranking reads no question text. This is
the stop condition of the task: an owner decision is needed. Not measured: concurrent hostile reads,
mixed load, effect on other requests, the pilot size.

Before optimising, ordinary questions gave 0.87 s and 4.10 s (1.6 and 1.5 times), and a profile
with hostile questions showed about 100 s for 50,000 of them: normalisation looped in Python over
every character. Normalisation now runs in C (translate table and a fixed pattern), the trie walk
does no call per position, and the sources come as one row per answer. Same results as before: 0
differences with the planning reference on the held-out set, on 200,000 random texts, on every code
point and on 100,000 random code-point mixtures.

## Corrections after the independent review (same day)

The rows above called "all 2000 characters, hostile" were **not the worst case**. Compatibility
normalisation turns one accepted character into up to eighteen, with three words, and the review
measured 44 s for 10,000 such questions. What is matched is now bounded (first 4000 normalised
characters, 600 words).

A first correction reported 0.88 s for an "expanding character". **That row was false**: an editing
command dropped a backslash and the script measured the plain letters `FDFA` repeated. The second
pass of the review caught it. Measured again on the final code, same method, all questions of the
length shown:

| Answers | Questions | Signals | Ranking | Ratio |
|---|---|---|---|---|
| 10,000 | ordinary (86 characters) | 0.69 s | 0.55 s | 1.25 |
| 50,000 | ordinary | 3.39 s | 2.70 s | 1.26 |
| 10,000 | short words (2000 characters) | 2.27 s | 0.55 s | 4.1 |
| 50,000 | short words | 10.90 s | 2.69 s | 4.1 |
| 10,000 | Hangul syllables | 5.98 s | 0.53 s | 11 |
| 10,000 | U+FDFA | 7.66 s | 0.54 s | 14 |
| 50,000 | U+FDFA | **38.84 s** | 2.64 s | **14.7** |
| 10,000, 8 concurrent | U+FDFA | **65.52 s** slowest | 5.29 s | 12 |

Peak memory stays below the ranking's and no request failed on the server. **The browser gives up at
15 s** (`apiClient.ts`), so with about 20,000 such questions in the window the view would not load
while the server keeps computing. This is the worst found, not a proven maximum. Normalisation costs
this much for any long non-ASCII text; reading question text at all cannot match a ranking that reads
none. Task 3.4 stays open on these figures.

The guard also changed: no text is read with fewer than 10 askers (it was 5), because no topic can
be listed below 10.
