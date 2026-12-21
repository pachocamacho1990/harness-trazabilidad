"""SessionStart: saluda a la persona y le da a Claude el estado y el siguiente paso, para que tome la iniciativa."""
from comun import *
import nucleo as n

entrada()
SESIONES.mkdir(parents=True, exist_ok=True)
(SESIONES / "ultima").write_text("ok", encoding="utf-8")
py = sys.argv[1] if len(sys.argv) > 1 else "python3"
ctx = [f"Harness de trazabilidad activo. Ejecuta el motor con: {py} .claude/harness/arnes.py <comando> <caso>"]
abiertos, terminados = [], []
for d in sorted(p for p in n.CASOS.glob("*") if (p / "entrada").is_dir() and p.name != "demo"):
    try:
        f = n.siguiente(n.Caso(d.name))["fase"]
    except Exception as e:
        f = f"no se pudo leer el estado ({e})"
    (terminados if f == "terminado" else abiertos).append(d.name)
    ctx.append(f"- Caso {d.name}: fase {f}")
try:
    pend = n.pendientes()
except OSError:
    pend = []
for f, caso in pend[:30]:
    ctx.append(f"- Sin procesar: {f.relative_to(RAIZ).as_posix()}" + (f" (posible versión nueva de un archivo del caso {caso})" if caso else ""))

if pend:
    saludo = f"Hay {len(pend)} documento(s) nuevos en la carpeta documentos/. Escribe cualquier cosa y empiezo a analizarlos."
    accion = "Hay documentos sin procesar: usa la skill empezar con la carpeta documentos/, sin pedir la ruta."
elif abiertos:
    saludo = f"Tienes un análisis sin terminar: {', '.join(abiertos)}. Escribe cualquier cosa y lo retomo."
    accion = f"Hay casos sin terminar: retoma {abiertos[0]} con la skill verificar, o pregunta cuál si hay varios."
else:
    saludo = "Compruebo si los documentos de tu equipo cumplen lo que pidió el cliente. Escribe cualquier cosa y te guío."
    accion = "No hay trabajo pendiente: usa la skill empezar para guiar a la persona."
ctx.append("Si el primer mensaje no pide otra cosa, toma la iniciativa. " + accion)
print(json.dumps({"systemMessage": saludo, "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(ctx)}}, ensure_ascii=False))
