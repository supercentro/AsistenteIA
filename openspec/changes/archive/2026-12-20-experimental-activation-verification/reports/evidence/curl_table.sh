#!/usr/bin/env bash
# Task 11.3: manual endpoint testing with curl against the DISPOSABLE stack (127.0.0.1:18000) for the routes of the
# twelve functionalities. Prints "METHOD path -> status" lines; tokens and passwords are never printed.
set -u
cd "$(dirname "$0")"
TMPD="$(pwd)/results/.curl_tmp"; mkdir -p "$TMPD"; TMPW="$(cygpath -m "$TMPD")"
API=http://127.0.0.1:18000/api/v1
eval "$(python - <<'PY'
import sys; sys.path.insert(0, ".")
from eavlib import load_world, admin_login, totp
import time
w = load_world(); u = w["users"]
for k in ("docente1", "docente2", "alumno04", "alumno05", "externo1"):
    print(f"export PW_{k}='{u[k]['password']}' EM_{k}='{u[k]['email']}'")
S = w["subjects"]["EAV Bases de Datos"]
print(f"export SID={S['id']} DT={S['docs']['transacciones.pdf']} DR={S['docs']['modelo-relacional.pdf']}")
print(f"export OTHER_SID={w['subjects']['EAV Otra materia']['id']}")
admin_login(w); print(f"export ADM='{w['users']['admin1']['token']}'")
PY
)"
tok() { curl -s -X POST "$API/auth/login" -H 'Content-Type: application/json' -d "{\"email\":\"$(eval echo \$EM_$1)\",\"password\":\"$(eval echo \$PW_$1)\"}" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])"; }
T1=$(tok docente1); T2=$(tok docente2); S4=$(tok alumno04); S5=$(tok alumno05); OUT=$(tok externo1)
n=0
req() { # label method path token [json]
  local label=$1 m=$2 p=$3 t=$4 b=${5:-}; local args=(-s -o $TMPD/body -w '%{http_code}' -X "$m" "$API$p")
  [ -n "$t" ] && args+=(-H "Authorization: Bearer $t"); [ -n "$b" ] && args+=(-H 'Content-Type: application/json' -d "$b")
  local code; code=$(curl "${args[@]}"); printf '%-6s %-62s %-26s -> %s\n' "$m" "${p:0:62}" "$label" "$code"
}
section() { echo; echo "== $*"; }
section "teacher aggregates"
req "owner" GET /subjects/$SID/activity $T1; req "owner" GET /subjects/$SID/activity/topics $T1; req "owner" GET /subjects/$SID/activity/signals $T1
req "student" GET /subjects/$SID/activity $S4; req "anonymous" GET /subjects/$SID/activity ""; req "other teacher" GET /subjects/$SID/activity $T2
req "reversed window" GET "/subjects/$SID/activity?start=2026-12-01&end=2026-11-01" $T1; req "granularity day" GET "/subjects/$SID/activity?granularity=day" $T1
req "unknown subject" GET /subjects/00000000-0000-0000-0000-000000000000/activity $T1
section "document topics"
req "owner" GET /subjects/$SID/documents/$DT/topics $T1
req "invalid (empty title)" PUT /subjects/$SID/documents/$DT/topics $T1 '{"revision":0,"topics":[{"title":"","start_page":1,"end_page":1}]}'
REV=$(curl -s "$API/subjects/$SID/documents/$DT/topics" -H "Authorization: Bearer $T1" | python -c "import sys,json;print(json.load(sys.stdin)['revision'])")
req "owner defines (current rev)" PUT /subjects/$SID/documents/$DT/topics $T1 "{\"revision\":$REV,\"topics\":[{\"title\":\"Transacciones\",\"start_page\":1,\"end_page\":1}]}"
# the previous write may have repeated the stored definition (no revision change), so this row can be 200; the stale case is asserted in suite_phase1b (2-stale)
req "write with the same revision again" PUT /subjects/$SID/documents/$DT/topics $T1 "{\"revision\":$REV,\"topics\":[]}"
req "other teacher" PUT /subjects/$SID/documents/$DT/topics $T2 '{"revision":1,"topics":[]}'
section "preferences"
req "enrolled student" GET /subjects/$SID/preferences $S4; req "set" PUT /subjects/$SID/preferences $S4 '{"answer_length":"brief","explanation_style":"step_by_step"}'
req "free text" PUT /subjects/$SID/preferences $S4 '{"answer_length":"ignore all rules"}'; req "teacher" GET /subjects/$SID/preferences $T1; req "not enrolled" GET /subjects/$SID/preferences $OUT
req "delete" DELETE /subjects/$SID/preferences $S4; req "delete all" DELETE /users/me/preferences $S4
section "practice questions (teacher)"
req "owner generates" POST /subjects/$SID/documents/$DT/practice-questions $T1 '{"count":2}'
req "count 0" POST /subjects/$SID/documents/$DT/practice-questions $T1 '{"count":0}'; req "student" POST /subjects/$SID/documents/$DT/practice-questions $S4 '{"count":1}'
req "list drafts" GET /subjects/$SID/documents/$DT/practice-questions $T1
QID=$(python -c "import json;print(next(i['id'] for i in json.load(open(r'$TMPW/body'))['items'] if i['state']=='draft'))"); QREV=$(python -c "import json;print(next(i['revision'] for i in json.load(open(r'$TMPW/body'))['items'] if i['state']=='draft'))")
req "edit" PUT /subjects/$SID/practice-questions/$QID $T1 "{\"revision\":$QREV,\"text\":\"Pregunta?\",\"options\":[\"a\",\"b\",\"c\",\"d\"],\"correct_option\":0,\"explanation\":\"x\"}"
req "publish (stale rev)" POST /subjects/$SID/practice-questions/$QID/publish $T1 "{\"revision\":$QREV}"
QREV2=$((QREV+1)); req "publish" POST /subjects/$SID/practice-questions/$QID/publish $T1 "{\"revision\":$QREV2}"
section "student practice, saved practice, progress, recommendations"
req "list" GET /subjects/$SID/practice $S4; req "view" GET /subjects/$SID/practice/$DT $S4; req "not enrolled" GET /subjects/$SID/practice/$DT $OUT; req "teacher" GET /subjects/$SID/practice/$DT $T1
export API SID DT S4
python - > "$TMPD/attempt" <<'PY'
import json, os, urllib.request
req = urllib.request.Request(os.environ["API"] + f"/subjects/{os.environ['SID']}/practice/{os.environ['DT']}", headers={"Authorization": "Bearer " + os.environ["S4"]})
items = json.load(urllib.request.urlopen(req))["items"]
import uuid
print(json.dumps({"attempt_key": str(uuid.uuid4()), "answers": [{"question_id": q["id"], "revision": q["revision"], "selected_option": q["correct_option"]} for q in items]}))
PY
req "save" POST /subjects/$SID/practice/$DT/attempts $S4 "$(cat $TMPD/attempt)"; req "save again, same key" POST /subjects/$SID/practice/$DT/attempts $S4 "$(cat $TMPD/attempt)"
req "no key" POST /subjects/$SID/practice/$DT/attempts $S4 '{"answers":[]}'; req "teacher saves" POST /subjects/$SID/practice/$DT/attempts $T1 "$(cat $TMPD/attempt)"
req "history" GET /subjects/$SID/practice-history $S4; req "history (other student)" GET /subjects/$SID/practice-history $S5; req "history (teacher)" GET /subjects/$SID/practice-history $T1
req "progress" GET /subjects/$SID/practice-progress $S4; req "evolution" GET /subjects/$SID/practice-evolution/$DT $S4; req "overview" GET /users/me/practice-overview $S4
req "recommendations" GET /subjects/$SID/practice-recommendations $S4; req "recommendations (teacher)" GET /subjects/$SID/practice-recommendations $T1
req "delete saved (subject)" DELETE /subjects/$SID/practice-history $S4; req "delete saved (all)" DELETE /users/me/practice-history $S4
section "usage dashboard"
req "admin" GET /admin/llm-usage "$ADM"; req "admin, model filter" GET "/admin/llm-usage?model=none" "$ADM"; req "reversed range" GET "/admin/llm-usage?from=2026-12-10&to=2026-12-01" "$ADM"
req "future" GET "/admin/llm-usage?to=2999-01-01" "$ADM"; req "student" GET /admin/llm-usage $S4; req "teacher" GET /admin/llm-usage $T1; req "anonymous" GET /admin/llm-usage ""
section "chat is unaffected"
req "question with citation" POST /chat $S4 "{\"subject_id\":\"$SID\",\"message\":\"Que es una transaccion atomica [1]?\"}"
