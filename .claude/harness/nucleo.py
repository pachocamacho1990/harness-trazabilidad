"""Motor del harness: prepara, valida, decide el siguiente paso y consolida el resultado.

El estado NO se guarda en un campo editable: se deduce de los archivos que existen y son válidos.
"""
import hashlib, json, os, re, shutil, sys, time, unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
import lectores
from lectores import ErrorEntrada

RAIZ = Path(__file__).resolve().parents[2]
CASOS = RAIZ / "casos"
SESIONES = RAIZ / ".claude" / "harness" / ".sesiones"
CFG = json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8"))
DOCS = CFG["documentos"]

TIPOS = ["funcional", "no_funcional", "regla_negocio", "dato", "integracion", "restriccion", "alcance_excluido"]
PRIORIDADES = ["alta", "media", "baja"]
VEREDICTOS = ["cubierto", "parcial", "ausente", "contradice", "no_aplica"]
CLASES = ["respaldado", "derivado", "sin_respaldo", "contradice", "omitido_en_linea_base"]
ROLES = ["cliente", "equipo", "otro"]


# ---------- utilidades ----------
def leer_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def escribir_json(p, d):
    escribir_texto(p, json.dumps(d, ensure_ascii=False, indent=1))


def escribir_texto(p, t):
    """Escritura atómica: varios subagentes disparan hooks a la vez y nadie debe leer un archivo a medias."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text(t, encoding="utf-8")
    for i in range(20):
        try:
            return os.replace(tmp, p)
        except PermissionError:   # Windows, si otro proceso lo tiene abierto
            time.sleep(0.05)
    tmp.unlink(missing_ok=True)
    raise ErrorEntrada(f"No se pudo escribir {p.name}: otro programa lo tiene abierto.")


def huella(*rutas):
    h = hashlib.sha256()
    for p in rutas:
        h.update(p.name.encode() + b"\0" + p.read_bytes())
    return h.hexdigest()[:16]


def normal(t):
    t = unicodedata.normalize("NFKC", t).casefold()
    for a, b in (("“", '"'), ("”", '"'), ("«", '"'), ("»", '"'), ("’", "'"), ("‘", "'"), ("–", "-"), ("—", "-")):
        t = t.replace(a, b)
    return " ".join(t.split())


def rel(p):
    return Path(p).relative_to(RAIZ).as_posix()


class Caso:
    def __init__(self, nombre):
        if not re.fullmatch(r"[\w-]+", nombre):
            raise ErrorEntrada("El nombre del caso solo admite letras, números, guion y guion bajo.")
        self.nombre, self.dir = nombre, CASOS / nombre
        self.entrada, self.t = self.dir / "entrada", self.dir / "trabajo"
        self.partes, self.lotes, self.texto = self.t / "partes", self.t / "lotes", self.t / "texto"
        self.informe = self.dir / "informe"
        self._frag = self._man = None

    @property
    def manifiesto(self):
        if self._man is None:
            self._man = leer_json(self.t / "manifiesto.json")
        return self._man

    @property
    def frag(self):
        if self._frag is None:
            self._frag = leer_json(self.t / "fragmentos.json")
        return self._frag

    @property
    def docs(self):
        return [d for d in DOCS if d in self.manifiesto["bloques"]]

    def requisitos(self):
        return leer_json(self.t / "requisitos.json")

    def roles(self):
        p = self.t / "participantes.json"
        return leer_json(p) if p.exists() else {}


# ---------- preparar ----------
def nuevo(nombre):
    c = Caso(nombre)
    for g in ["transcripcion", *DOCS]:
        (c.entrada / g).mkdir(parents=True, exist_ok=True)
    return c


def _archivos(c, grupo):
    d = c.entrada / grupo
    if not d.is_dir():
        return []
    fs = [f for f in sorted(d.iterdir()) if f.is_file() and not f.name.startswith((".", "~$"))]
    malos = [f.name for f in fs if f.suffix.lower() not in lectores.SOPORTADOS]
    if malos:
        raise ErrorEntrada(f"Formato no soportado en entrada/{grupo}: {', '.join(malos)}. "
                           f"Usa {', '.join(sorted(lectores.SOPORTADOS))}.")
    return fs


def pendientes():
    """Archivos de documentos/ que aún no están en ningún caso -> [(ruta, caso|None)]; caso si parece una versión nueva."""
    d = RAIZ / "documentos"
    if not d.is_dir():
        return []
    vistos, nombres = set(), {}
    for f in CASOS.glob("*/entrada/*/*"):
        if f.is_file():
            vistos.add(hashlib.sha256(f.read_bytes()).hexdigest())
            nombres[f.name] = f.parents[2].name
    return [(f, nombres.get(f.name)) for f in sorted(d.rglob("*"))
            if f.is_file() and not f.name.startswith((".", "~$")) and f.name != "LEER.txt"
            and hashlib.sha256(f.read_bytes()).hexdigest() not in vistos]


def _partir(t, maximo=110):
    if len(t.split()) <= maximo:
        return [t]
    out, buf = [], ""
    for o in re.split(r"(?<=[.!?;])\s+", t):
        if buf and len((buf + " " + o).split()) > maximo:
            out.append(buf)
            buf = o
        else:
            buf = (buf + " " + o).strip()
    return out + [buf] if buf else out


def _linea(i, f):
    if i.startswith("T-"):
        return f"[{i}] {f.get('ts') or ''} {f.get('hablante') or '(sin hablante)'}: {f['texto']}"
    return f"[{i}] {'#' * f['nivel'] + ' ' if f.get('nivel') else ''}{f['texto']}"


def _fragmentar(c, grupo, archivos):
    pref, frags, avisos, n = ("T" if grupo == "transcripcion" else DOCS[grupo]["prefijo"]), {}, [], 0
    for f in archivos:
        if grupo == "transcripcion":
            segs, av = lectores.leer_transcripcion(f)
            items = [dict(hablante=h, ts=ts, texto=p) for h, ts, tx in segs for p in _partir(tx)]
        else:
            bl, av = lectores.leer_documento(f)
            items, seccion = [], ""
            for nivel, tx in bl:
                tx = " ".join(tx.split())
                if nivel:
                    seccion = tx
                items += [dict(nivel=nivel, seccion=seccion, texto=p) for p in _partir(tx)]
            if not items:
                raise ErrorEntrada(f"{f.name}: no se extrajo texto.")
        avisos += av
        for it in items:
            n += 1
            frags[f"{pref}-{n:04d}"] = dict(it, archivo=f.name)
    return frags, avisos


def _archivar(c, rutas):
    rutas = [r for r in rutas if r.exists()]
    if not rutas:
        return
    h = c.t / "historial"
    dest = h / f"v{len(list(h.glob('v*'))) + 1:02d}"
    dest.mkdir(parents=True)
    for r in rutas:
        shutil.move(str(r), str(dest / r.name))


def preparar(nombre):
    c = Caso(nombre)
    if not c.entrada.is_dir():
        raise ErrorEntrada(f"No existe casos/{nombre}/entrada. Créalo con: arnes.py nuevo {nombre}")
    grupos = {g: _archivos(c, g) for g in ["transcripcion", *DOCS]}
    if not grupos["transcripcion"]:
        raise ErrorEntrada(f"Falta la transcripción en casos/{nombre}/entrada/transcripcion/")
    if not any(grupos[d] for d in DOCS):
        raise ErrorEntrada("Falta al menos un documento del equipo: " + ", ".join(f"entrada/{d}/" for d in DOCS))
    grupos = {g: a for g, a in grupos.items() if a}
    huellas = {g: huella(*a) for g, a in grupos.items()}
    previo = c.manifiesto["huellas"] if (c.t / "manifiesto.json").exists() else None
    if previo == huellas:
        return c, "sin_cambios"

    # Se lee todo antes de tocar el trabajo previo: un archivo ilegible no destruye nada.
    leidos = {g: _fragmentar(c, g, a) for g, a in grupos.items()}

    cambio = "nuevo"
    if previo:
        if previo.get("transcripcion") != huellas["transcripcion"]:
            cambio = "transcripcion"
            _archivar(c, [c.partes, c.lotes, c.t / "requisitos.json", c.t / "aprobacion.json",
                          c.t / "participantes.json", c.t / "resultado.json"])
        else:
            tocados = [d for d in DOCS if previo.get(d) != huellas.get(d)]
            cambio = "documentos: " + ", ".join(tocados)
            _archivar(c, [c.t / "resultado.json"] + [p for d in tocados for pat in
                      (f"trazado_*_{d}.json", f"inverso_{d}_*.json", f"refutacion_{d}_*.json")
                      for p in c.partes.glob(pat)])

    frags, avisos, bloques = {}, [], {}
    shutil.rmtree(c.texto, ignore_errors=True)
    (c.texto / "bloques").mkdir(parents=True)
    for g, (fr, av) in leidos.items():
        frags.update(fr)
        avisos += av
        (c.texto / f"{g}.txt").write_text("\n".join(_linea(i, f) for i, f in fr.items()), encoding="utf-8")
        ids, total = list(fr), sum(len(f["texto"].split()) for f in fr.values())
        objetivo = total / max(1, -(-total // CFG["palabras_por_bloque"]))
        grupos_ids, buf, w = [], [], 0
        for i in ids:
            buf.append(i)
            w += len(fr[i]["texto"].split())
            if w >= objetivo:
                grupos_ids.append(buf)
                buf, w = [], 0
        if buf:
            grupos_ids.append(buf)
        bloques[g] = {}
        for k, b in enumerate(grupos_ids, 1):
            pos = ids.index(b[0])
            ctx = ids[max(0, pos - 8):pos]
            cab = (["=== CONTEXTO PREVIO (solo para entender; pertenece a otro bloque) ==="]
                   + [_linea(i, fr[i]) for i in ctx] + ["=== FIN DEL CONTEXTO ==="]) if ctx else []
            bloques[g][f"B{k:02d}"] = b
            (c.texto / "bloques" / f"{g}_B{k:02d}.txt").write_text(
                "\n".join(cab + [_linea(i, fr[i]) for i in b]), encoding="utf-8")
    c.partes.mkdir(exist_ok=True)
    c.lotes.mkdir(exist_ok=True)
    escribir_json(c.t / "fragmentos.json", frags)
    hablantes = sorted({f["hablante"] for i, f in frags.items() if i[0:2] == "T-" and f.get("hablante")})
    escribir_json(c.t / "manifiesto.json", dict(
        huellas=huellas, archivos={g: [f.name for f in a] for g, a in grupos.items()},
        hablantes=hablantes, avisos=avisos, bloques=bloques,
        palabras={g: sum(len(f["texto"].split()) for f in fr.values()) for g, (fr, _) in leidos.items()}))
    c._man = c._frag = None
    return c, cambio


# ---------- validación ----------
def _campos(o, req, donde):
    if not isinstance(o, dict):
        return [f"{donde}: debe ser un objeto"]
    return [f"{donde}: falta '{k}'" for k in req if o.get(k) in (None, "", [])]


def _opcion(o, k, valores, donde):
    return [] if o.get(k) in valores else [f"{donde}: {k}={o.get(k)!r}; use uno de {valores}"]


def _evidencias(c, evs, donde, prefijo=None, obligatoria=True):
    if not evs:
        return [f"{donde}: necesita al menos una evidencia con cita literal"] if obligatoria else []
    err, ids = [], None
    for n, e in enumerate(evs):
        d = f"{donde}.evidencias[{n}]"
        if not isinstance(e, dict) or not e.get("frag") or not e.get("cita"):
            err.append(f"{d}: use {{\"frag\":\"X-0001\",\"cita\":\"texto literal\"}}")
            continue
        i = e["frag"]
        if i not in c.frag:
            err.append(f"{d}: el fragmento {i} no existe")
            continue
        if prefijo and not i.startswith(prefijo + "-"):
            err.append(f"{d}: {i} no pertenece al documento esperado ({prefijo})")
            continue
        texto, cita = normal(c.frag[i]["texto"]), normal(e["cita"])
        ids = ids or list(c.frag)
        sig = ids[ids.index(i) + 1] if ids.index(i) + 1 < len(ids) else None
        ampliado = texto + " " + normal(c.frag[sig]["texto"]) if sig and sig.split("-")[0] == i.split("-")[0] else texto
        if cita not in ampliado or (cita not in texto and cita in normal(c.frag[sig]["texto"])):
            err.append(f"{d}: la cita no es literal en {i}. Copie el texto exacto de ese fragmento, sin resumir ni unir con '...'")
        elif len(cita) < 10 and len(texto) >= 10 and len(evs) == 1:
            err.append(f"{d}: cita demasiado corta para probar algo; amplíela")
    return err


def _rango(bloque, rangos, donde):
    vistos, err = set(), []
    for n, r in enumerate(rangos or []):
        try:
            a, b = bloque.index(r["desde"]), bloque.index(r["hasta"])
        except (KeyError, ValueError, TypeError):
            err.append(f"{donde}[{n}]: 'desde'/'hasta' deben ser fragmentos de este bloque")
            continue
        if a > b:
            err.append(f"{donde}[{n}]: rango invertido")
        if not r.get("motivo"):
            err.append(f"{donde}[{n}]: falta 'motivo'")
        vistos |= set(bloque[a:b + 1])
    return vistos, err


def _cobertura(bloque, vistos):
    falta = [i for i in bloque if i not in vistos]
    return [f"Fragmentos sin clasificar ({len(falta)}): {', '.join(falta[:15])}{'…' if len(falta) > 15 else ''}"] if falta else []


def v_extraccion(c, d, b):
    bloque, err, vistos, ids = c.manifiesto["bloques"]["transcripcion"][b], [], set(), set()
    for n, k in enumerate(d.get("candidatos", [])):
        w = f"candidatos[{n}]"
        e = _campos(k, ["id", "enunciado", "tipo", "evidencias"], w)
        err += e
        if e:
            continue
        if not re.fullmatch(rf"{b}-C\d\d+", k["id"]) or k["id"] in ids:
            err.append(f"{w}: id debe ser único y con forma {b}-C01")
        ids.add(k["id"])
        err += _opcion(k, "tipo", TIPOS, w) + _evidencias(c, k["evidencias"], w, "T")
        vistos |= {x.get("frag") for x in k["evidencias"] if isinstance(x, dict)}
    r, e = _rango(bloque, d.get("sin_requisito"), "sin_requisito")
    return err + e + _cobertura(bloque, vistos | r)


def _cliente(c, evs, roles):
    return any(roles.get(c.frag[e["frag"]].get("hablante")) == "cliente" for e in evs if e.get("frag") in c.frag)


def v_requisitos(c, d):
    err, ids, usados, roles = [], set(), set(), c.roles()
    reqs = d.get("requisitos") or []
    if not reqs:
        return ["requisitos.json: la lista 'requisitos' está vacía"]
    for n, r in enumerate(reqs):
        w = r.get("id") or f"requisitos[{n}]"
        e = _campos(r, ["id", "enunciado", "tipo", "prioridad", "estado", "criterios", "evidencias", "origen"], w)
        err += e
        if e:
            continue
        if not re.fullmatch(r"REQ-\d{3}", r["id"]) or r["id"] in ids:
            err.append(f"{w}: id debe ser único y con forma REQ-001")
        ids.add(r["id"])
        usados |= set(r["origen"])
        err += (_opcion(r, "tipo", TIPOS, w) + _opcion(r, "prioridad", PRIORIDADES, w)
                + _opcion(r, "estado", ["confirmado", "ambiguo"], w) + _evidencias(c, r["evidencias"], w, "T"))
        if r["estado"] == "ambiguo" and not r.get("pregunta_cliente"):
            err.append(f"{w}: un requisito ambiguo necesita 'pregunta_cliente'")
        if r["estado"] == "confirmado" and "cliente" in roles.values() and not _cliente(c, r["evidencias"], roles):
            err.append(f"{w}: ninguna evidencia viene del cliente. Cite dónde el cliente lo pide o acepta, o márquelo 'ambiguo'")
    for x in d.get("descartados", []):
        if not x.get("motivo"):
            err.append(f"descartados {x.get('candidato')}: falta 'motivo'")
        usados.add(x.get("candidato"))
    cand = {k["id"] for p in c.partes.glob("extraccion_*.json") for k in leer_json(p).get("candidatos", []) if "id" in k}
    if perdidos := sorted(cand - usados):
        err.append(f"Candidatos perdidos en la consolidación (póngalos en 'origen' o en 'descartados'): {', '.join(perdidos)}")
    return err


def v_auditoria(c, d, ronda):
    err, ids = [], set()
    if not isinstance(d.get("hallazgos"), list):
        return ["falta la lista 'hallazgos' (vacía si no hay ninguno)"]
    for n, h in enumerate(d["hallazgos"]):
        w = f"hallazgos[{n}]"
        e = _campos(h, ["id", "clase", "descripcion", "evidencias"], w)
        err += e
        if e:
            continue
        if not re.fullmatch(rf"A{ronda}-\d\d+", h["id"]) or h["id"] in ids:
            err.append(f"{w}: id debe ser único y con forma A{ronda}-01")
        ids.add(h["id"])
        err += _opcion(h, "clase", ["omision", "distorsion", "decision_reemplazada", "no_acordado", "duplicado"], w)
        err += _evidencias(c, h["evidencias"], w, "T")
    return err


def _v_juicio(c, r, w, ver, doc, tipo):
    """Reglas comunes de evidencia para un veredicto requisito x documento."""
    pref = DOCS[doc]["prefijo"]
    if ver in ("cubierto", "parcial", "contradice"):
        libre = tipo == "alcance_excluido" and ver == "cubierto"
        return _evidencias(c, r.get("evidencias"), w, pref, obligatoria=not libre)
    if ver == "ausente" and len(r.get("busquedas") or []) < 3:
        return [f"{w}: para declarar 'ausente' liste en 'busquedas' al menos 3 términos o sinónimos buscados"]
    return []


def v_trazado(c, d, lote, doc):
    esperado = {r["id"]: r for r in leer_json(c.lotes / f"requisitos_{lote}.json")["requisitos"]}
    err, vistos = [], set()
    for n, r in enumerate(d.get("resultados", [])):
        w = r.get("requisito") or f"resultados[{n}]"
        if w not in esperado or w in vistos:
            err.append(f"{w}: no es de este lote o está repetido")
            continue
        vistos.add(w)
        err += _campos(r, ["veredicto", "explicacion"], w) + _opcion(r, "veredicto", VEREDICTOS, w)
        if r.get("veredicto") in ("parcial", "ausente", "contradice"):
            err += _campos(r, ["correccion"], w)
        err += _v_juicio(c, r, w, r.get("veredicto"), doc, esperado[w]["tipo"])
    if f := sorted(set(esperado) - vistos):
        err.append(f"Requisitos sin veredicto: {', '.join(f)}")
    return err


def v_inverso(c, d, doc, b):
    bloque, err, vistos = c.manifiesto["bloques"][doc][b], [], set()
    ids = {r["id"] for r in c.requisitos()["requisitos"]}
    for n, e in enumerate(d.get("elementos", [])):
        w = f"elementos[{n}]"
        x = _campos(e, ["frags", "resumen", "clasificacion"], w)
        err += x
        if x:
            continue
        if malos := [i for i in e["frags"] if i not in bloque]:
            err.append(f"{w}: fragmentos fuera del bloque: {malos}")
        vistos |= set(e["frags"])
        err += _opcion(e, "clasificacion", CLASES, w)
        cl = e["clasificacion"]
        if cl in ("respaldado", "derivado", "contradice"):
            if not e.get("requisitos") or set(e["requisitos"]) - ids:
                err.append(f"{w}: '{cl}' exige 'requisitos' con ids existentes")
        else:
            err += _campos(e, ["motivo"], w)
        if cl == "omitido_en_linea_base":
            err += _evidencias(c, e.get("evidencias"), w, "T")
        if cl == "sin_respaldo" and len(e.get("busquedas") or []) < 3:
            err.append(f"{w}: 'sin_respaldo' exige 'busquedas' con al menos 3 términos buscados en la transcripción")
    r, e = _rango(bloque, d.get("sin_contenido"), "sin_contenido")
    return err + e + _cobertura(bloque, vistos | r)


def v_refutacion(c, d, doc, k):
    items = {x["id"]: x for x in leer_json(c.lotes / f"refutacion_{doc}_{k}.json")["items"]}
    err, vistos = [], set()
    for n, r in enumerate(d.get("revisiones", [])):
        w = r.get("id") or f"revisiones[{n}]"
        if w not in items or w in vistos:
            err.append(f"{w}: no es de este lote o está repetido")
            continue
        vistos.add(w)
        it = items[w]
        err += _campos(r, ["dictamen", "veredicto_final", "motivo"], w) + _opcion(r, "dictamen", ["confirma", "corrige"], w)
        fin = r.get("veredicto_final")
        if (r.get("dictamen") == "confirma") != (fin == it["veredicto"]):
            err.append(f"{w}: 'confirma' exige veredicto_final={it['veredicto']!r}; 'corrige' exige uno distinto")
        if it["clase"] == "inverso":
            err += _opcion(r, "veredicto_final", CLASES[:4], w)
            if fin == "respaldado":
                err += _evidencias(c, r.get("evidencias"), w, "T")
        else:
            err += _opcion(r, "veredicto_final", VEREDICTOS, w) + _v_juicio(c, r, w, fin, doc, it["requisito"]["tipo"])
            if r.get("dictamen") == "corrige" and fin in ("parcial", "ausente", "contradice"):
                err += _campos(r, ["correccion"], w)
    if f := sorted(set(items) - vistos):
        err.append(f"Sin revisar: {', '.join(f)}")
    return err


def validar_archivo(c, ruta):
    """Errores de un archivo de trabajo, o None si no es un archivo que el harness valide."""
    n = ruta.name
    reglas = [
        (r"requisitos\.json", lambda d: v_requisitos(c, d)),
        (r"extraccion_(B\d+)\.json", lambda d, b: v_extraccion(c, d, b)),
        (r"auditoria_R(\d)\.json", lambda d, r: v_auditoria(c, d, r)),
        (r"trazado_(L\d+)_(\w+)\.json", lambda d, l, x: v_trazado(c, d, l, x)),
        (r"inverso_(\w+)_(B\d+)\.json", lambda d, x, b: v_inverso(c, d, x, b)),
        (r"refutacion_(\w+)_(\d+)\.json", lambda d, x, k: v_refutacion(c, d, x, k)),
        (r"participantes\.json", lambda d: _v_participantes(c, d)),
    ]
    for pat, fn in reglas:
        if m := re.fullmatch(pat, n):
            try:
                d = leer_json(ruta)
            except (ValueError, UnicodeDecodeError) as e:
                return [f"JSON inválido: {e}"]
            if not isinstance(d, dict):
                return ["El archivo debe ser un objeto JSON"]
            try:
                return fn(d, *m.groups())
            except (AttributeError, TypeError) as e:
                return [f"Estructura inesperada ({e}). Revise el formato en la skill del método."]
            except (KeyError, FileNotFoundError) as e:
                return [f"El nombre del archivo no corresponde a una tarea vigente ({e}). Ejecute 'siguiente'."]
    return None


def _v_participantes(c, d):
    falta = [h for h in c.manifiesto["hablantes"] if d.get(h) not in ROLES]
    return [f"Sin rol válido {ROLES}: {', '.join(falta)}"] if falta else []


# ---------- siguiente paso ----------
def _pend(c, ruta, agente, prompt):
    """None si la parte ya existe y es válida; si no, la tarea."""
    err = validar_archivo(c, ruta) if ruta.exists() else []
    if ruta.exists() and not err:
        return None
    p = f"Caso {c.nombre}. {prompt} Escribe el resultado en {rel(ruta)}."
    if err:
        p += " El archivo existe pero no es válido; corrígelo: " + " / ".join(err[:6])
    return dict(agente=agente, prompt=p, salida=rel(ruta))


def _sincronizar_lote(c, archivo, contenido, dependientes):
    """Reescribe un lote solo si cambió, y descarta lo que se calculó con la versión vieja."""
    p = c.lotes / archivo
    if p.exists() and leer_json(p) == contenido:
        return
    escribir_json(p, contenido)
    for pat in dependientes:
        for x in c.partes.glob(pat):
            x.unlink(missing_ok=True)


def _trozos(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def aprobada(c):
    p = c.t / "aprobacion.json"
    return p.exists() and leer_json(p).get("huella") == huella(c.t / "requisitos.json")


def _revisables(c, doc, reqs, traz):
    """Hallazgos más una muestra de control de lo dado por bueno (un falso 'cubierto' es el error más caro)."""
    items, k = [], 0
    for r in reqs:
        t = traz[(r["id"], doc)]
        v = t["veredicto"]
        if v == "cubierto":
            k += 1
        control = v in ("cubierto", "no_aplica") and (r["prioridad"] == "alta" or (v == "cubierto" and k % CFG["control_cada_n_cubiertos"] == 0))
        if v in ("parcial", "ausente", "contradice") or control:
            items.append(dict(id=f"{r['id']}/{doc}", clase="control" if control else "trazado", veredicto=v,
                              requisito={x: r[x] for x in ("id", "enunciado", "tipo", "criterios", "evidencias")},
                              evidencias=t.get("evidencias", [])))
    for e in inversos(c, doc):
        if e["clasificacion"] in ("sin_respaldo", "contradice"):
            items.append(dict(id=f"{doc}/{e['frags'][0]}", clase="inverso", veredicto=e["clasificacion"],
                              frags=e["frags"], resumen=e["resumen"], requisitos=e.get("requisitos", [])))
    return items


def inversos(c, doc):
    return [e for b in c.manifiesto["bloques"][doc] for e in leer_json(c.partes / f"inverso_{doc}_{b}.json").get("elementos", [])]


def trazados(c, lotes):
    return {(r["requisito"], doc): r for l in lotes for doc in c.docs
            for r in leer_json(c.partes / f"trazado_{l}_{doc}.json")["resultados"]}


def siguiente(c):
    """-> dict(fase, tareas, errores, humano)"""
    def paso(fase, tareas=(), errores=(), humano=False, nota="", total=0):
        return dict(fase=fase, total=total, tareas=list(tareas), errores=list(errores), humano=humano, nota=nota)

    if not (c.t / "manifiesto.json").exists():
        return paso("preparar", nota=f"Ejecuta: arnes.py preparar {c.nombre}")
    man, tx = c.manifiesto, rel(c.texto)

    if man["hablantes"] and (e := _v_participantes(c, c.roles())):
        return paso("participantes", errores=e, humano=True,
                    nota=f"Deduce quién es del cliente y quién del equipo. Pregunta solo si hay duda. Escribe "
                         f"{rel(c.t / 'participantes.json')} como {{\"Nombre\": \"cliente|equipo|otro\"}}.")

    ts = [_pend(c, c.partes / f"extraccion_{b}.json", "extractor-requisitos",
                f"Bloque {b}: lee {tx}/bloques/transcripcion_{b}.txt y {rel(c.t)}/participantes.json.")
          for b in man["bloques"]["transcripcion"]]
    if ts := [t for t in ts if t]:
        return paso("extraccion", ts, total=len(man["bloques"]["transcripcion"]))

    pr = c.t / "requisitos.json"
    if not pr.exists():
        return paso("consolidacion", nota=f"Une los candidatos de {rel(c.partes)}/extraccion_*.json en {rel(pr)}.")
    if e := validar_archivo(c, pr):
        return paso("consolidacion", errores=e, nota=f"Corrige {rel(pr)}.")
    d = c.requisitos()
    reqs, resueltos = d["requisitos"], {x.get("id") for x in d.get("auditoria_resuelta", []) if x.get("accion")}

    for r in range(1, CFG["max_rondas_auditoria"] + 1):
        pa = c.partes / f"auditoria_R{r}.json"
        if t := _pend(c, pa, "auditor-cobertura", f"Ronda {r}: contrasta {rel(pr)} con {tx}/transcripcion.txt completo."):
            return paso("auditoria", [t])
        hs = leer_json(pa)["hallazgos"]
        if p := [h["id"] for h in hs if h["id"] not in resueltos]:
            return paso("incorporar_auditoria", errores=[f"Sin resolver: {', '.join(p)}"],
                        nota=f"Lee {rel(pa)}, corrige {rel(pr)} y anota cada id en 'auditoria_resuelta' "
                             "como {\"id\",\"accion\":\"incorporado|corregido|rechazado\",\"motivo\"}.")
        if not hs:
            break

    if CFG["aprobacion_humana"] and not aprobada(c):
        return paso("aprobacion", humano=True,
                    nota=f"La lista está en {rel(c.informe)}/linea-base.html. Resúmela, señala lo dudoso y espera la respuesta. "
                         f"Cuando apruebe: arnes.py aprobar {c.nombre} --por \"Su nombre\"")

    lotes = {}
    for k, g in enumerate(_trozos(reqs, CFG["requisitos_por_lote"]), 1):
        l = f"L{k:02d}"
        lotes[l] = g
        _sincronizar_lote(c, f"requisitos_{l}.json", {"requisitos": [
            {x: r.get(x) for x in ("id", "enunciado", "tipo", "estado", "criterios", "evidencias")} for r in g]},
            [f"trazado_{l}_*.json"])
    for p in c.lotes.glob("requisitos_L*.json"):
        if p.stem.split("_")[1] not in lotes:
            p.unlink()
    ts = [_pend(c, c.partes / f"trazado_{l}_{doc}.json", "trazador",
                f"Lote {l} contra {DOCS[doc]['nombre']}: requisitos en {rel(c.lotes)}/requisitos_{l}.json, "
                f"documento en {tx}/{doc}.txt.") for l in lotes for doc in c.docs]
    ts += [_pend(c, c.partes / f"inverso_{doc}_{b}.json", "trazador-inverso",
                 f"{DOCS[doc]['nombre']}, bloque {b}: lee {tx}/bloques/{doc}_{b}.txt, {rel(pr)} y busca respaldo en "
                 f"{tx}/transcripcion.txt.") for doc in c.docs for b in man["bloques"][doc]]
    tot = len(ts)
    if ts := [t for t in ts if t]:
        return paso("trazado", ts, total=tot)

    om = [f"INV/{e['frags'][0]}" for doc in c.docs for e in inversos(c, doc) if e["clasificacion"] == "omitido_en_linea_base"]
    if p := [i for i in om if i not in resueltos]:
        return paso("retroalimentar", errores=[f"Sin resolver: {', '.join(p)}"],
                    nota=f"El trazado inverso halló pedidos del cliente que faltan en {rel(pr)}. Agrégalos al final con ids nuevos "
                         "(no renumeres) y anota cada id en 'auditoria_resuelta'. La línea base volverá a aprobación.")

    traz, ts = trazados(c, lotes), []
    for doc in c.docs:
        gs = _trozos(_revisables(c, doc, reqs, traz), CFG["hallazgos_por_lote"])
        for k, g in enumerate(gs, 1):
            n = f"refutacion_{doc}_{k:02d}.json"
            _sincronizar_lote(c, n, {"items": g}, [n])
            ts.append(_pend(c, c.partes / n, "refutador",
                            f"Revisa {rel(c.lotes)}/{n} contra {tx}/{doc}.txt y {tx}/transcripcion.txt."))
        for p in c.lotes.glob(f"refutacion_{doc}_*.json"):
            if int(p.stem.split("_")[-1]) > len(gs):
                p.unlink()
                (c.partes / p.name).unlink(missing_ok=True)
    tot = len(ts)
    if ts := [t for t in ts if t]:
        return paso("refutacion", ts, total=tot)

    res = c.t / "resultado.json"
    if not res.exists() or leer_json(res).get("huella") != huella_trabajo(c) or not (c.informe / "informe.html").exists():
        return paso("informe", nota=f"Ejecuta: arnes.py informe {c.nombre}")
    return paso("terminado", nota=f"Informe en {rel(c.informe)}/informe.html")


def huella_trabajo(c):
    return huella(c.t / "manifiesto.json", c.t / "requisitos.json", *sorted(c.partes.glob("*.json")))


# ---------- resultado ----------
def severidad(prioridad, v):
    if v in ("ausente", "contradice"):
        return {"alta": "crítica", "media": "alta", "baja": "media"}[prioridad]
    return {"alta": "alta", "media": "media", "baja": "baja"}[prioridad]


def consolidar(c):
    d = c.requisitos()
    reqs = d["requisitos"]
    lotes = [f"L{k:02d}" for k in range(1, len(_trozos(reqs, CFG["requisitos_por_lote"])) + 1)]
    traz = trazados(c, lotes)
    rev = {r["id"]: r for doc in c.docs for p in c.lotes.glob(f"refutacion_{doc}_*.json")
           for r in leer_json(c.partes / p.name)["revisiones"]}
    matriz, hallazgos = [], []
    for r in reqs:
        celdas = {}
        for doc in c.docs:
            t, x = traz[(r["id"], doc)], rev.get(f"{r['id']}/{doc}")
            cambio = bool(x and x["dictamen"] == "corrige")
            f = x if cambio else t
            v = x["veredicto_final"] if cambio else t["veredicto"]
            celdas[doc] = dict(veredicto=v, evidencias=f.get("evidencias", []), correccion=f.get("correccion", ""),
                               explicacion=x["motivo"] if cambio else t["explicacion"],
                               revisado=bool(x), antes=t["veredicto"] if cambio else None)
            if v in ("parcial", "ausente", "contradice"):
                hallazgos.append(dict(clase="requisito", requisito=r["id"], documento=doc, severidad=severidad(r["prioridad"], v), **celdas[doc]))
        vs = [x["veredicto"] for x in celdas.values()]
        ap = [v for v in vs if v != "no_aplica"]
        glob = ("contradicho" if "contradice" in vs else "por_confirmar" if not ap and r["estado"] == "ambiguo" else "ausente" if not ap or set(ap) == {"ausente"}
                else "cubierto" if set(ap) == {"cubierto"} else "parcial")
        if not ap and r["estado"] == "confirmado":   # nadie se hizo cargo: "no aplica" en todos los documentos
            hallazgos.append(dict(clase="huerfano", requisito=r["id"], documento=None, severidad=severidad(r["prioridad"], "ausente"),
                                  veredicto="ausente", evidencias=[], explicacion="Todos los documentos lo tratan como 'no aplica'.",
                                  correccion="Definir en qué documento debe quedar especificado.", revisado=False, antes=None))
        matriz.append(dict(r, celdas=celdas, global_=glob))
    extras = []
    for doc in c.docs:
        for e in inversos(c, doc):
            if e["clasificacion"] in ("sin_respaldo", "contradice"):
                x = rev[f"{doc}/{e['frags'][0]}"]
                if x["veredicto_final"] in ("sin_respaldo", "contradice"):
                    extras.append(dict(documento=doc, frags=e["frags"], resumen=e["resumen"], veredicto=x["veredicto_final"],
                                       requisitos=e.get("requisitos", []), motivo=x["motivo"]))
    orden = ["crítica", "alta", "media", "baja"]
    hallazgos.sort(key=lambda h: (orden.index(h["severidad"]), h["requisito"]))
    graves = sum(h["severidad"] in orden[:2] for h in hallazgos)
    dictamen = "No cumple" if graves else "Cumple con observaciones" if hallazgos or extras else "Cumple"
    ult = CFG["max_rondas_auditoria"]
    limites = list(c.manifiesto["avisos"])
    pu = c.partes / f"auditoria_R{ult}.json"
    if pu.exists() and leer_json(pu)["hallazgos"]:
        limites.append(f"La auditoría de la línea base llegó al máximo de {ult} rondas y la última aún encontró omisiones; podría faltar algún requisito.")
    if not aprobada(c):
        limites.append("La línea base de requisitos no tuvo aprobación humana.")
    if not c.manifiesto["hablantes"]:
        limites.append("Sin hablantes identificados: no se comprobó que cada requisito venga del cliente.")
    if f := [DOCS[x]["nombre"] for x in DOCS if x not in c.docs]:
        limites.append("Documentos no entregados: " + ", ".join(f) + ".")
    previo = None
    vs = [p for p in sorted((c.t / "historial").glob("v*/resultado.json"))]
    if vs:
        ant = {(m["id"], doc): x["veredicto"] for m in leer_json(vs[-1])["matriz"] for doc, x in m["celdas"].items()}
        act = {(m["id"], doc): x["veredicto"] for m in matriz for doc, x in m["celdas"].items()}
        mal = ("parcial", "ausente", "contradice")
        previo = dict(resueltos=[list(k) for k, v in ant.items() if v in mal and act.get(k) in ("cubierto", "no_aplica")],
                      persisten=[list(k) for k, v in ant.items() if v in mal and act.get(k) in mal],
                      nuevos=[list(k) for k, v in act.items() if v in mal and ant.get(k) not in mal])
    return dict(caso=c.nombre, fecha=time.strftime("%Y-%m-%d %H:%M"), huella=huella_trabajo(c), dictamen=dictamen,
                matriz=matriz, hallazgos=hallazgos, extras=extras, limites=limites, comparacion=previo,
                aprobacion=leer_json(c.t / "aprobacion.json") if aprobada(c) else None,
                descartados=d.get("descartados", []))
