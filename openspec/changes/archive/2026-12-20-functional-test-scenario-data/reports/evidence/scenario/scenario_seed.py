"""Scenario step 2.2: the two [PRUEBA] subjects, their PDFs, the enrolment of the 12 synthetic students and the check of the topics.
Usage: scenario_seed.py <world.json> <material-dir> <api-base>. Resumable (what the world file records is skipped). Stops at the first unexpected answer."""
import sys, time
from pathlib import Path
from scenario_common import *
from scenario_content import CONTENT

world_path, material, api = sys.argv[1], Path(sys.argv[2]), Api(sys.argv[3])
world = load_world(world_path)
tokens = {}
for _, owner in SUBJECTS:
    if owner not in tokens:
        tokens[owner] = login(api, world, owner); time.sleep(7)
for short, owner in SUBJECTS:
    name = PREFIX + short
    sub = world["subjects"].get(name)
    if not sub:
        s, b = api.call("POST", "/subjects", tokens[owner], {"name": name})
        need(s == 201, f"create subject {name}")
        sub = world["subjects"][name] = {"id": b["id"], "owner": owner, "docs": {}}
        save_world(world_path, world)
    for fname in CONTENT[short]:
        if fname not in sub["docs"]:
            s, b = api.call("POST", f"/subjects/{sub['id']}/documents", tokens[owner], files=(fname, (material / short.replace(" ", "-") / fname).read_bytes()))
            need(s == 202, f"upload {fname} to {name}")
            sub["docs"][fname] = b["id"]; save_world(world_path, world)
deadline = time.time() + 900
for short, owner in SUBJECTS:
    sub = world["subjects"][PREFIX + short]
    while time.time() < deadline:
        s, b = api.call("GET", f"/subjects/{sub['id']}/documents", tokens[owner])
        items = b if isinstance(b, list) else (b or {}).get("items", [])
        st = {d["filename"]: d["status"] for d in items}
        if st and all(v in ("ready", "failed") for v in st.values()):
            break
        time.sleep(5)
    need(len(st) >= 4 and all(v == "ready" for v in st.values()), f"documents of {short} processed: {sorted(set(st.values()))}")
for short, owner in SUBJECTS:
    sub = world["subjects"][PREFIX + short]
    for key in STUDENTS:
        s, _ = api.call("POST", f"/subjects/{sub['id']}/enrollments", tokens[owner], {"student_email": world["users"][key]["email"]})
        need(s in (201, 409), f"enrol {key} in {short}")
for short, owner in SUBJECTS:
    sub = world["subjects"][PREFIX + short]
    for fname, did in sub["docs"].items():
        s, b = api.call("GET", f"/subjects/{sub['id']}/documents/{did}/topics", tokens[owner])
        topics = (b or {}).get("topics", []) if isinstance(b, dict) else []
        print(f"INFO {short} {fname}: status {s}, topics {len(topics)}", flush=True)
        need(s == 200 and len(topics) == 3, f"3 topics from the bookmarks of {fname}")
save_world(world_path, world)
print("DONE seed")
