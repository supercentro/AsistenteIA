"""Scenario step 2.5: saved practice of the student profiles (public API, deterministic answers, real timestamps).
Usage: scenario_practice.py <world.json> <api-base>. Resumable by deterministic attempt keys. Prints counts only."""
import random, sys, time, uuid
from scenario_common import *

# student index -> {document index: [share of correct answers per attempt]}
ALL = lambda p: {d: [p] for d in range(4)}
PROFILES = {
    0: ALL(0.9), 1: ALL(0.6), 2: ALL(0.25),
    3: {0: [0.3, 0.5, 0.8], 1: [0.6], 2: [0.6], 3: [0.6]},
    4: {1: [0.8, 0.6, 0.3], 0: [0.7], 2: [0.7]},
    5: {2: [0.5, 0.2, 0.7], 3: [0.5]},
    8: {0: [1.0]}, 9: {0: [0.5], 3: [0.5]}, 10: {3: [0.4, 0.4, 0.6]}, 11: ALL(0.7),
}  # 6 only reads, 7 does nothing
world_path, api = sys.argv[1], Api(sys.argv[2])
world = load_world(world_path)
tokens = {}
saved = 0
for short, _ in SUBJECTS:
    sub = world["subjects"][PREFIX + short]
    docs = list(sub["docs"].items())
    for idx, plan in sorted(PROFILES.items()):
        key = STUDENTS[idx]
        if key not in tokens:
            tokens[key] = login(api, world, key); time.sleep(7)
        for d, shares in plan.items():
            fname, did = docs[d]
            s, listing = api.call("GET", f"/subjects/{sub['id']}/practice/{did}", tokens[key])
            need(s in (200, 404), f"{key} reads the questions of {short}/{fname}")
            items = listing["items"] if s == 200 else []
            if not items:  # a document whose generation is still pending: resume later, the attempt keys are deterministic
                print(f"INFO no published questions yet in {short}/{fname}: skipped", flush=True)
                continue
            for att, share in enumerate(shares):
                rng = random.Random(f"{key}{did}{att}")
                wrong = set(rng.sample(range(len(items)), len(items) - round(share * len(items))))
                answers = [{"question_id": q["id"], "revision": q["revision"], "selected_option": (q["correct_option"] + 1) % 4 if i in wrong else q["correct_option"]} for i, q in enumerate(items)]
                s, _ = api.call("POST", f"/subjects/{sub['id']}/practice/{did}/attempts", tokens[key], {"attempt_key": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{sub['id']}/{did}/{key}/{att}")), "answers": answers})
                need(s in (200, 201), f"{key} saves attempt {att + 1} on {short}/{fname}")
                saved += 1
print(f"DONE attempts {saved}")
