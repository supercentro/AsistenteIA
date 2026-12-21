# Task 8.3: manual verification with Playwright MCP (2026-12-21)

Disposable stack (web 15273, API 18100), synthetic accounts, substitute model. Screenshots "after" are in
`reports/evidence/after/`. Passwords and the TOTP secret were read inside the browser and never printed.

| Role | Checked | Result |
|---|---|---|
| Anonymous | login, register, privacy, not found, second factor step | as specified |
| Teacher | subjects, subject, materials, activity, topics, signals, suggestions, account | as specified, no retry state |
| Teacher | drop of one file on the area | selected, list unchanged until submit (3 rows) |
| Teacher | submit, processing, delete | 4 rows and "Listo", then 3 rows |
| Student | subjects, chat, practice, saved history, overview, account | as specified |
| Student | cited answer at 1280 px | panel shows the file with marker [1]; nothing under the answer |
| Student | same at 1100 px | no panel; sources under the answer |
| Administrator | home, model usage | as specified |

Both themes (emulated system scheme) and 360 px were captured for each screen. The cited answer used the
API started with CI's `tests.e2e_app` model; with the plain substitute model the answer is "no material".

Limits of this run:
- No published practice questions in this stack: the practice run, an attempt's detail and the evolution
  screen were checked only with mocked data (`e2e/screens` and `e2e/ui-redesign`, both themes).
- The teacher's practice-question and document-topic editors were also checked only with mocked data.
- Full-page captures at 360 px are clipped by the width of the scroll bar; measured margins are 16/16 px.
- One 404 in the console: the existing read of messages right after deleting a conversation.

Row counts before and after this task (identical, state restored):

```
before: users=27 subjects=6 documents=8 document_chunks=18 enrollments=32 conversations=3 messages=6 
after:  users=27 subjects=6 documents=8 document_chunks=18 enrollments=32 conversations=3 messages=6 
```
