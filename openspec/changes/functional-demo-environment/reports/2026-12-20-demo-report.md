# Functional demo environment: execution report (2026-12-20)

## Result
Demo built and running: web `http://localhost:15173`, API `http://127.0.0.1:18000`, loopback only. Built five times while developing the script; the last build is the delivered one.

## Checks
| Check | Result |
|---|---|
| Ports 5173, 8000, 5442, 5434 refused; 15173/18000 free before | PASS |
| Own network (internal), volume, containers labelled `purpose=eav-demo`, fresh secrets | PASS |
| Schema by the migration image, revision 0019, `db-verify` | PASS |
| Data copied from a read-only session, no dump file written | PASS |
| Purge assertions: exactly 2 subjects, 14 synthetic accounts, no audit, no metering, no orphans | PASS |
| Spread assertions: every week of both subjects has at least 5 students (salt `demo1`), no message before its conversation, no activity before approval, no attempt before its questions, nothing after the anchor week | PASS |
| Teacher01/02: activity (4 weeks with figures, older suppressed) | PASS |
| Teacher01/02: topics (5 each), signals (3 and 4), cited-source rate 0.155 | PASS as **demo data**: they exist only because the copy has artificial citation markers; not a validation of a real model |
| Students 01, 03, 04, 05, 08, 09: history, progress, recommendations (`reinforce`/`look`/`start`/empty) | PASS |
| CORS from `http://localhost:15173`, web 200 | PASS |
| Owner's db `2e1b07416f34` and worker `889e3c341062` unchanged; Gemini calls 13 of 40 | PASS |

## Findings
1. **Limitation of the simulated model's citations.** The substitute model writes no citation marker, so without the added markers the topic ranking and the signals are empty. This also applies to the `[PRUEBA]` data on the persistent database: its topics and signals appear only if answers carry markers. The demo adds them in the copy only; nothing is changed on the persistent data. Demo data and real validations are kept apart in the guide. Proposed, pending the owner's approval: an entry in `docs/technical-debt.md` (demo and `[PRUEBA]` aggregates do not validate citation behaviour) and a lesson in `docs/lessons-learned.md`; this change does not edit `docs/`.
2. The first purge/spread attempts failed on a psql variable inside a `DO` block and on the migration image (the application image is older than 0019); fixed in the script.
3. The browser login was not exercised through the UI with the demo password (the password is deliberately not read by the agent); API logins and CORS were.

## Not done
No Gemini call, no write to the persistent database or the 5173 stack, no application code, standard, skill, hook or workflow change. No merge or archive.
