# Group 8: independent adversarial review (2026-11-30)

Reviewer: a separate subagent with a clean context, read-only on the project, Vitest on its own
copy with the API address redirected. It did not run Playwright or any stack; its statements about
the backend come from reading the code.

## First round: FAIL (no Blocker, four Major)

| Id | Finding | Resolution |
|---|---|---|
| M1 | Only the window and the topic count were compared: a range edit or a replaced file between the reads passed; design D4 claimed otherwise | Also compares documents without topics, restarted documents and the data of topics in both; spec and D4 rewritten, with the residual |
| M2 | The anonymity sentence suggested only small groups are exposed | Names combining figures, reads of different weeks and accounts created on purpose |
| M3 | The absence note gave one cause only | States the cut of five and the 5 and 5 rule |
| M4 | Requirements without a failing test (polling, focus, statements in empty states, added text, wording, 422) | Tests added; the copy is locked word for word |
| m1 | «Que se consulte mucho muestra interés» overclaims | **Open**, for the owner's copy review (changes a spec statement) |
| m2 | Reinforce evidence omitted a family of phrases and "about this topic"; how-counted and limits incomplete | Corrected |
| m3 | Offline showed an error instead of loading | Corrected |
| m4 | Accessibility proof narrower than the spec | Any-impact scan in every state and in the Playwright spec |
| m5 | TD-074 and the added cost missing in the register | Added |
| m6 | Stale sentence in design D3 | Corrected |

## Second round: PASS WITH GAPS (no Blocker or Major)

It ran the suite (807 passed, 1 skipped) and 12 mutations, all detected, and found by reading no way
for the stricter comparison to reject consistent reads. New Minors and their resolution, made
**after** that round and not reviewed again:

| Id | Finding | Resolution |
|---|---|---|
| N1 | The documented residual was wrong: any title-only save renews the ids, so it passes | D4 and TD-083 corrected; **the limitation itself stays** |
| N2 | D2 and D5 stale | Corrected |
| N3 | This report did not exist | Written |
| N4 | Earlier evidence predated the fixes | Gates and browser checks run again (step 10) |
| m4 | Other states filtered by impact or not scanned | Every state scanned with any impact |
| m5 | TD-074 not named in proposal and design | Added |
| gap | No test that the subject page gains exactly one link | Added. Dashboard, ranking and signals pages have no diff |

Open for the owner: m1; two optional copy points (the anonymity sentence still ends «sobre todo en
grupos pequeños»; the absence note does not repeat that a ranked topic needs five students, which
the limits cover). The stale wording of `docs/base-standards.md` §8, `openspec/config.yaml` and
`docs/frontend-standards.md` §5 was **resolved** later the same day, with the owner's
authorisation (step 0 report).

## Fixes: failing run before the code

```text
     × gives nothing when only one read lists documents without topics
     × gives nothing when only one read lists restarted documents
     × gives nothing when a topic of both reads differs in title
     × gives nothing when a topic of both reads differs in document
     × gives nothing when a topic of both reads differs in file name
     × gives nothing when a topic of both reads differs in first page
     × gives nothing when a topic of both reads differs in last page
     × gives nothing when a topic of both reads differs in counted since
     × shows each kind in its own section with its evidence and its practice
     × says that an empty reinforce section is not "nothing to review"
     × says when nothing reaches the ranking
     × keeps every statement and the left-out documents with no topic defined
     × keeps every statement and the left-out documents with no whole week
     × keeps loading, not failing, while the browser is offline
     × is exactly the copy under review
```

## Mutations after the fixes

Two checks (window end, topic count) survived a first run because the shared fixtures of the two
reads differ and the new comparison already rejected them; the unit cases were isolated.

```text
detected  order by figure: Tests  1 failed | 79 passed (80)
detected  case of file name: Tests  1 failed | 79 passed (80)
detected  window end ignored: Tests  1 failed | 79 passed (80)
detected  without-topics ignored: Tests  1 failed | 79 passed (80)
detected  restarted ignored: Tests  1 failed | 79 passed (80)
detected  shared topics ignored: Tests  6 failed | 74 passed (80)
detected  topic count ignored: Tests  1 failed | 79 passed (80)
detected  sections mixed: Tests  7 failed | 73 passed (80)
detected  partial view on 404: Tests  2 failed | 78 passed (80)
detected  forbidden: Tests  1 failed | 79 passed (80)
detected  retry one only: Tests  4 failed | 76 passed (80)
detected  shared cache key: Tests  1 failed | 79 passed (80)
detected  cache kept: Tests  1 failed | 79 passed (80)
detected  compose while reading: Tests  1 failed | 79 passed (80)
detected  no absence note: Tests  5 failed | 75 passed (80)
detected  no counted note: Tests  3 failed | 77 passed (80)
detected  polling: Tests  1 failed | 79 passed (80)
detected  refetch on focus: Tests  1 failed | 79 passed (80)
detected  offline shown as error: Tests  1 failed | 79 passed (80)
detected  statements hidden when empty: Tests  2 failed | 78 passed (80)
detected  anonymity hidden when empty: Tests  2 failed | 78 passed (80)
detected  left-out hidden when empty: Tests  2 failed | 78 passed (80)
detected  text added to a deepening card: Tests  1 failed | 79 passed (80)
detected  overclaiming wording: Tests  1 failed | 79 passed (80)
detected  422 not mapped: Tests  1 failed | 79 passed (80)
detected  switch alone: Tests  4 failed | 76 passed (80)
26 of 26 detected
```
