import json, os, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / ".claude" / "harness"))
for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding="utf-8")
SESIONES = RAIZ / ".claude" / "harness" / ".sesiones"


def entrada():
    return json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")


def relativa(ruta, cwd):
    """Ruta relativa al proyecto con '/', o None si queda fuera. Resuelve '..' y enlaces."""
    p = Path(ruta)
    p = (p if p.is_absolute() else Path(cwd or RAIZ) / p).resolve()
    try:
        return p.relative_to(RAIZ).as_posix()
    except ValueError:
        return None


def sesion(datos):
    return SESIONES / (re.sub(r"[^\w-]", "", datos.get("session_id", "")) + ".json")
