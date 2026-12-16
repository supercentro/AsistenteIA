#!/bin/bash
# Worst-case measurement of D12 on disposable containers: the current reading and, on the same machine, the one before the fix.
set -e
export MSYS_NO_PATHCONV=1
W="$(git -C "$D" rev-parse --show-toplevel)"
OUT="$(cygpath -m "$(mktemp -d)")"
git -C "$W" show 6b37aee:backend/app/repositories/practice_attempt_repository.py > "$OUT/repository_before_fix.py"
D="$(cd "$(dirname "$0")" && pwd -W)"
ID=alrperf-$$
cleanup() { docker stop $ID-py $ID-db >/dev/null 2>&1 || true; docker network rm $ID >/dev/null 2>&1 || true; }
trap cleanup EXIT
docker network create $ID >/dev/null
docker run -d --rm --name $ID-db --network $ID --memory 3g -e POSTGRES_PASSWORD=disposable -e POSTGRES_DB=before_test pgvector/pgvector:0.8.7-pg15 >/dev/null
for i in $(seq 1 60); do docker exec $ID-db pg_isready -h 127.0.0.1 -U postgres -d before_test >/dev/null 2>&1 && break; sleep 1; done
docker exec $ID-db createdb -U postgres after_test
for run in after before; do
  extra=()
  [ $run = before ] && extra=(-v "$OUT/repository_before_fix.py:/app/app/repositories/practice_attempt_repository.py:ro")
  docker run --rm --name $ID-py --network $ID --memory 2g --user root -e PYTHONPATH=/app -e PYTHONDONTWRITEBYTECODE=1 -e APP_ENV=test -e TEST_CLUSTER_IS_DISPOSABLE=true -e DATABASE_URL=postgresql+psycopg://postgres:disposable@$ID-db:5432/application \
    -v "$W/backend/app:/app/app:ro" "${extra[@]}" -v "$W/backend/alembic:/app/alembic:ro" -v "$W/backend/alembic.ini:/app/alembic.ini:ro" -v "$W/backend/tests:/app/tests:ro" \
    -v "$W/openspec/changes/adaptive-learning-recommendations/reports:/reports:ro" -w /app --entrypoint python asistenteia-migrate:0018-candidate \
    /reports/2026-12-16-worst-case-measurement.py postgresql+psycopg://postgres:disposable@$ID-db:5432/${run}_test > "$OUT/$run.txt" 2>&1 || { echo "== $run FAILED"; tail -15 "$OUT/$run.txt"; exit 1; }
  echo "== $run"; grep -v -i -E "^INFO|warn|distinct\(" "$OUT/$run.txt"
done
