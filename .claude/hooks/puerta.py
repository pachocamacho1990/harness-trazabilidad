"""Stop: mientras el caso abierto en esta sesión tenga trabajo pendiente, no deja cerrar el turno."""
from comun import *
import nucleo as n

d, s = entrada(), None
s = sesion(d)
if not s.exists():
    sys.exit(0)
if any(t.get("status") in ("running", "pending") for t in d.get("background_tasks") or []):
    sys.exit(0)   # los subagentes despiertan a Claude al terminar
est = json.loads(s.read_text(encoding="utf-8"))
c = n.Caso(est["caso"])
p = n.siguiente(c)
if p["humano"] or p["fase"] in ("terminado", "preparar"):
    s.unlink()    # si la persona responde, el siguiente comando vuelve a abrir la sesión
    sys.exit(0)
firma = json.dumps([p["fase"], [t["prompt"] for t in p["tareas"]], p["errores"]], ensure_ascii=False)
est["veces"] = est.get("veces", 0) + 1 if est.get("firma") == firma else 1
est["firma"] = firma
if est["veces"] > n.CFG["max_repeticiones_sin_avance"]:
    s.unlink()
    print(json.dumps({"systemMessage": f"Verificación de {c.nombre} detenida en la fase '{p['fase']}' tras {est['veces'] - 1} intentos sin avance. "
                      f"No hay informe final. Para retomar, dile a Claude: continúa con {c.nombre}"}, ensure_ascii=False))
    sys.exit(0)
s.write_text(json.dumps(est, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"decision": "block", "reason": f"El caso {c.nombre} no ha terminado: fase '{p['fase']}', {len(p['tareas'])} tarea(s). "
                  f"Ejecuta 'arnes.py siguiente {c.nombre}' y continúa. Si algo te impide avanzar, explícalo a la persona."}, ensure_ascii=False))
