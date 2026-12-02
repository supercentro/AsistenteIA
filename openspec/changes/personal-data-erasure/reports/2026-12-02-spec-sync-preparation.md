# Preparation of the spec sync of `personal-data-erasure`

- Base: `origin/main` `28895ac` (Pull Requests #43, #44 and #45 merged). Nothing is synced or archived here: the main specs were **not** edited.
- Scope of this step: review of the deltas against the main specs, a simulated sync, the two authorised document corrections, and the intermittent test found at the merge of #45 recorded as TD-086. No code, database, environment or other OpenSpec change was touched (`privacy-consent-ui` included).

## Deltas against the main specs

Checked with a script (names of requirements) and by reading the texts. The simulated sync ran in a throwaway copy of `openspec/` with the official command `openspec archive personal-data-erasure --yes`: **specs updated successfully, +20 added, 4 modified, 1 removed**, and `openspec validate --all --strict` on the result: **33 passed, 0 failed**. The change folder moved to the archive in the copy only.

| Capability | Main spec | Delta | Result of the review |
|---|---|---|---|
| `account-erasure` | does not exist | 12 ADDED | created; 12 requirements, with a Purpose |
| `frontend-account-privacy` | does not exist | 5 ADDED | created; Purpose corrected here: both Pull Requests are delivered (it said the second was pending) |
| `privacy-consent` | 7 requirements | 2 ADDED, 1 MODIFIED | the modified requirement exists with that exact name; its single scenario is kept |
| `user-authentication` | 12 | 1 MODIFIED ("Authenticated profile") | exists; both scenarios kept; the profile gains `consent_withdrawn_at` |
| `database-roles` | 18 | 1 MODIFIED ("The ORM inserts only the columns the code sets") | exists; three scenarios kept; "six columns" becomes eight |
| `frontend-app-shell` | 7 | 1 MODIFIED ("Authenticated layout with role navigation") | exists; three scenarios kept; "Mi cuenta" added |
| `conversation-history` | 7 | 1 REMOVED, 1 ADDED | see below |

No ADDED requirement exists already in a main spec; every MODIFIED or REMOVED name exists. The main spec `frontend-privacy-consent` does not exist (it belongs to the active change `privacy-consent-ui`), so nothing of this change modifies it; the reconciliation is in `2026-12-02-closure-ci-and-e7-reconciliation.md`.

## The removed requirement of `conversation-history`

Removed: "Conversation tables follow the least-privilege model". Added in the same delta: "Conversation tables are open to the API only, with the declared privileges". Compared obligation by obligation:

| Obligation of the removed requirement | In its replacement |
|---|---|
| tables created by the migrator, closed by default to every runtime role, privileges exactly those of the matrix (verified by `db-verify`), no role has UPDATE | kept, same words |
| API role: SELECT and INSERT on the three tables, DELETE on `conversations` only | kept (scenario unchanged) |
| deleting a conversation removes messages and sources by cascade, without grants; `chunk_id` set to NULL when a chunk is deleted | kept (scenario unchanged) |
| API role cannot UPDATE any table or DELETE `messages` or `message_sources` directly | kept (scenario unchanged) |
| worker role has no access | kept (scenario unchanged) |
| **CLI role can read `conversations` and `messages` and delete from `conversations`** | **inverted on purpose**: CLI role has no access (decision E9, TD-058, owner-approved; grants removed in #44, verified by the role-bound suites and the `db-verify` of the CI) |
| CLI role cannot insert or read sources | covered by "no access" |

Conclusion: the removal is correct and suppresses no current obligation: it drops only the CLI grants that no command used. It also removes a contradiction: the main `database-roles` spec already says that the CLI role is refused on every table but `users` ("CLI role reads or writes any table other than `users`"), which the old grants violated. The API's own right to erase (`DELETE /users/me/conversations`, "unenrolment does not delete data and the right to erasure is unaffected") is untouched.

## Document corrections (owner decision of 2026-12-02)

- `docs/backend-standards.md`: chat consent is now defined by `consent_version` equal to the configured version, saying that `consent_accepted_at` alone must never decide it (TD-084 (f) is resolved by this correction); a new MUST describes the withdrawal and the account deletion as implemented (commit before answering, log after the commit, single deletion site with its guard test). Nothing outside those two places changed.
- `readme.md` (Spanish): the consent paragraph and the right to be forgotten describe the withdrawal and the deletion with the current password; the two columns appear in the data model diagram and the entity list; the endpoint paragraph names the three operations. Sections 3 and 4 follow `docs/data-model.md` and `docs/api-spec.yml`, which own those contracts.

## Intermittent test (TD-086)

`open_fds_in` (`backend/tests/server_support.py`) failed `test_real_server.py::test_temporary_files_do_not_accumulate_over_mixed_uploads` twice in run 46936159579. Recorded as TD-086 for an independent change; **not fixed here**.

## Open

- TD-085, TD-084 and TD-072 stay open; TD-084 (f) is resolved by the correction of `backend-standards.md` (the other items of TD-084 stay).
- `privacy-consent-ui` is untouched; its update uses the table of the closure report.
- `/opsx:sync` and the archive are not executed: they need their own authorisation. The sync has no conflict and needs no new decision.
