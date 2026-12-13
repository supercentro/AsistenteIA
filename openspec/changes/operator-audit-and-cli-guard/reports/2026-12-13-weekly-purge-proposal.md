# Proposal: running the weekly audit purge

- Date: 2026-12-13. **Proposal only: nothing is implemented or configured.** The frequency (every 7 days) and the
  365-day retention are already decided; only how to run it is open.

## Now: by hand (recommended until the owner decides otherwise)

A weekly reminder of the owner's own, the first run by 2026-12-20. From the main folder, with the database running:

```bash
docker compose -f docker-compose.yml -f <upgrade override> run --rm --no-deps -T migrate python -m app.cli db-audit-purge 2>>operator.log
```

- `<upgrade override>` is the override kept outside the repository. Without it, a build from a folder on older code
  could replace the `migrate` image with one that does not have the command.
- `--no-deps` is required: without it Compose runs `bootstrap`.
- `run --rm` discards the container logs, hence the redirection. Keep `operator.log` outside the repository.

Check after each run, read only, as the migrator:

```sql
SELECT occurred_at, row_count FROM operator_audit_events WHERE operation = 'purge_audit' ORDER BY occurred_at DESC LIMIT 1;
SELECT count(*) FROM operator_audit_events WHERE occurred_at < now() - interval '365 days';
```

Expected: a `purge_audit` record of today (one is written even when nothing is deleted) and `0` older records.

A missed run is made up by running the command once; no parameter is needed. Each missed week adds a week to the oldest
record. Nothing can be older than 365 days before December 2027.

## Later options (each needs its own authorisation)

| Option | For | Against |
|---|---|---|
| Keep it by hand | no new moving part or stored credential | depends on memory |
| Windows Task Scheduler on this machine | runs without memory | needs Docker Desktop running at that time; a failure must be made visible; the script and its log become something to maintain; the host's application control may block it (not tried) |
| A scheduled job in a deployed environment | the right place if one ever exists | there is none today |

A CI schedule is not an option: it has no access to the local database and must not hold its credential.

## Questions for the owner

1. By hand, or a scheduled task on this machine?
2. If scheduled: who checks that it ran, and how often?
