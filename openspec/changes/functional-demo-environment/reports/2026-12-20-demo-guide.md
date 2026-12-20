# Functional demo: usage guide

Disposable copy of the synthetic `[PRUEBA]` scenario with four closed weeks. Everything is fictitious. It uses the substitute model (answers say `[FakeLLM...]`), so the content of answers is generic; what is shown are the figures, states and flows.

## Start, stop, remove

Requirements: Windows with Docker Desktop, Git Bash and Python on the host; the local images `asistenteia-backend`, `asistenteia-worker`, `asistenteia-frontend`, `asistenteia-migrate:0019-candidate` and `pgvector/pgvector:0.8.7-pg15`; the source database container (`asistenteia-db-1`) running, because it is read once. From the repository root (Git Bash):

```
bash openspec/changes/functional-demo-environment/reports/evidence/demo/demo-stack.sh build    # ~1 min, needs Docker and the images of the local stack
bash .../demo-stack.sh status | stop | start | relays | down
bash .../demo-stack.sh admin     # optional: demo administrator with its own MFA, switches the dashboard on
```

- Web: http://localhost:15173 · API: http://127.0.0.1:18000/api/v1 (loopback only). The owner's stack on 5173/8000 is not involved.
- Accounts (all `@seed.example.com`): `teacher01` (Bases de Datos), `teacher02` (Inteligencia Artificial), `student01`..`student12`. One password for all, generated at each build and written to `eav-demo\demo-credentials.txt` under the local folder `AsistenteIA-local` of your user profile (outside any repository). It is not the operational password of any account.
- A second, independent demo can run beside this one: `DEMO_NAME=v2 DEMO_API_PORT=18100 DEMO_WEB_PORT=15273 bash .../demo-stack.sh build` (the same variables for `down`).
- `down` removes containers, network, volume and files. `build` again recomputes the four weeks from the then last closed Sunday.

## Weeks of the history (build of 2026-12-20; anchor Sunday 2026-12-13)

| Week (Mon) | Bases de Datos: questions / students | Inteligencia Artificial: questions / students |
|---|---|---|
| 2026-11-16 | 11 / 7 | 11 / 7 |
| 2026-11-23 | 23 / 12 | 13 / 8 |
| 2026-11-30 | 18 / 9 | 30 / 9 |
| 2026-12-07 | 32 / 12 | 30 / 11 |

Weeks before 2026-11-16 are shown as suppressed (`null`) by design: eligibility of the students starts on 2026-11-13. The open week is never shown.

## Teacher (teacher01 / teacher02)

1. **Activity**: four weeks with counts; older weeks suppressed; `no_cited_source_rate` about 0.155 (one answer in six has no marker); per-document cells below 5 students are suppressed.
2. **Frequent topics**: 5 topics ranked per subject (those cited by at least 5 students). Topics asked by fewer stay hidden.
3. **Learning signals** (experimental, catalogue `v3-draft`): 3 topics in Bases de Datos, 4 in Inteligencia Artificial, each with at least 5 students with a signal and 5 asking without one.
4. **Suggestions**: composed in the browser from topic and signal figures; they appear when those figures exist.
5. **Practice questions**: 24 published questions per subject (8 documents, 3 each); the teacher can unpublish and republish. Generating new ones needs a provider and is not available (no provider key).

## Students (student01..student12)

| Student | What to see |
|---|---|
| 01 | strong results; 8 saved practices (one per document, both subjects) |
| 02 | about 60 % |
| 03 | weak results (about 25 %): four "reinforce" recommendations |
| 04 | improving: 12 saved practices; the documents with three attempts show an evolution over several weeks |
| 05 | declining: recommendations `reinforce`, `look`, `look`, `start` |
| 06 | irregular results |
| 07 | asks questions, practises nothing: empty history, progress and recommendations |
| 08 | asks the most questions (16 conversations) but has no saved practice: same empty practice states as 07 |
| 09 | one document at 100 %: three `start` recommendations |
| 10, 11, 12 | partial, concentrated and broad practice |

For each: **Preferences** (choose per subject; deletable), **Practice** (answers checked in the browser), **History** (saved practices; save and delete), **Progress** (per document and overview), **Recommendations** (at most 5, four fixed rules). New questions to the assistant work with the substitute model and the local embedder.

## Administrator

By default the demo has no administrator. `demo-stack.sh admin` creates `demo-admin@seed.example.com` with the demo password and prints nothing secret; the TOTP enrolment data go only to the credentials file. The dashboard shows no data (the metering is emptied in the copy).

## What is demo data and what is validated

**Demo data (artificial, to see the screens):** the dates moved to four weeks, the answers of the substitute model, and the citation markers appended to them in the copy. The simulated model writes no citation marker; without the added ones the topic ranking and the learning signals are empty, and that is also true of the `[PRUEBA]` data on the persistent database. So the topics (5 per subject), the signals (3 and 4) and `no_cited_source_rate` of about 0.155 show only that the screens and routes work with such data. They do **not** validate how a real model cites, the quality of its answers or the accuracy of the signal catalogue.

**Real validations (elsewhere):** isolation, thresholds, ownership and suppression are covered by the test suite and the stage B report; behaviour with a real model stays pending (TD-104 and the 13 Gemini calls of stage B). The demo is not authorisation for real students (R-D10).
