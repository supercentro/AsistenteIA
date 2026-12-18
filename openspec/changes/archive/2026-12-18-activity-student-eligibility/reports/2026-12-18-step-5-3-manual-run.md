# Step N+2 and N+3 — manual run on a disposable stack (tasks 5.3 and 5.4)

Date: 2026-12-18. Fictitious data only; no Gemini call (fake model and fake embedder); no switch of the owner's stack touched.

**Environment (all disposable, removed afterwards):** a PostgreSQL 15 + pgvector 0.8.7 container on a private loopback port; the real flow of the project on it (`db-bootstrap`, `db-migrate` to `0019`, `db-verify`: "no findings: the database matches the design"); the API in a container of the existing image `asistenteia-migrate:0018-candidate` (read only, not modified) with the working tree of this change mounted read-only, running as the restricted role `asistente_app`, bound to `127.0.0.1`, with `TEACHER_ACTIVITY_ENABLED=true` for this check only; the operator commands run under the role `asistente_cli`. The owner's stack (ports 5173, 8000, 5442), its database (revision `0018`) and its images were not touched.

**Test-only manipulation, stated openly:** the messages were moved 14 days back and the approvals 30 days back with the administrator connection of the disposable cluster, so that the activity falls in a week that has ended and after the approval (the counting rules of the change). Nothing else was changed outside the commands and the API.

## Transcript

```
== setup (operator creates the teacher with the CLI role)
  $ app.cli create-teacher --email manual-teacher@example.com --password-stdin  -> exit 0
    stdout: Created teacher id=7789e76b-0551-4dae-b202-3700df3bbdc8 email=manual-teacher@example.com
    log   : app.cli operator command=create-teacher id=7789e76b-0551-4dae-b202-3700df3bbdc8 result=ok
    emails/passwords in output or log: ['@example.com']
  4 controlled accounts asked 3 times each, one real student asked 2 times (all in the last ended week)
  rows in student_metrics_eligibility: 0

== 1. nobody approved: the F8 padding shows nothing
  GET /subjects/{id}/activity [no approval] -> {'enrolled': 0, 'active': None, 'shown_counts': [], 'suppressed': True}

== 2. the operator approves the real student; the approval is moved 30 days back (test only, to count the old week)
  $ app.cli approve-student --email real-student@example.com  -> exit 0
    stdout: Approved 1 student account(s); 0 already in that state
    log   : app.cli operator command=approve-student count=1 result=ok
    emails/passwords in output or log: none
  GET /subjects/{id}/activity [real student approved] -> {'enrolled': 1, 'active': None, 'shown_counts': [], 'suppressed': True}

== 3. refusals and a batch with wrong lines
  $ app.cli approve-student --email manual-teacher@example.com  -> exit 1
    stderr: Error: No student account matches every email; nothing was changed
    log   : app.cli operator command=approve-student result=refused
    emails/passwords in output or log: none
  $ app.cli approve-student --email nobody@example.com  -> exit 1
    stderr: Error: No student account matches every email; nothing was changed
    log   : app.cli operator command=approve-student result=refused
    emails/passwords in output or log: none
  $ app.cli approve-student --emails-stdin  -> exit 1
    stderr: Error: No student account matches every email; nothing was changed (lines 3, 5)
    log   : app.cli operator command=approve-student result=refused
    emails/passwords in output or log: none
  rows after the refused batch: 1
  $ app.cli approve-student --email real-student@example.com  -> exit 0
    stdout: Nothing was changed: 1 account(s) already in that state
    log   : app.cli operator command=approve-student count=0 result=ok
    emails/passwords in output or log: none

== 4. residual: the operator approves the four controlled accounts
  $ app.cli approve-student --emails-stdin  -> exit 0
    stdout: Approved 4 student account(s); 0 already in that state
    log   : app.cli operator command=approve-student count=4 result=ok
    emails/passwords in output or log: none
  GET /subjects/{id}/activity [all five approved (residual)] -> {'enrolled': 5, 'active': 5, 'shown_counts': [14], 'suppressed': True}

== 5. revoke the four: the figures disappear again
  $ app.cli revoke-student --emails-stdin  -> exit 0
    stdout: Revoked 4 student account(s); 0 already in that state
    log   : app.cli operator command=revoke-student count=4 result=ok
    emails/passwords in output or log: none
  $ app.cli revoke-student --email controlled-0@example.com  -> exit 0
    stdout: Nothing was changed: 1 account(s) already in that state
    log   : app.cli operator command=revoke-student count=0 result=ok
    emails/passwords in output or log: none
  GET /subjects/{id}/activity [four revoked] -> {'enrolled': 1, 'active': None, 'shown_counts': [], 'suppressed': True}

== 6. nothing exposed over HTTP
  GET /users/me as teacher: fields ['consent_accepted_at', 'consent_version', 'consent_withdrawn_at', 'email', 'id', 'name', 'role'] | mentions eligibility: False
  GET /users/me as student: fields ['consent_accepted_at', 'consent_version', 'consent_withdrawn_at', 'email', 'id', 'name', 'role'] | mentions eligibility: False
  openapi mentions eligibility: (openapi 404)
  POST /admin/students/approve as teacher -> 404
  POST /subjects/x/eligibility as teacher -> 404
  POST /users/me/eligibility as teacher -> 404

== 7. audit (administrator reads the table; the application never does)
   ('asistente_cli', 'eligibility_add', 'student', 5)
   ('asistente_cli', 'eligibility_del', 'student', 4)
   ('asistente_cli', 'insert', 'teacher', 1)
  an email in the audit table: 0
  guard of users: CLI role may not change a student: refused 42501
```

## What it shows

- **The F8 padding fails.** Four controlled accounts (12 questions) and one real student (2 questions): nothing is shown while none is approved, and nothing is shown when only the real student is approved. The teacher cannot recover the 2 questions.
- **The residual is real.** When the operator approves the four controlled accounts as well, the figure 14 appears again and the teacher subtracts its own 12. This is the condition recorded for TD-071: the mitigation depends on the operator approving only real students.
- **Revocation** removes the students from the figures at once.
- **Commands.** One refusal text for unknown email, teacher and administrator; a batch with wrong lines changes nothing and reports line numbers only (3 and 5); repeating a command changes nothing (`count=0`, no second audit row); no email or password in the output or the operator log line of any of the new commands. The only line flagged by the script is the output of the existing command `create-teacher`, which prints the new account's email (unchanged behaviour, outside this change).
- **Audit.** 5 `eligibility_add` and 4 `eligibility_del` rows, with the role, the operation and `student`; no email in any audit row. The guard of `users` still refuses the CLI role any change of a student account (SQLSTATE 42501).
- **Nothing exposed.** `GET /users/me` shows no eligibility field for a teacher or a student; the routes that a client could guess answer 404; the OpenAPI document is not served in this configuration (the contract is checked by the integration test and `docs/api-spec.yml` carries nothing about it).

## Step N+3 (browser): not needed

The change has no user-facing flow: the dashboards, the topic ranking and the recommendations render the same withheld or shown figures as before, and the interface does not mention the approval (design D9). No behaviour of this change depends on Uvicorn, headers, proxies or transport: the eligibility is a database condition, proved with `TestClient`, under the real roles in the privilege suites, and here once more through a real server process. A browser run adds nothing.

## Clean up

The API container and the disposable cluster were removed after the run; nothing of the check remains in the owner's database or stack.
