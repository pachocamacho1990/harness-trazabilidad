"""Genera los entregables para personas: línea base, informe HTML y matriz CSV."""
import csv
from html import escape as h

from nucleo import DOCS

MARCA = {"cubierto": ("✓", "Cubierto"), "parcial": ("◐", "Parcial"), "ausente": ("○", "Ausente"),
         "contradice": ("✕", "Contradice"), "no_aplica": ("–", "No aplica")}
TIPO = {"funcional": "Funcional", "no_funcional": "No funcional", "regla_negocio": "Regla de negocio", "dato": "Dato",
        "integracion": "Integración", "restriccion": "Restricción", "alcance_excluido": "Fuera de alcance"}

CSS = """
:root{--tinta:#1c2430;--suave:#5b6675;--linea:#dde2e8;--fondo:#fff;--panel:#f5f7f9;
--ok:#1f7a4d;--okf:#e3f3ea;--par:#8a5a00;--parf:#fdf0d2;--mal:#b3261e;--malf:#fbe4e2;--aus:#6b2fa0;--ausf:#f0e6f9}
*{box-sizing:border-box}body{margin:0;background:var(--fondo);color:var(--tinta);font:16px/1.55 system-ui,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:40px 24px 80px}h1{font-size:30px;line-height:1.2;margin:0 0 4px}
h2{font-size:21px;margin:48px 0 12px;padding-top:16px;border-top:2px solid var(--tinta)}h3{font-size:17px;margin:0 0 8px}
p{margin:0 0 10px}.meta,.fuente{color:var(--suave);font-size:14px}
.dictamen{margin:24px 0;padding:20px 24px;background:var(--panel);border-radius:8px}
.dictamen strong{font-size:24px;display:block}.d-mal strong{color:var(--mal)}.d-par strong{color:var(--par)}.d-ok strong{color:var(--ok)}
table{border-collapse:collapse;width:100%;font-size:14.5px}th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--linea)}
th{font-size:13px;color:var(--suave)}.scroll{overflow-x:auto}td.c{white-space:nowrap}
.v{display:inline-block;padding:1px 8px;border-radius:4px;font-size:13.5px;white-space:nowrap}
.cubierto{color:var(--ok);background:var(--okf)}.parcial{color:var(--par);background:var(--parf)}
.contradice,.sin_respaldo{color:var(--mal);background:var(--malf)}.ausente{color:var(--aus);background:var(--ausf)}.no_aplica{color:var(--suave);background:var(--panel)}
.hallazgo{border:1px solid var(--linea);border-radius:8px;padding:18px 20px;margin:0 0 14px;break-inside:avoid}
.par{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:12px 0}@media(max-width:720px){.par{grid-template-columns:1fr}}
.par b,.et{font-size:13px;color:var(--suave);font-weight:600;display:block;margin-bottom:4px}
q{quotes:"“" "”"}.cita{margin:0 0 8px}a{color:inherit}ul{padding-left:20px;margin:6px 0}
@media print{main{padding:0;max-width:none}body{font-size:11pt}h2{break-after:avoid}}
"""


def _pag(titulo, cuerpo):
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{h(titulo)}</title><style>{CSS}</style></head><body><main>{cuerpo}</main></body></html>')


def _v(v):
    s, t = MARCA.get(v, ("+", "Sin respaldo"))
    return f'<span class="v {v}">{s} {t}</span>'


def _cita(c, e):
    f = c.frag[e["frag"]]
    if e["frag"].startswith("T-"):
        fuente = " · ".join(x for x in (f.get("hablante"), f.get("ts"), e["frag"]) if x)
    else:
        fuente = " · ".join(x for x in (f.get("archivo"), f.get("seccion"), e["frag"]) if x)
    return f'<p class="cita"><q>{h(e["cita"])}</q><br><span class="fuente">{h(fuente)}</span></p>'


def _citas(c, evs, vacio):
    return "".join(_cita(c, e) for e in evs) or f"<p>{vacio}</p>"


def linea_base(c):
    d = c.requisitos()
    filas = "".join(
        f'<tr><td class="c"><b>{r["id"]}</b><br><span class="fuente">{TIPO[r["tipo"]]}<br>Prioridad {r["prioridad"]}</span></td>'
        f'<td>{h(r["enunciado"])}<ul>{"".join(f"<li>{h(x)}</li>" for x in r["criterios"])}</ul>'
        + (f'<p><b>Pregunta para el cliente:</b> {h(r["pregunta_cliente"])}</p>' if r["estado"] == "ambiguo" else "")
        + f'</td><td>{_citas(c, r["evidencias"], "")}</td></tr>' for r in d["requisitos"])
    desc = "".join(f'<li>{h(str(x.get("candidato")))}: {h(x.get("motivo", ""))}</li>' for x in d.get("descartados", []))
    c.informe.mkdir(exist_ok=True)
    p = c.informe / "linea-base.html"
    p.write_text(_pag(f"Línea base · {c.nombre}",
        f"<h1>Lo que pidió el cliente</h1><p class='meta'>Caso {h(c.nombre)}. {len(d['requisitos'])} requisitos extraídos solo de la "
        "transcripción. Revise tres cosas: si falta algo, si algo no se acordó y si la prioridad es correcta.</p>"
        f'<div class="scroll"><table><tr><th>Id</th><th>Requisito y criterios</th><th>Lo que se dijo</th></tr>{filas}</table></div>'
        + (f"<h2>Candidatos descartados</h2><ul>{desc}</ul>" if desc else "")), encoding="utf-8")
    return p


def informe(c, r):
    m, docs = r["matriz"], c.docs
    por_id = {x["id"]: x for x in m}
    cuenta = {k: sum(x["global_"] == k for x in m) for k in ("cubierto", "parcial", "ausente", "contradicho", "por_confirmar")}
    clase = {"No cumple": "d-mal", "Cumple con observaciones": "d-par", "Cumple": "d-ok"}[r["dictamen"]]
    b = [f'<h1>Verificación de requisitos</h1><p class="meta">Caso {h(r["caso"])} · {r["fecha"]}'
         + (f' · Línea base aprobada por {h(r["aprobacion"]["por"])}' if r["aprobacion"] else "") + "</p>",
         f'<div class="dictamen {clase}"><strong>{r["dictamen"]}</strong>De {len(m)} requisitos del cliente, {cuenta["cubierto"]} están '
         f'cubiertos, {cuenta["parcial"]} parciales, {cuenta["ausente"]} ausentes, {cuenta["contradicho"]} contradichos y {cuenta["por_confirmar"]} por confirmar con el cliente. '
         f'{len(r["extras"])} contenido(s) de los documentos no tienen respaldo en la reunión o la contradicen.</div>']
    if x := r["comparacion"]:
        n = lambda k: ", ".join(f"{a} ({DOCS[d]['nombre']})" for a, d in x[k]) or "ninguno"
        b.append(f'<h2>Cambios desde la versión anterior</h2><ul><li>Resueltos: {n("resueltos")}</li>'
                 f'<li>Persisten: {n("persisten")}</li><li>Nuevos: {n("nuevos")}</li></ul>')
    b.append('<h2>Matriz de trazabilidad</h2><div class="scroll"><table><tr><th>Requisito</th><th>Prioridad</th>'
             + "".join(f"<th>{h(DOCS[d]['nombre'])}</th>" for d in docs) + "</tr>"
             + "".join(f'<tr><td><b>{x["id"]}</b> {h(x["enunciado"])}</td><td>{x["prioridad"].capitalize()}</td>'
                       + "".join(f'<td class="c">{_v(x["celdas"][d]["veredicto"])}</td>' for d in docs) + "</tr>" for x in m)
             + "</table></div>")
    b.append("<h2>Qué corregir</h2>")
    for k in r["hallazgos"]:
        q = por_id[k["requisito"]]
        doc = DOCS[k["documento"]]["nombre"] if k["documento"] else "Todos los documentos"
        b.append(f'<article class="hallazgo"><h3>{q["id"]} · {h(q["enunciado"])}</h3><p>{_v(k["veredicto"])} en {h(doc)}. '
                 f'Severidad {k["severidad"]}.</p><p>{h(k["explicacion"])}</p><div class="par"><div><b>Lo que se dijo en la reunión</b>'
                 f'{_citas(c, q["evidencias"], "")}</div><div><b>Lo que dice el documento</b>{_citas(c, k["evidencias"], "No lo menciona.")}</div></div>'
                 f'<p><span class="et">Corrección propuesta</span>{h(k["correccion"])}</p></article>')
    if not r["hallazgos"]:
        b.append("<p>No hay brechas confirmadas.</p>")
    if r["extras"]:
        b.append('<h2>Contenido que el cliente no pidió</h2><p>Confirme con el cliente o retírelo del alcance.</p>'
                 '<div class="scroll"><table><tr><th>Documento</th><th>Contenido</th><th>Motivo</th></tr>'
                 + "".join(f'<tr><td>{h(DOCS[x["documento"]]["nombre"])}<br><span class="fuente">{", ".join(x["frags"])}</span></td>'
                           f'<td>{h(x["resumen"])}</td><td>{_v(x["veredicto"])} {h(x["motivo"])}</td></tr>' for x in r["extras"]) + "</table></div>")
    if am := [x for x in m if x["estado"] == "ambiguo"]:
        b.append("<h2>Preguntas para el cliente</h2><ul>" + "".join(
            f'<li><b>{x["id"]}</b> {h(x["pregunta_cliente"])}</li>' for x in am) + "</ul>")
    b.append("<h2>Límites de esta verificación</h2><ul>" + "".join(f"<li>{h(x)}</li>" for x in r["limites"])
             + "<li>El sistema comprobó que cada cita existe literalmente en su fuente. La interpretación de cada cita es del modelo "
               "y debe revisarla un analista antes de decidir.</li></ul>")
    c.informe.mkdir(exist_ok=True)
    (c.informe / "informe.html").write_text(_pag(f"Verificación · {r['caso']}", "".join(b)), encoding="utf-8")

    def celda(t):   # evita que Excel ejecute como fórmula un texto que viene de los documentos
        t = str(t)
        return "'" + t if t[:1] in "=+-@" else t
    with open(c.informe / "matriz.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Requisito", "Enunciado", "Tipo", "Prioridad", "Estado", "Resultado", "Evidencia en la reunión"]
                   + [f"{DOCS[d]['nombre']} · {k}" for d in docs for k in ("veredicto", "fragmentos", "explicación", "corrección")])
        for x in m:
            fila = [x["id"], x["enunciado"], TIPO[x["tipo"]], x["prioridad"], x["estado"], x["global_"],
                    " / ".join(f'{e["frag"]}: {e["cita"]}' for e in x["evidencias"])]
            for d in docs:
                z = x["celdas"][d]
                fila += [z["veredicto"], ", ".join(e["frag"] for e in z["evidencias"]), z["explicacion"], z["correccion"]]
            w.writerow([celda(v) for v in fila])
