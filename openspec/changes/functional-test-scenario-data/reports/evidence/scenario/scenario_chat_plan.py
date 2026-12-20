"""Scenario step 2.3: writes, for each [PRUEBA] subject, the plan file and the fixture that second_api.py load reads (no Gemini: the
loader API uses the substitute model). Usage: scenario_chat_plan.py <world.json> <out-dir>. Prints counts only."""
import json, random, sys
from pathlib import Path
from scenario_common import *
from scenario_content import CONTENT

world = load_world(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
# (students asking, of them with a signal) per topic, in document order: below 5 -> suppressed, exactly 5 -> shown, signal needs 5 per side
TOPIC_PLAN = [(4, 0), (7, 0), (12, 7), (6, 3), (9, 0), (12, 6), (3, 0), (5, 0), (8, 2), (4, 0), (10, 5), (2, 0)]
NEUTRAL = ("Que es {t}?", "Como funciona {t}?", "Dame un ejemplo de {t}", "Resumi {t} en pocas lineas")
# ASCII only: the loader pipes its source through a Windows console encoding
SIGNAL = ("No entiendo {t}, me lo explicas de nuevo?", "Sigo sin entender {t}, explicamelo otra vez", "No entendi {t}, me lo explicas otra vez?")
OFFTOPIC = "Quien gano el mundial de futbol de 2010?"
for short, owner in SUBJECTS:
    topics = [title.lower() for pages in CONTENT[short].values() for title, _ in pages]
    plan = []
    for t, (asked, signalled) in enumerate(TOPIC_PLAN):
        start = (t * 5) % 12
        for k in range(asked):
            student = (start + k) % 12
            if k < signalled:
                text = SIGNAL[(student + t) % len(SIGNAL)].format(t=topics[t])
            else:
                text = NEUTRAL[(student + t) % len(NEUTRAL)].format(t=topics[t])
            plan.append({"student": student, "text": text})
    plan += [{"student": 2, "text": OFFTOPIC}, {"student": 9, "text": OFFTOPIC}]
    random.Random(short).shuffle(plan)
    sub = world["subjects"][PREFIX + short]
    fixture = {"users": {"students": [{"email": world["users"][k]["email"], "password": world["users"][k]["password"]} for k in STUDENTS]}, "subject_id": sub["id"]}
    slug = short.replace(" ", "-")
    (out / f"plan-{slug}.json").write_text(json.dumps(plan), encoding="utf-8")
    (out / f"fixture-{slug}.json").write_text(json.dumps(fixture), encoding="utf-8")
    print(f"{short}: {len(plan)} questions, {len(set(p['student'] for p in plan))} students")
