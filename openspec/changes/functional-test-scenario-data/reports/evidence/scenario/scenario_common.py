"""Shared helpers of the scenario loaders (standard library only). The world file lives OUTSIDE the repository and keeps the credentials;
nothing secret and no address is printed. Every address must end in @seed.example.com; every subject name starts with [PRUEBA]."""
import json, sys, time, urllib.error, urllib.request
from pathlib import Path

DOMAIN = "@seed.example.com"
PREFIX = "[PRUEBA] "
SUBJECTS = (("Bases de Datos", "teacher01"), ("Inteligencia Artificial", "teacher02"))
STUDENTS = [f"student{n:02d}" for n in range(1, 13)]


class Api:
    def __init__(self, base: str):
        self.base = base.rstrip("/")

    def call(self, method, path, token=None, body=None, files=None, retry429=True):
        for _ in range(6):
            headers, data = {}, None
            if files:
                import secrets
                boundary = "scn" + secrets.token_hex(8)
                name, content = files
                data = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/pdf\r\n\r\n').encode() + content + f"\r\n--{boundary}--\r\n".encode()
                headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
            elif body is not None:
                data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
            if token:
                headers["Authorization"] = "Bearer " + token
            try:
                with urllib.request.urlopen(urllib.request.Request(self.base + path, data=data, method=method, headers=headers), timeout=180) as r:
                    return r.status, json.loads(r.read() or "null")
            except urllib.error.HTTPError as e:
                raw = e.read()
                if e.code == 429 and retry429:
                    time.sleep(min(int(e.headers.get("Retry-After", "30")), 70) + 1)
                    continue
                try:
                    return e.code, json.loads(raw or "null")
                except ValueError:
                    return e.code, None
        return 429, None


def load_world(path: str) -> dict:
    world = json.loads(Path(path).read_text(encoding="utf-8"))
    for key, user in world["users"].items():
        assert user["email"].endswith(DOMAIN), "refused: an address outside the synthetic domain"
    return world


def save_world(path: str, world: dict) -> None:
    Path(path).write_text(json.dumps(world), encoding="utf-8")


def need(ok: bool, what: str, code: int = 1):
    print(("PASS " if ok else "FAIL ") + what, flush=True)
    if not ok:
        sys.exit(code)


def login(api: Api, world: dict, key: str) -> str:
    u = world["users"][key]
    s, b = api.call("POST", "/auth/login", body={"email": u["email"], "password": u["password"]})
    need(s == 200 and b and "access_token" in b, f"login {key}")
    return b["access_token"]
