"""PreToolUse: protege los originales y aísla a cada subagente para que su juicio sea independiente."""
from comun import *

d = entrada()
herr, inp, agente = d.get("tool_name", ""), d.get("tool_input", {}), d.get("agent_type") or ""

# agente -> (rutas que puede leer, archivo que puede escribir)
C = r"casos/[\w-]+/trabajo/"
METODO = r"\.claude/skills/.*"
REGLAS = {
    "extractor-requisitos": ([C + r"texto/bloques/transcripcion_B\d+\.txt", C + r"participantes\.json",
                              C + r"partes/extraccion_B\d+\.json"], "extraccion"),
    "auditor-cobertura": ([C + r"texto/transcripcion\.txt", C + r"texto/bloques/transcripcion_B\d+\.txt", C + r"participantes\.json",
                           C + r"requisitos\.json", C + r"partes/auditoria_R\d\.json"], "auditoria"),
    "trazador": ([C + r"texto/(?!transcripcion).*", C + r"lotes/requisitos_L\d+\.json", C + r"partes/trazado_.*"], "trazado"),
    "trazador-inverso": ([C + r"texto/.*", C + r"requisitos\.json", C + r"participantes\.json", C + r"partes/inverso_.*"], "inverso"),
    "refutador": ([C + r"texto/.*", C + r"lotes/refutacion_.*", C + r"partes/refutacion_.*"], "refutacion"),
}


SESIONES.mkdir(parents=True, exist_ok=True)
(SESIONES / "ultima").write_text("ok", encoding="utf-8")   # prueba de que los hooks están activos


def negar(motivo):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": motivo}}, ensure_ascii=False))
    sys.exit(0)


escribe = herr in ("Write", "Edit", "MultiEdit", "NotebookEdit")
if herr in ("Bash", "PowerShell"):
    cmd = inp.get("command", "")
    if "aprobacion.json" in cmd:
        negar("La aprobación solo se registra con 'arnes.py aprobar', que pide confirmación a la persona.")
    if m := re.search(r"arnes\.py[\"']?\s+(?:preparar|siguiente|aprobar|informe)\s+([\w-]+)", cmd):
        SESIONES.mkdir(parents=True, exist_ok=True)
        s = sesion(d)
        previo = json.loads(s.read_text(encoding="utf-8")) if s.exists() else {}
        if previo.get("caso") != m[1]:
            s.write_text(json.dumps({"caso": m[1]}), encoding="utf-8")
    sys.exit(0)

ruta = inp.get("file_path") or inp.get("notebook_path") or inp.get("path") or d.get("cwd") or str(RAIZ)
r = relativa(ruta, d.get("cwd"))

if r and r.endswith("/esperado.json") and not escribe:
    negar("Es el solucionario del caso de prueba. Usa 'arnes.py evaluar' cuando termine la verificación.")
if agente in REGLAS:
    leer, prefijo = REGLAS[agente]
    if escribe:
        if not (r and re.fullmatch(C + rf"partes/{prefijo}_[\w]+\.json", r)):
            negar(f"{agente} solo puede escribir partes/{prefijo}_*.json, en la ruta indicada en su tarea.")
    elif not (r and any(re.fullmatch(p, r) for p in [*leer, METODO])):
        negar(f"{agente} trabaja aislado y no puede leer '{r or ruta}'. Usa solo los archivos de tu tarea"
              + (" e indica un archivo concreto en 'path'." if herr in ("Grep", "Glob") else "."))
elif escribe and r:
    if re.match(r"casos/[\w-]+/entrada/", r):
        negar("Los documentos originales no se modifican. Propón la corrección en la respuesta o en un archivo aparte.")
    if re.fullmatch(C + r"(aprobacion|manifiesto|fragmentos|resultado)\.json|" + C + r"(texto|lotes|historial)/.*|casos/[\w-]+/informe/.*", r):
        negar("Este archivo lo genera arnes.py; no se edita a mano.")
    if re.fullmatch(C + r"partes/.*", r):
        negar("Las partes las escriben los subagentes. Lanza de nuevo el subagente que indique 'arnes.py siguiente'.")
