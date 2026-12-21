"""Scenario step 2.4: ONE provider generation per document (count 6, no retry), published by the owning teacher.
Usage: scenario_questions.py <world.json> <api-base> <max-calls>. Stops at the first answer that is not 201 (exit 2 on a provider error, so the
caller applies the critical rollback). Resumable: a document that already has questions is skipped. Prints counts only."""
import sys, time
from scenario_common import *

world_path, api, max_calls = sys.argv[1], Api(sys.argv[2]), int(sys.argv[3])
assert max_calls <= 10, "refused: more than 10 provider calls in this step"
world = load_world(world_path)
calls = 0
for short, owner in SUBJECTS:
    sub = world["subjects"][PREFIX + short]
    token = login(api, world, owner); time.sleep(7)
    for fname, did in sub["docs"].items():
        if sub.setdefault("generated", {}).get(fname):
            continue
        need(calls < max_calls, f"call budget of the step not exceeded ({calls}/{max_calls})", 4)
        s, b = api.call("POST", f"/subjects/{sub['id']}/documents/{did}/practice-questions", token, {"count": 6}, retry429=False)
        calls += 1
        need(s == 201 and b and len(b["items"]) >= 1, f"generation {short}/{fname}: status {s}", 2)
        print(f"INFO stored {len(b['items'])}, discarded {b['discarded']}, duplicates {b['duplicates']}", flush=True)
        for q in b["items"]:
            s2, _ = api.call("POST", f"/subjects/{sub['id']}/practice-questions/{q['id']}/publish", token, {"revision": q["revision"]})
            need(s2 == 200, "publish a draft")
        sub["generated"][fname] = len(b["items"]); save_world(world_path, world)
        time.sleep(13)  # 5 generations a minute at most
print(f"DONE generations {calls}")
