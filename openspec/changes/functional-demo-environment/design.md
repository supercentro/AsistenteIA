## Context

Weeks are Monday–Sunday UTC, a week counts as ended one hour after its Sunday, the minimum group is 5 and eligibility is forward-only. Teacher figures read conversations and messages; topics need cited appearances, derived from the markers in the stored answer matched against the stored ranks.

## Decisions

- **Copy, then purge, then start.** Data-only restore into a schema created by the migration image (revision 0019) with fresh roles: role hashes of the source are never restored. Services start after the purge assertions.
- **Spread in SQL on the copy only.** Deterministic per salt (md5 of id), weights 35/30/20/15 % from the newest week; attempts of one student/document are spread oldest-to-newest across weeks. The anchor is the last closed Sunday; salts are tried in turn until every week has 5+ distinct students.
- **Citation markers.** The substitute model writes none; the copy appends `[ranks]` to five of six answers so the application derives "cited"; one in six stays "retrieved".
- **Own build, not the stage A harness.** The demo must be independent: it does not source the stage A scripts.
- **Substitute model, local embedder.** `LLM_BACKEND=fake` with the offline local embedder, so new questions still retrieve.
- **No credentials in the repository.** The demo password is generated per build into `~/AsistenteIA-local/eav-demo/`.

## Risks

Nothing in the demo is real data. The markers and shifted dates are artificial and are said so in the guide. The demo does not prove behaviour with a real model (TD-104) or with real students (R-D10).
