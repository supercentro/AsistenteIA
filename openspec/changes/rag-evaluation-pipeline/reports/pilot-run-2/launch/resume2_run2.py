"""Second resume of run-2, authorised by the owner on 2026-12-27. It never retries, and it refuses to
start unless run-2 has had exactly two attempts. The key is read from the existing backend/.env
into this process only: never printed, never written."""

import ctypes
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Trabajo\Cursos\Liders\New folder\Proyecto_Final_entrega1\Proyecto_Final")
BACKEND = ROOT / "AsistenteIA-kan8-f2-wt" / "backend"
ENV_FILE = ROOT / "AsistenteIA" / "backend" / ".env"
HERE = Path(__file__).parent
PLAN = "--plan" in sys.argv[1:]

log = open(HERE / ("run-2-resume2-plan.log" if PLAN else "run-2-resume2-progress.log"), "a",
           buffering=1, encoding="utf-8")
sys.stdout = sys.stderr = log


def note(text: str) -> None:
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {text}", flush=True)


code = 99
try:
    if json.loads((HERE / "run-2" / "run.json").read_text(encoding="utf-8"))["attempts"] != 2:
        raise RuntimeError
    lines = ENV_FILE.read_text(encoding="utf-8-sig").splitlines()
    found = [line for line in lines if re.match(r"\s*GOOGLE_API_KEY\s*=", line)]
    os.environ["GOOGLE_API_KEY"] = found[-1].split("=", 1)[1].strip().strip("\"'")
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    # Keep the machine awake while this process lives; no power setting is changed.
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    from tests.evaluation.pipeline.__main__ import main

    argv = [
        "--resume", "--run-dir", str(HERE / "run-2"), "--revision", "d331c0f",
        "--allow-real-provider", "--max-requests", "300", "--daily-limit", "500",
        "--used-today", "47",
        "--backend-image", "aeval-frozen/backend:d331c0f",
        "--ragas-image", "aeval-frozen/ragas:d331c0f",
        "--deepeval-image", "aeval-frozen/deepeval:d331c0f",
        "--database-image", "aeval-frozen/database:d331c0f",
    ]
    if PLAN:
        argv.append("--plan")
    note(f"start pid={os.getpid()} {'plan only' if PLAN else 'REAL RESUME'}")
    code = main(argv)
except BaseException as error:  # the type only: a message could echo input
    note(f"launcher stopped: {type(error).__name__}")
finally:
    note(f"end exit={code}")
