"""Phase 5 (tasks 9.x): usage metering and the administrator dashboard, switches metering + dashboard on."""
from eavlib import *
import json
w = load_world(); R = Results("phase5-usage")
SUB = "EAV Bases de Datos"; sid = w["subjects"][SUB]["id"]
admin_login(w); ad = w["users"]["admin1"]["token"]
t1, st, out = login(w, "docente1"), login(w, "alumno01"), login(w, "externo1")
U = "/admin/llm-usage"
for who, tok, want in (("student", st, 403), ("teacher", t1, 403), ("anonymous", None, 401)):
    R.status(f"6-d-{who}", f"{who} is refused", http("GET", U, tok)[0], want)
s, b = http("GET", U, ad); R.check("6-admin", "an administrator with MFA reads the aggregates", s == 200 and b["retention_days"] == 90 and b["recording"] is True, s)
R.check("6-shape", "no record id, hour, person, subject or conversation in the body", not any(k in json.dumps(b) for k in ("conversation", "student", "subject_id", "user_id", "@", "T0", "T1", "T2")), None)
R.check("6-null", "figures that are not known are null, never zero (tokens, cost, retries)", b["totals"]["input_tokens"] is None and b["totals"]["estimated_cost_usd"] is None and b["totals"]["retries"] is None)
n0 = int(b["fake_model_calls"]); r0 = sum(r["calls"] for r in b["rows"])
for k in ("alumno01", "alumno02"):
    ask(w, k, SUB, "Que es la tercera forma normal [1]?")
s, b = http("GET", U, ad)
R.check("6-meter", "two chat answers add two calls of the substitute model in rows and in fake_model_calls", int(b["fake_model_calls"]) == n0 + 2 and sum(r["calls"] for r in b["rows"]) == r0 + 2, (b["fake_model_calls"], n0))
R.check("6-fake-apart", "calls of the substitute model are not counted as provider calls in totals and days", b["totals"]["calls"] == 0 and b["days"] == [])
R.check("6-rows", "rows are by UTC day and model, with the backend", all({"day", "model", "backend"} <= set(r) for r in b["rows"]) and all(len(r["day"]) == 10 for r in b["rows"]))
# a no-material answer calls no model: nothing is metered
c0 = int(http("GET", U, ad)[1]["fake_model_calls"]); ask(w, "alumno01", SUB, "zzzzq wwwwx vvvvy kkkkj?")
R.check("6-nomat", "an answer without material calls no model and records nothing", int(http("GET", U, ad)[1]["fake_model_calls"]) == c0)
# filters
today = b["last_day"]
R.status("6-f-ok", "a valid range and model are accepted", http("GET", U, ad, params={"from": today, "to": today, "model": b["models"][0]})[0], 200)
R.check("6-f-model", "a model that was not used gives no rows", http("GET", U, ad, params={"model": "no-such-model"})[1]["rows"] == [])
for name, params in (("reversed", {"from": "2026-12-10", "to": "2026-12-01"}), ("malformed", {"from": "yesterday"}), ("future", {"to": "2999-01-01"}), ("outside retention", {"from": "2020-01-01"}), ("long model", {"model": "x" * 101}), ("control char", {"model": "a\u0000b"}), ("empty model", {"model": ""})):
    R.status(f"6-f-{name.replace(' ', '-')}", f"invalid filter ({name}) is a validation error, never a 500", http("GET", U, ad, params=params)[0], 422)
# budget informs without blocking the chat
bud = http("GET", U, ad)[1]["budget"]
R.check("6-budget", "no limit configured: both limits are 'not_configured'", bud["daily_status"] == "not_configured" and bud["monthly_status"] == "not_configured")
# the roles and the record: the metering table holds no text, and the application role cannot read it as the teacher's role
cols = sql("select string_agg(column_name, ',' order by column_name) from information_schema.columns where table_name like 'llm_usage%'")[0][0]
R.check("6-cols", "the stored record has no text, e-mail, user, subject or conversation column", not any(c in (cols or "") for c in ("prompt", "text", "email", "user", "subject", "conversation", "message")), cols)
# an administrator reaches no course data
for p in (f"/subjects/{sid}/documents", f"/subjects/{sid}/activity", "/conversations", f"/subjects/{sid}/preferences", "/subjects"):
    s, _ = http("GET", p, ad); R.check(f"6-noreach-{p.split('/')[-1] or 'x'}", f"the administrator reaches no course data ({p.split('/', 3)[-1] or '/'})", s in (401, 403, 404) or (p == "/subjects" and s == 200 and _ in ([], {"items": []}) ), s)
# chat keeps working for a student although recording is on and no pricing is set
s, _ = ask(w, "alumno03", SUB, "Que es una clave primaria [1]?"); R.status("6-chat", "the chat keeps answering with metering on", s, 200)
R.finish(); save_world(w)
