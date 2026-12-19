# Closure of stage A (tasks 10.x)

- 10.1 All twelve on together: phase 6 (40 checks) and the curl table pass; the chat and the material routes behave as in the baseline.
- 10.2 Rollback D8: recreating only the API and the frontend without any switch leaves all twelve routes at 404, the stored rows unchanged (same counts per table), deletion routes working; recreating with the switches brings the data back (phase 6, `7-off-*`, `7-keep`, `7-back-*`).
- 10.3 **Not done.** The scripts of section 13 (the override file `compose.experimental.override.yml` and its smoke checks) do not exist yet and the disposable stack is not a compose project; the equivalent mechanism rehearsed is `stack.sh flags`. Rehearsing the real scripts "byte for byte" needs either a compose-based disposable project or writing those scripts in stage B. Decision for the owner.
- 10.4 Stack destroyed: no container, network, volume or file of the run remains (`docker ps -a`, `docker network ls`, `docker volume ls` list nothing of the run; the run folder is empty, `world.json` deleted). `state.sh` before and after are identical.
