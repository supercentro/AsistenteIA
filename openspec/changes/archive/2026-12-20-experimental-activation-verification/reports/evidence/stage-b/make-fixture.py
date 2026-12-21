"""Rehearsal only: builds the smoke fixture of the disposable stack from the run's world file (never from the owner's stack).
Usage: make-fixture.py <world.json> <fixture.json>. Prints no credential."""
import json, sys
w = json.load(open(sys.argv[1], encoding="utf-8"))
s = w["subjects"]["EAV Bases de Datos"]
fx = {
    "users": {
        "teacher": {k: w["users"]["docente1"][k] for k in ("email", "password")},
        "student": {k: w["users"]["alumno04"][k] for k in ("email", "password")},
        "admin": {k: w["users"]["admin1"][k] for k in ("email", "password", "totp")},
    },
    "subject_id": s["id"], "document_id": s["docs"]["transacciones.pdf"], "subject_name": "EAV Bases de Datos",
    "chat_question": "Que es una clave primaria [1]?",
}
open(sys.argv[2], "w", encoding="utf-8").write(json.dumps(fx))
print("fixture written (no credential printed)")
