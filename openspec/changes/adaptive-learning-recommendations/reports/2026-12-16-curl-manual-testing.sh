#!/bin/bash
# Phase A inside the py container: teacher, students, subject, two documents, enrolment (curl against the real API on :18000)
set -e
source /tmp/real/pw.env
A=http://localhost:18000/api/v1
j() { /venv/bin/python -c "import sys,json;d=json.load(sys.stdin);print(d$1)"; }
SP=$(/venv/bin/python -c "import secrets;print(secrets.token_urlsafe(18))")
echo "SP=$SP" >> /tmp/real/pw.env
TT=$(curl -s -X POST $A/auth/login -H 'Content-Type: application/json' -d "{\"email\":\"teacher-alr@example.com\",\"password\":\"$TP\"}" | j "['access_token']")
for who in student-alr student-alr-2; do
  curl -s -o /dev/null -w "register $who %{http_code}\n" -X POST $A/auth/register -H 'Content-Type: application/json' -d "{\"name\":\"Estudiante ALR\",\"email\":\"$who@example.com\",\"password\":\"$SP\"}"
done
SUB=$(curl -s -X POST $A/subjects -H "Authorization: Bearer $TT" -H 'Content-Type: application/json' -d '{"name":"Bases de datos ficticias"}' | j "['id']")
for f in apuntes-alr.txt guia-alr.txt; do
  printf 'Las claves primarias identifican cada fila de una tabla. %.0s' 1 2 3 4 5 6 7 8 > /tmp/real/$f
  curl -s -o /dev/null -w "upload $f %{http_code}\n" -X POST $A/subjects/$SUB/documents -H "Authorization: Bearer $TT" -F "file=@/tmp/real/$f;type=text/plain"
done
for i in $(seq 1 60); do
  READY=$(curl -s $A/subjects/$SUB/documents -H "Authorization: Bearer $TT" | /venv/bin/python -c "import sys,json;print(sum(d['status']=='ready' for d in json.load(sys.stdin)))")
  [ "$READY" = "2" ] && break; sleep 1
done
echo "documents ready: $READY"
curl -s -o /dev/null -w "enrol student-alr %{http_code}\n" -X POST $A/subjects/$SUB/enrollments -H "Authorization: Bearer $TT" -H 'Content-Type: application/json' -d '{"student_email":"student-alr@example.com"}'
DOCS=$(curl -s $A/subjects/$SUB/documents -H "Authorization: Bearer $TT" | /venv/bin/python -c "import sys,json;print(' '.join(d['id']+':'+d['filename'] for d in json.load(sys.stdin)))")
echo "SUB=$SUB" > /tmp/real/state.env; echo "DOCS=\"$DOCS\"" >> /tmp/real/state.env
echo "state: $SUB $DOCS"
# ---- phase B ----
# Phase B (inside py container): curl against the real API on :18000; fictitious data
source /tmp/real/pw.env; source /tmp/real/state.env
A=http://localhost:18000/api/v1
j() { /venv/bin/python -c "import sys,json;d=json.load(sys.stdin);print(d$1)"; }
login() { curl -s -X POST $A/auth/login -H 'Content-Type: application/json' -d "{\"email\":\"$1\",\"password\":\"$2\"}" | j "['access_token']"; }
code() { curl -s -o /tmp/real/body.json -w "%{http_code}" "$@"; }
R=$A/subjects/$SUB/practice-recommendations
ST=$(login student-alr@example.com $SP); ST2=$(login student-alr-2@example.com $SP); TT=$(login teacher-alr@example.com $TP)
echo "1. no token: $(code $R)"
echo "2. teacher: $(code $R -H "Authorization: Bearer $TT") $(cat /tmp/real/body.json | j "['code']")"
echo "3. student without consent can still read (reading needs none): $(code $R -H "Authorization: Bearer $ST") $(cat /tmp/real/body.json | j "['code']" 2>/dev/null)"
for t in $ST $ST2; do curl -s -o /dev/null -X POST $A/users/me/consent -H "Authorization: Bearer $t" -H 'Content-Type: application/json' -d '{"consent_version":"2026-12-v3"}'; done
echo "4. student 2 not enrolled: $(code $R -H "Authorization: Bearer $ST2") $(cat /tmp/real/body.json)"
echo "5. unknown subject: $(code $A/subjects/$(cat /proc/sys/kernel/random/uuid)/practice-recommendations -H "Authorization: Bearer $ST")  malformed: $(code $A/subjects/not-a-uuid/practice-recommendations -H "Authorization: Bearer $ST")"
echo "6. enrolled, nothing saved, nothing published: $(code $R -H "Authorization: Bearer $ST") $(cat /tmp/real/body.json)"
APUNTES=$(echo $DOCS | tr ' ' '\n' | grep apuntes | cut -d: -f1); GUIA=$(echo $DOCS | tr ' ' '\n' | grep guia | cut -d: -f1)
echo "IDS $SUB $APUNTES $GUIA" > /tmp/real/ids.txt
read -r _ _ _ _ < /dev/null; [ -f /tmp/real/published ] || { echo NEEDS_SQL; exit 3; }
echo "7. nothing saved yet, six published: $(code $R -H "Authorization: Bearer $ST") $(cat /tmp/real/body.json)"
Q=$(curl -s $A/subjects/$SUB/practice/$APUNTES -H "Authorization: Bearer $ST")
ANS=$(echo "$Q" | /venv/bin/python -c "import sys,json;d=json.load(sys.stdin);qs=d.get('questions',d.get('items',d));print(json.dumps([{'question_id':q['id'],'revision':q.get('revision',1),'selected_option':2} for q in qs]))")
echo "8. save a practice with 3 wrong answers: $(code -X POST $A/subjects/$SUB/practice/$APUNTES/attempts -H "Authorization: Bearer $ST" -H 'Content-Type: application/json' -d "{\"attempt_key\":\"$(cat /proc/sys/kernel/random/uuid)\",\"answers\":$ANS}")"
echo "9. recommendations: $(code $R -H "Authorization: Bearer $ST") $(cat /tmp/real/body.json)"
echo "10. keys of the response: $(cat /tmp/real/body.json | /venv/bin/python -c "import sys,json;d=json.load(sys.stdin);print(sorted(d), sorted(d['items'][0]))")"
echo "11. student 2 sees nothing of student 1 (not enrolled): $(code $R -H "Authorization: Bearer $ST2")"
echo "12. POST is not allowed: $(code -X POST $R -H "Authorization: Bearer $ST")"
