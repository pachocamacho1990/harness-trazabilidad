"""Tablero del caso: avance en vivo mientras se trabaja y dashboard del análisis al terminar.

Es un solo archivo HTML que se reescribe en cada paso. Mientras hay trabajo pendiente se recarga solo.
"""
import json, os, sys, time, webbrowser
from html import escape as h

import nucleo as n
from reporte import MARCA, _cita, _citas

PASOS = [("Leer los documentos", ["preparar"]), ("Identificar participantes", ["participantes"]),
         ("Extraer lo que pidió el cliente", ["extraccion"]), ("Consolidar requisitos", ["consolidacion", "retroalimentar"]),
         ("Auditar que no falte nada", ["auditoria", "incorporar_auditoria"]), *([("Aprobar la lista", ["aprobacion"])] if n.CFG["aprobacion_humana"] else []),
         ("Comparar con los documentos", ["trazado"]), ("Refutar los hallazgos", ["refutacion"]), ("Emitir el informe", ["informe"])]
ORDEN = ["cubierto", "parcial", "ausente", "contradice", "no_aplica"]

CSS = """
:root{color-scheme:light dark;--s:#fff;--p:#f6f6f5;--t:#0b0b0b;--t2:#56554f;--l:#e7e7e7;--e:#c2c2c2;--az:#2a6fdb;
--cubierto:#0aac23;--parcial:#fbb315;--ausente:#f18a59;--contradice:#dc3c3d;--no_aplica:#c2c2c2}
@media(prefers-color-scheme:dark){:root{--s:#191919;--p:#232323;--t:#f4f4f2;--t2:#b5b4ad;--l:#303030;--e:#474747;--az:#7fb0ff;--no_aplica:#5c5c5c}}
*{box-sizing:border-box}body{margin:0;background:var(--s);color:var(--t);font:16px/1.5 system-ui,"Segoe UI",sans-serif}
main{max-width:1180px;margin:0 auto;padding:32px 24px 72px}h1{font-size:28px;line-height:1.2;margin:0}h2{font-size:19px;margin:40px 0 12px}
p{margin:0 0 8px}.m{color:var(--t2);font-size:14px}a{color:var(--az)}
.cab{display:flex;justify-content:space-between;gap:24px;align-items:end;flex-wrap:wrap;border-bottom:1px solid var(--l);padding-bottom:16px}
.aviso{background:var(--p);border-radius:8px;padding:16px 20px;margin:20px 0}.aviso b{font-size:18px;display:block}
.toca{outline:2px solid var(--az)}
.dos{display:grid;grid-template-columns:320px 1fr;gap:40px}@media(max-width:860px){.dos{grid-template-columns:1fr;gap:8px}}
ol{list-style:none;margin:0;padding:0}ol li{display:flex;gap:10px;padding:7px 0;color:var(--t2)}ol li.hecho{color:var(--t)}ol li.ahora{color:var(--t);font-weight:600}
ol i{font-style:normal;width:20px;text-align:center;flex:none}
.medidor{height:8px;border-radius:4px;background:var(--l);margin:10px 0 6px}.medidor span{display:block;height:8px;border-radius:4px;background:var(--az)}
.cifras{display:flex;flex-wrap:wrap;gap:12px 40px;margin:24px 0 0}.cifras div{font-size:14px;color:var(--t2)}.cifras strong{display:block;font-size:32px;line-height:1.15;color:var(--t);font-weight:600}
.barra{display:grid;grid-template-columns:200px 1fr;gap:16px;align-items:center;margin:10px 0}.pila{display:flex;gap:2px;height:26px}
.pila span{border-radius:3px;min-width:4px;font-size:13px;line-height:26px;text-align:center;color:#0b0b0b}.pila .contradice{color:#fff}
@media(max-width:620px){.barra{grid-template-columns:1fr;gap:4px}}
.ley{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:var(--t2);margin:12px 0}.ley i,.v i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px}
.cubierto{background:var(--cubierto)}.parcial{background:var(--parcial)}.ausente{background:var(--ausente)}.contradice{background:var(--contradice)}.no_aplica{background:var(--no_aplica)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid var(--l)}th{font-size:13px;color:var(--t2);font-weight:600}
.v{white-space:nowrap}button.v{font:inherit;color:inherit;background:none;border:0;padding:2px 4px;margin:-2px -4px;border-radius:4px;cursor:pointer;text-decoration:underline;text-decoration-color:var(--e);text-underline-offset:4px}
button.v:hover{background:var(--p)}:focus-visible{outline:2px solid var(--az);outline-offset:2px}
.filtros{display:flex;flex-wrap:wrap;gap:12px 20px;margin:0 0 14px;font-size:14px;align-items:end}label{color:var(--t2)}select{display:block;font:inherit;padding:6px 8px;color:var(--t);background:var(--s);border:1px solid var(--e);border-radius:6px}
details{border-bottom:1px solid var(--l)}summary{cursor:pointer;padding:12px 4px}summary .v{margin:0 8px}.cuerpo{padding:0 4px 16px 20px}
.par{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:10px 0}@media(max-width:720px){.par{grid-template-columns:1fr}}.par b{font-size:13px;color:var(--t2)}
.cita{margin:4px 0 8px}.fuente{color:var(--t2);font-size:13.5px}q{quotes:"“" "”"}ul{padding-left:20px}[hidden]{display:none!important}
"""
JS_VIVO = """
const u=document.getElementById('hace');function t(){const m=Math.floor((Date.now()/1000-+u.dataset.t)/60);
u.textContent=m<1?'hace menos de un minuto':'hace '+m+' min';document.getElementById('quieto').hidden=m<10}t();
setInterval(()=>{if(!document.hidden)location.reload()},5000);"""
JS_FIN = """
const $=i=>document.getElementById(i),hs=[...document.querySelectorAll('details[data-doc]')];
function f(){let k=0;hs.forEach(x=>{x.hidden=($('fd').value&&x.dataset.doc!==$('fd').value)||($('fv').value&&x.dataset.v!==$('fv').value)||($('fs').value&&x.dataset.s!==$('fs').value);k+=!x.hidden});
$('cuenta').textContent=k+' de '+hs.length+' brechas'}
['fd','fv','fs'].forEach(i=>$(i)&&$(i).addEventListener('change',f));if($('fd'))f();
document.querySelectorAll('button.v').forEach(b=>b.addEventListener('click',()=>{const x=$(b.dataset.ir);if(!x)return;['fd','fv','fs'].forEach(i=>$(i).value='');f();x.open=true;x.scrollIntoView({behavior:'smooth',block:'center'});x.querySelector('summary').focus({preventScroll:true})}));"""


def _v(v, ir=None):
    s, t = MARCA[v]
    e = "button" if ir else "span"
    return f'<{e} class="v"{f" data-ir={chr(34)}{ir}{chr(34)}" if ir else ""}><i class="{v}"></i>{s} {t}</{e}>'


def _leyenda():
    return '<div class="ley">' + "".join(f'<span><i class="{v}"></i>{MARCA[v][1]}</span>' for v in ORDEN) + "</div>"


def _matriz(c, reqs, celda):
    return ('<div class="scroll"><table><tr><th>Requisito</th><th>Prioridad</th>' + "".join(f"<th>{h(n.DOCS[d]['nombre'])}</th>" for d in c.docs) + "</tr>"
            + "".join(f'<tr><td><b>{r["id"]}</b> {h(r["enunciado"])}</td><td>{r["prioridad"].capitalize()}</td>'
                      + "".join(f"<td>{celda(r, d)}</td>" for d in c.docs) + "</tr>" for r in reqs) + "</table></div>")


def _actividad(c):
    """Lo último que se terminó, según los archivos válidos de cada subagente."""
    nombres = {"extraccion": "Extracción de requisitos", "auditoria": "Auditoría de la lista", "trazado": "Comparación",
               "inverso": "Búsqueda de contenido no pedido", "refutacion": "Refutación de hallazgos"}
    out = []
    for p in sorted(c.partes.glob("*.json"), key=lambda p: -p.stat().st_mtime)[:8]:
        a = p.stem.split("_")
        det = [n.DOCS[x]["nombre"] if x in n.DOCS else {"B": "bloque ", "L": "lote ", "R": "ronda "}.get(x[0], "parte ") + str(int(x.lstrip("BLR"))) for x in a[1:]]
        out.append(f'<tr><td class="m">{time.strftime("%H:%M", time.localtime(p.stat().st_mtime))}</td><td>{nombres.get(a[0], a[0])}: {h(", ".join(det))}</td></tr>')
    return "<table>" + "".join(out) + "</table>" if out else '<p class="m">Aún no hay tareas terminadas.</p>'


def _vivo(c, p):
    i = next(k for k, (_, fs) in enumerate(PASOS) if p["fase"] in fs)
    pasos = "".join(f'<li class="{"hecho" if k < i else "ahora" if k == i else ""}"><i>{"✓" if k < i else "●" if k == i else "○"}</i>{t}</li>' for k, (t, _) in enumerate(PASOS))
    if p["fase"] == "aprobacion":
        av = ('<div class="aviso toca"><b>Te toca a ti: revisa la lista de requisitos</b>'
              '<p>Todo lo demás se compara contra esa lista. Mira si falta algo, si algo no se acordó y si la prioridad es correcta.</p>'
              '<p><a href="linea-base.html" target="_blank">Abrir la lista de requisitos</a> y luego responde en Claude Code.</p></div>')
    elif p["fase"] == "participantes":
        av = '<div class="aviso"><b>Identificando quién es del cliente</b><p>Si hay dudas, Claude te lo pregunta en Claude Code.</p></div>'
    else:
        tot, pend = p["total"], len(p["tareas"])
        av = (f'<div class="aviso"><b>{PASOS[i][0]}</b>' + (f'<div class="medidor"><span style="width:{100 * (tot - pend) / tot:.0f}%"></span></div>'
              f'<p>{tot - pend} de {tot} tareas terminadas en este paso.</p>' if tot else "<p>En curso.</p>") + "</div>")
    fs = [f for f in [*c.partes.glob("*.json"), c.t / "requisitos.json", c.t / "manifiesto.json"] if f.exists()]
    ult = max((f.stat().st_mtime for f in fs), default=time.time())
    b = [av, '<p id="quieto" class="aviso" hidden>No hay avances recientes. Si cerraste Claude Code, ábrelo y escribe '
         f'<b style="display:inline;font-size:inherit">continúa con {c.nombre}</b> para continuar.</p>',
         f'<div class="dos"><section><h2>Paso {i + 1} de {len(PASOS)}</h2><ol>{pasos}</ol></section><section><h2>Terminado hace poco</h2>'
         f'<p class="m">Último avance: <span id="hace" data-t="{ult:.0f}"></span></p>{_actividad(c)}</section></div>']
    pr = c.t / "requisitos.json"
    if p["fase"] in ("trazado", "refutacion", "informe") and pr.exists():
        ver = {}
        for f in c.partes.glob("trazado_*.json"):
            if not n.validar_archivo(c, f):
                doc = f.stem.split("_", 2)[2]
                ver.update({(r["requisito"], doc): r["veredicto"] for r in n.leer_json(f)["resultados"]})
        b.append('<h2>Resultados provisionales</h2><p class="m">Pueden cambiar cuando el refutador los revise.</p>'
                 + _matriz(c, c.requisitos()["requisitos"], lambda r, d: _v(ver[(r["id"], d)]) if (r["id"], d) in ver else '<span class="m">Pendiente</span>'))
    return "".join(b), JS_VIVO


def _fin(c):
    r = n.leer_json(c.t / "resultado.json")
    m, hs = r["matriz"], r["hallazgos"]
    por = {x["id"]: x for x in m}
    idh = lambda q, d: f"h-{q}-{d or 'todos'}"
    cub = sum(x["global_"] == "cubierto" for x in m)
    graves = sum(x["severidad"] in ("crítica", "alta") for x in hs)
    amb = [x for x in m if x["estado"] == "ambiguo"]
    b = [f'<div class="aviso"><b style="font-size:24px">{r["dictamen"]}</b><p>{cub} de {len(m)} requisitos del cliente están cubiertos en todos los documentos donde aplican.</p>'
         '<p><a href="informe.html">Informe para compartir</a> · <a href="matriz.csv">Matriz para Excel</a> · <a href="linea-base.html">Requisitos del cliente</a></p></div>',
         f'<div class="cifras"><div><strong>{len(hs)}</strong>brechas por corregir</div><div><strong>{graves}</strong>de severidad crítica o alta</div>'
         f'<div><strong>{len(r["extras"])}</strong>contenidos no pedidos o excluidos</div><div><strong>{len(amb)}</strong>preguntas para el cliente</div></div>']
    if x := r["comparacion"]:
        b.append(f'<p style="margin-top:20px">Frente a la versión anterior: {len(x["resueltos"])} brechas resueltas, {len(x["persisten"])} persisten y {len(x["nuevos"])} son nuevas.</p>')
    b.append("<h2>Cómo cumple cada documento</h2>")
    for d in c.docs:
        k = {v: sum(x["celdas"][d]["veredicto"] == v for x in m) for v in ORDEN}
        b.append(f'<div class="barra"><span>{h(n.DOCS[d]["nombre"])}</span><div class="pila" role="img" aria-label="{", ".join(f"{MARCA[v][1]} {q}" for v, q in k.items() if q)}">'
                 + "".join(f'<span class="{v}" style="flex:{q}" title="{MARCA[v][1]}: {q} de {len(m)} requisitos">{q}</span>' for v, q in k.items() if q) + "</div></div>")
    b.append(_leyenda() + '<h2>Matriz de trazabilidad</h2><p class="m">Selecciona un resultado subrayado para ver la evidencia.</p>')
    con = {(x["requisito"], x["documento"]) for x in hs}
    b.append(_matriz(c, m, lambda q, d: _v(q["celdas"][d]["veredicto"], idh(q["id"], d) if (q["id"], d) in con else None)))
    if hs:
        op = lambda xs: '<option value="">Todos</option>' + "".join(f'<option value="{a}">{h(t)}</option>' for a, t in xs)
        b.append('<h2>Brechas por corregir</h2><div class="filtros">'
                 f'<label>Documento<select id="fd">{op((d, n.DOCS[d]["nombre"]) for d in c.docs)}</select></label>'
                 f'<label>Resultado<select id="fv">{op((v, MARCA[v][1]) for v in ORDEN[1:4])}</select></label>'
                 f'<label>Severidad<select id="fs">{op((s, s.capitalize()) for s in ("crítica", "alta", "media", "baja"))}</select></label><span id="cuenta" class="m" role="status"></span></div>')
        for x in hs:
            q, doc = por[x["requisito"]], n.DOCS[x["documento"]]["nombre"] if x["documento"] else "Todos los documentos"
            b.append(f'<details id="{idh(q["id"], x["documento"])}" data-doc="{x["documento"] or ""}" data-v="{x["veredicto"]}" data-s="{x["severidad"]}">'
                     f'<summary><b>{q["id"]}</b> {h(q["enunciado"])}<br>{_v(x["veredicto"])}<span class="m">{h(doc)} · severidad {x["severidad"]}</span></summary><div class="cuerpo">'
                     f'<p>{h(x["explicacion"])}</p><div class="par"><div><b>En la reunión</b>{_citas(c, q["evidencias"], "")}</div>'
                     f'<div><b>En el documento</b>{_citas(c, x["evidencias"], "No lo menciona.")}</div></div><p><b>Corrección propuesta:</b> {h(x["correccion"])}</p></div></details>')
    if r["extras"]:
        b.append("<h2>Contenido no pedido o excluido</h2><ul>" + "".join(f'<li>{h(x["resumen"])} <span class="m">({h(n.DOCS[x["documento"]]["nombre"])}, {", ".join(x["frags"])})</span>. {h(x["motivo"])}</li>' for x in r["extras"]) + "</ul>")
    if amb:
        b.append("<h2>Preguntas para el cliente</h2><ul>" + "".join(f'<li>{h(x["pregunta_cliente"])} <span class="m">({x["id"]})</span></li>' for x in amb) + "</ul>")
    b.append("<h2>Límites</h2><ul>" + "".join(f"<li>{h(x)}</li>" for x in r["limites"]) + "<li>Las citas se comprobaron palabra por palabra. Su interpretación es del modelo y debe revisarla un analista.</li></ul>")
    return "".join(b), JS_FIN


def escribir(c, p=None):
    if not (c.t / "manifiesto.json").exists():
        return None
    p = p or n.siguiente(c)
    cuerpo, js = _fin(c) if p["fase"] == "terminado" else _vivo(c, p)
    titulo = {"terminado": "Análisis completo", "aprobacion": "Te toca revisar"}.get(p["fase"], "En progreso")
    ruta = c.informe / "tablero.html"
    n.escribir_texto(ruta, f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{titulo} · {h(c.nombre)}</title>'
                     f'<style>{CSS}</style></head><body><main><header class="cab"><h1>Verificación de requisitos</h1><span class="m">Caso {h(c.nombre)} · {titulo}</span></header>{cuerpo}</main><script>{js}</script></body></html>')
    return ruta


def abrir(ruta):
    """Abre en el navegador de la persona. Devuelve False si este equipo no tiene uno disponible."""
    if not ruta or not n.CFG.get("abrir_navegador", True) or os.environ.get("ARNES_SIN_NAVEGADOR"):
        return False
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    try:
        return webbrowser.open(ruta.resolve().as_uri())
    except Exception:
        return False
