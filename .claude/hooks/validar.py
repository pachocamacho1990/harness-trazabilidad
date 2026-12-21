"""PostToolUse: valida cada archivo de trabajo al escribirlo y devuelve los errores a quien lo escribió."""
from comun import *
import nucleo as n

d = entrada()
r = relativa(d.get("tool_input", {}).get("file_path", ""), d.get("cwd"))
if r and (m := re.fullmatch(r"casos/([\w-]+)/trabajo/(?:partes/)?[\w]+\.json", r)):
    c = n.Caso(m[1])
    if (c.t / "manifiesto.json").exists() and (e := n.validar_archivo(c, RAIZ / r)):
        print(f"{r} tiene {len(e)} error(es). Corrígelos ahora:\n- " + "\n- ".join(e[:20]), file=sys.stderr)
        sys.exit(2)
    try:
        import tablero
        tablero.escribir(c)
    except Exception:
        pass   # el tablero es informativo; nunca frena el trabajo
