#!/bin/bash
# Disposable environment for the over-five case of task 6.1 and the withdrawn-topic reproduction. New containers and network only, no published ports.
set -e
export MSYS_NO_PATHCONV=1
D="$(cd "$(dirname "$0")" && pwd -W)"
W="$(git -C "$D" rev-parse --show-toplevel)"
ID=alrclose-$$
PW=$(python -c "import secrets;print(secrets.token_hex(16))")
JWT=$(python -c "import secrets;print(secrets.token_urlsafe(48))")
cleanup() { docker stop $ID-api $ID-db >/dev/null 2>&1 || true; docker network rm $ID >/dev/null 2>&1 || true; }
trap cleanup EXIT
docker network create $ID >/dev/null
docker run -d --rm --name $ID-db --network $ID --tmpfs /var/lib/postgresql/data -e POSTGRES_PASSWORD=$PW -e POSTGRES_DB=cap pgvector/pgvector:0.8.7-pg15 >/dev/null
for i in $(seq 1 60); do docker exec $ID-db pg_isready -h 127.0.0.1 -U postgres -d cap >/dev/null 2>&1 && break; sleep 1; done
docker run -d --rm --name $ID-api --network $ID --user root \
  -v "$W/backend/app:/app/app:ro" -v "$W/backend/alembic:/app/alembic:ro" -v "$W/backend/alembic.ini:/app/alembic.ini:ro" -v "$D:/cap:ro" \
  -e APP_ENV=test -e ALLOW_SUPERUSER_DATABASE_ROLE=true -e DATABASE_URL=postgresql+psycopg://postgres:$PW@$ID-db:5432/cap \
  -e JWT_SECRET=$JWT -e LLM_BACKEND=fake -e EMBEDDER_BACKEND=fake -e GOOGLE_API_KEY=unused \
  -e PRACTICE_QUESTIONS_ENABLED=true -e STUDENT_PRACTICE_ENABLED=true -e PRACTICE_HISTORY_ENABLED=true \
  -e LEARNING_PROGRESS_ENABLED=true -e ADAPTIVE_RECOMMENDATIONS_ENABLED=true -e PYTHONPATH=/app -e PYTHONDONTWRITEBYTECODE=1 \
  -w /app --entrypoint sleep asistenteia-migrate:0018-candidate infinity >/dev/null
docker exec $ID-api python -c "import os;from alembic.config import Config;from alembic import command;c=Config('/app/alembic.ini');c.set_main_option('script_location','/app/alembic');c.set_main_option('sqlalchemy.url',os.environ['DATABASE_URL']);command.upgrade(c,'head');command.current(c)" 2>&1 | tail -1
docker exec -d $ID-api sh -c "python -m uvicorn app.main:app_factory --factory --no-proxy-headers --host 127.0.0.1 --port 8000 --no-server-header > /tmp/api.log 2>&1"
for i in $(seq 1 60); do docker exec $ID-api python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/docs')" >/dev/null 2>&1 && break; docker exec $ID-api python -c "import socket;socket.create_connection(('127.0.0.1',8000),1)" >/dev/null 2>&1 && break; sleep 1; done
docker exec $ID-api sh -c "cat /cap/2026-12-16-disposable-cases.py /cap/2026-12-16-disposable-cases-withdrawn-topic.py > /tmp/all.py && python /tmp/all.py" || { docker exec $ID-api tail -30 /tmp/api.log; exit 1; }
echo "log lines with 500: $(docker exec $ID-api grep -c ' 500 ' /tmp/api.log || true)"
echo "containers: $ID-db $ID-api (disposable, --rm)"
