# Activation on the local development machine

- Date: 2026-12-13, authorised by the owner. Code of `main` at `77475aa`.

Registered `AsistenteIA audit purge` (current user, interactive, not elevated; daily at 10:00 and at sign-in) with the
Compose file of the upgrade worktree and the two local overrides, then started once from Task Scheduler.

| Check | Result |
|---|---|
| Task result | 0 |
| `purge.log` / `--status` | `result=ok deleted=0` / up to date |
| Database (read only) | one new `purge_audit` record; no record older than 365 days |
| Containers of the stack | same identifiers and start times |

Not checked: the sign-in trigger and a failure notification of the registered task.
