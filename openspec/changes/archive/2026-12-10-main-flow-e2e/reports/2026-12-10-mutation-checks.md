# Mutation checks (task 2.5), 2026-12-10

Each mutation was applied to the **copy** of the sources inside the disposable container (never to the repository), on a fresh cluster, running the real step `browser-flow`.

| mutation | result |
|---|---|
| the worker is not started | fails: the document never becomes ready |
| `SELECT` on `document_chunks` revoked from `asistente_app` | fails at the answer |
| the test model answers a fixed text with `[1]`, ignoring the context | fails: the sentence of the file is not shown |
| the whole enrolment check of the chat service disabled | fails: the denied question returns 200 instead of 403 |
| only the first enrolment check removed | **survives**, as expected: the persist phase checks again (defence in depth) |
| the subject list of a student returns every subject (review finding 1) | fails, after the test was fixed to wait for the loaded list |
| the API started with the superuser connection | fails: the production factory refuses to start |
| something already listens on the API port | fails before any test |
