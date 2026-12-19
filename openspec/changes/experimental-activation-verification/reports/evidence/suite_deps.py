"""Tasks 6.1, 8.2-8.5: a switch whose prerequisite is off answers 404 (never serves)."""
from eavlib import *
w = load_world(); R = Results("deps")
sid = w["subjects"]["EAV Bases de Datos"]["id"]
t1, st = login(w, "docente1"), login(w, "alumno04")
tok = {"t": t1, "s": st}
routes = {"activity": ("t", f"/subjects/{sid}/activity"), "topics": ("t", f"/subjects/{sid}/activity/topics"), "signals": ("t", f"/subjects/{sid}/activity/signals"),
          "preferences": ("s", f"/subjects/{sid}/preferences"), "practice": ("s", f"/subjects/{sid}/practice"), "history": ("s", f"/subjects/{sid}/practice-history"),
          "progress": ("s", "/users/me/practice-overview"), "adaptive": ("s", f"/subjects/{sid}/practice-recommendations")}
# (switches on, route that must answer 404, route that must answer 200 or None)
cases = [(["topics"], "topics", None), (["signals"], "signals", None), (["activity", "signals"], "signals", None), (["topics", "signals"], "signals", None),
         (["activity", "topics", "signals"], None, "signals"),
         (["practice"], "practice", None), (["questions", "history"], "history", None), (["history"], "history", None), (["practice", "history"], "history", None),
         (["questions", "practice", "progress"], "progress", None), (["questions", "practice", "history"], "progress", None), (["questions", "practice", "history", "progress"], None, "progress"), (["progress"], "progress", None),
         (["questions", "practice", "history", "adaptive"], "adaptive", None), (["questions", "practice", "history", "progress", "adaptive"], None, "adaptive")]
for on, no, yes in cases:
    code, _ = stack("flags", *on)
    R.check("d-up-" + "+".join(on), "stack recreated with " + "+".join(on), code == 0)
    for who in ("t", "s"):
        tok[who] = login(w, "docente1" if who == "t" else "alumno04")
    if no:
        r, p = routes[no]; R.status(f"d-404-{no}-with-" + "+".join(on), f"{no} with only {'+'.join(on)} on: not served", http("GET", p, tok[r])[0], 404)
    if yes:
        r, p = routes[yes]; R.status(f"d-200-{yes}-with-" + "+".join(on), f"{yes} with {'+'.join(on)} on: served", http("GET", p, tok[r])[0], 200)
stack("flags")
R.finish()
