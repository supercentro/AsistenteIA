"""One launch of comparison-1, authorised by the owner on 2026-12-27. It never retries, and it
refuses to start if the run directory already exists. The key is read from the existing
backend/.env into this process only: never printed, never written."""

import ctypes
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

log = open(HERE / f"comparison-1-{'plan' if PLAN else 'progress'}.log", "a", buffering=1,
           encoding="utf-8")
sys.stdout = sys.stderr = log


def note(text: str) -> None:
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {text}", flush=True)


code = 99
try:
    if (HERE / "comparison-1").exists():
        raise FileExistsError
    lines = ENV_FILE.read_text(encoding="utf-8-sig").splitlines()
    found = [line for line in lines if re.match(r"\s*GOOGLE_API_KEY\s*=", line)]
    os.environ["GOOGLE_API_KEY"] = found[-1].split("=", 1)[1].strip().strip("\"'")
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # awake while it runs
    from tests.evaluation.pipeline.diagnose import main

    argv = [
        "--compare-formats", "--run-dir", str(HERE / "comparison-1"), "--revision", "d3c1110",
        "--ragas-image", "aeval-frozen/ragas:d3c1110", "--allow-real-provider",
        "--daily-limit", "500", "--used-today", "259",
    ]
    if PLAN:
        argv.append("--plan")
    note(f"start pid={os.getpid()} {'plan only' if PLAN else 'REAL RUN'}")
    code = main(argv)
except BaseException as error:  # the type only: a message could echo input
    note(f"launcher stopped: {type(error).__name__}")
finally:
    note(f"end exit={code}")
