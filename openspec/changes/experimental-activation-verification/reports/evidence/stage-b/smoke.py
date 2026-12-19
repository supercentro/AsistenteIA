"""Smoke check of one switch (stage B step), run with the disposable world file: expected status of its route."""
import sys, os, time
sys.path.insert(0, "..")
from eavlib import *
w = load_world(); sid = w["subjects"]["EAV Bases de Datos"]["id"]; DT = w["subjects"]["EAV Bases de Datos"]["docs"]["transacciones.pdf"]
want = int(sys.argv[2]); name = sys.argv[1]
t1, st = login(w, "docente1"), login(w, "alumno04"); admin_login(w); ad = w["users"]["admin1"]["token"]
routes = {"activity": (t1, f"/subjects/{sid}/activity"), "topics": (t1, f"/subjects/{sid}/activity/topics"), "signals": (t1, f"/subjects/{sid}/activity/signals"),
          "preferences": (st, f"/subjects/{sid}/preferences"), "questions": (t1, f"/subjects/{sid}/documents/{DT}/practice-questions"),
          "practice": (st, f"/subjects/{sid}/practice"), "history": (st, f"/subjects/{sid}/practice-history"), "progress": (st, "/users/me/practice-overview"),
          "adaptive": (st, f"/subjects/{sid}/practice-recommendations"), "dashboard": (ad, "/admin/llm-usage")}
save_world(w)
R = Results("stage-b-rehearsal")
if name == "metering":
    n0 = sql("select count(*) from llm_usage_events")[0][0]; ask(w, "alumno03", "EAV Bases de Datos", "Que es una clave primaria [1]?")
    n1 = sql("select count(*) from llm_usage_events")[0][0]
    R.check("smoke-metering", "one chat answer leaves one metering row" if want == 200 else "off: no metering row", (int(n1) - int(n0)) == (1 if want == 200 else 0), (n0, n1))
elif name == "recommendations":
    code, out = stack("sql", "select 1")
    import subprocess
    env = ""
    for _ in range(10):  # the frontend container may still be starting right after the recreation
        env = subprocess.run(["docker", "exec", os.environ.get("WEB_CONTAINER", "eav-web-" + run_id().replace("run.", "")), "printenv", "VITE_TEACHER_RECOMMENDATIONS_ENABLED"], capture_output=True, text=True).stdout.strip()
        if env: break
        time.sleep(2)
    R.check("smoke-recommendations", "browser-only switch reaches the frontend container", env == ("true" if want == 200 else "false"), env)
else:
    t, p = routes[name]; R.status(f"smoke-{name}", f"{name}: route answers {want}", http("GET", p, t)[0], want)
R.finish()
