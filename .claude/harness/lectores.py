"""Convierte archivos de entrada en texto. Solo biblioteca estándar (PDF: pypdf o pdftotext)."""
import csv, io, re, shutil, subprocess, zipfile
import xml.etree.ElementTree as ET
from html import unescape

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
SOPORTADOS = {".docx", ".xlsx", ".csv", ".pdf", ".md", ".txt", ".vtt", ".srt"}


class ErrorEntrada(Exception):
    pass


def texto_plano(ruta):
    datos = ruta.read_bytes()
    if datos[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return datos.decode("utf-16")
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return datos.decode(cod)
        except UnicodeDecodeError:
            pass
    return datos.decode("latin-1")


# ---------- Word ----------
def _texto_p(nodo):
    out = []
    for h in nodo:
        if h.tag == FALLBACK:
            continue
        if h.tag == W + "t":
            out.append(h.text or "")
        elif h.tag in (W + "br", W + "cr"):
            out.append("\n")
        elif h.tag == W + "tab":
            out.append(" ")
        else:
            out.append(_texto_p(h))
    return "".join(out)


def _nivel(p):
    est = p.find(f"{W}pPr/{W}pStyle")
    if est is not None:
        # Word en español guarda el estilo como "Ttulo1"
        m = re.match(r"(?:heading|t[ií]?tulo)\s*(\d)?", est.get(W + "val", ""), re.I)
        if m:
            return int(m.group(1) or 1)
    return 0


def _bloques_docx(nodo):
    for h in nodo:
        if h.tag == W + "p":
            t = _texto_p(h).strip()
            if t:
                yield _nivel(h), t
        elif h.tag == W + "tbl":
            for fila in h.iter(W + "tr"):
                celdas = [" ".join(_texto_p(c).split()) for c in fila.findall(W + "tc")]
                if any(celdas):
                    yield 0, " | ".join(celdas)
        elif h.tag in (W + "sdt", W + "sdtContent"):
            yield from _bloques_docx(h)


def leer_docx(ruta):
    with zipfile.ZipFile(ruta) as z:
        cuerpo = ET.fromstring(z.read("word/document.xml")).find(W + "body")
        imagenes = sum(1 for n in z.namelist() if n.startswith("word/media/"))
        comentarios = "word/comments.xml" in z.namelist()
    avisos = []
    if imagenes:
        avisos.append(f"{ruta.name}: {imagenes} imagen(es) sin analizar (diagramas, capturas). Revisión manual.")
    if comentarios:
        avisos.append(f"{ruta.name}: tiene comentarios de Word que no se analizan.")
    return list(_bloques_docx(cuerpo)), avisos


# ---------- Excel / CSV ----------
def _tabla(filas):
    filas = [f for f in filas if any(c.strip() for c in f)]
    if not filas:
        return
    cab = filas[0]
    if len(filas) == 1:
        yield 0, " | ".join(c for c in cab if c)
    for f in filas[1:]:
        partes = []
        for i, c in enumerate(f):
            c = " ".join(c.split())
            if c:
                nombre = cab[i].strip() if i < len(cab) else ""
                partes.append(f"{nombre}: {c}" if nombre else c)
        yield 0, " | ".join(partes)


def _col(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(ch) - 64
    return n - 1


def leer_xlsx(ruta):
    out = []
    with zipfile.ZipFile(ruta) as z:
        comp = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(S + "si"):
                comp.append("".join(t.text or "" for t in si.iter(S + "t")))
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        for hoja in ET.fromstring(z.read("xl/workbook.xml")).iter(S + "sheet"):
            destino = rels[hoja.get(R + "id")].lstrip("/")
            destino = destino if destino.startswith("xl/") else "xl/" + destino
            if "worksheets" not in destino:
                continue
            filas = []
            for row in ET.fromstring(z.read(destino)).iter(S + "row"):
                f = []
                for pos, c in enumerate(row.findall(S + "c")):
                    i = _col(c.get("r")) if c.get("r") else pos
                    f += [""] * (i + 1 - len(f))
                    v = c.find(S + "v")
                    if c.get("t") == "s" and v is not None:
                        f[i] = comp[int(v.text)]
                    elif c.get("t") == "inlineStr":
                        f[i] = "".join(t.text or "" for t in c.iter(S + "t"))
                    elif v is not None:
                        f[i] = v.text or ""
                filas.append(f)
            out.append((1, f"Hoja {hoja.get('name')}"))
            out += _tabla(filas)
    return out, []


def leer_csv(ruta):
    t = texto_plano(ruta)
    try:
        dial = csv.Sniffer().sniff(t[:4000], delimiters=",;\t|")
    except csv.Error:
        dial = csv.excel
    return list(_tabla(list(csv.reader(io.StringIO(t), dial)))), []


# ---------- PDF / texto ----------
def texto_pdf(ruta):
    try:
        from pypdf import PdfReader
        t = "\n\n".join((p.extract_text() or "") for p in PdfReader(str(ruta)).pages)
    except ImportError:
        if not shutil.which("pdftotext"):
            raise ErrorEntrada(f"{ruta.name}: para leer PDF instala pypdf (pip install pypdf) o guárdalo como .docx.")
        t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(ruta), "-"],
                           capture_output=True, check=True).stdout.decode("utf-8", "replace")
    if len(t.split()) < 20:
        raise ErrorEntrada(f"{ruta.name}: el PDF casi no tiene texto (¿escaneado?). Pásale OCR o entrega el .docx.")
    return t


def _parrafos(t):
    for p in re.split(r"\n\s*\n", t):
        buf = []
        for linea in p.splitlines():
            linea = linea.strip()
            if not linea:
                continue
            m = re.match(r"(#{1,6})\s+(.*)", linea)
            if m or re.match(r"([-*•|]|\d+[.)])\s*", linea):
                if buf:
                    yield 0, " ".join(buf)
                    buf = []
                yield (len(m.group(1)), m.group(2)) if m else (0, linea)
            else:
                buf.append(linea)
        if buf:
            yield 0, " ".join(buf)


def leer_documento(ruta):
    """-> ([(nivel_titulo, texto)], avisos)"""
    ext = ruta.suffix.lower()
    if ext == ".docx":
        return leer_docx(ruta)
    if ext == ".xlsx":
        return leer_xlsx(ruta)
    if ext == ".csv":
        return leer_csv(ruta)
    if ext == ".pdf":
        return (list(_parrafos(texto_pdf(ruta))),
                [f"{ruta.name}: es PDF; diagramas e imágenes no se analizan."])
    return list(_parrafos(texto_plano(ruta))), []


# ---------- Transcripción ----------
TS = r"\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?"
NOMBRE = r"[^\W\d_][\w.'’()\- ]{1,50}?"


def _corto(ts):
    return re.split(r"[.,]", ts)[0]


def _subtitulos(t):
    out = []
    for cue in re.split(r"\r?\n\s*\r?\n", t):
        lineas = cue.strip().splitlines()
        i = next((k for k, l in enumerate(lineas) if "-->" in l), None)
        if i is None:
            continue
        ts = _corto(lineas[i].split("-->")[0].strip())
        cuerpo = "\n".join(lineas[i + 1:])
        voces = re.findall(r"<v(?:\.[^ >]*)?\s+([^>]+)>(.*?)(?=</v>|<v[ .]|\Z)", cuerpo, re.S)
        if voces:
            pares = voces
        else:
            m = re.match(rf"({NOMBRE}):\s+(.*)", cuerpo, re.S)
            pares = [m.groups()] if m else [(None, cuerpo)]
        for nom, tx in pares:
            tx = " ".join(unescape(re.sub(r"<[^>]+>", "", tx)).split())
            if tx:
                out.append([nom and nom.strip(), ts, tx])
    return out


def _dialogo(t):
    lineas = [l.strip() for l in t.splitlines() if l.strip()]
    cuenta = {}
    for l in lineas:
        m = re.match(rf"({NOMBRE}):\s+\S", l)
        if m and len(m.group(1).split()) <= 5:
            cuenta[m.group(1)] = cuenta.get(m.group(1), 0) + 1
    out, actual = [], None

    def abrir(nom, ts, tx):
        nonlocal actual
        actual = [nom.strip() if nom else None, _corto(ts) if ts else None, tx.strip()]
        out.append(actual)

    for l in lineas:
        if m := re.fullmatch(rf"[\[(]?({TS})[\])]?\s*[-–]?\s*({NOMBRE}):\s*(.*)", l):
            abrir(m[2], m[1], m[3])
        elif m := re.fullmatch(rf"({NOMBRE})\s*[\[(]?({TS})[\])]?\s*:?\s*", l):
            abrir(m[1], m[2], "")
        elif m := re.fullmatch(rf"({NOMBRE})\s*[\[(]({TS})[\])]\s*:?\s*(.+)", l):
            abrir(m[1], m[2], m[3])
        elif (m := re.fullmatch(rf"({NOMBRE}):\s+(.+)", l)) and cuenta.get(m[1], 0) >= 2:
            abrir(m[1], None, m[2])
        elif m := re.fullmatch(rf"[\[(]?({TS})[\])]?", l):
            abrir(None, m[1], "")
        elif actual is None or (actual[0] is None and actual[2]):
            abrir(None, None, l)
        else:
            actual[2] = (actual[2] + " " + l).strip()
    return [x for x in out if x[2]]


def leer_transcripcion(ruta):
    """-> ([[hablante|None, marca|None, texto]], avisos)"""
    ext, avisos = ruta.suffix.lower(), []
    if ext == ".docx":
        bl, avisos = leer_docx(ruta)
        t = "\n".join(x for _, x in bl)
    elif ext == ".pdf":
        t = texto_pdf(ruta)
    else:
        t = texto_plano(ruta)
    segs = _subtitulos(t) if "-->" in t else _dialogo(t)
    unidos = []
    for h, ts, tx in segs:
        if unidos and h and unidos[-1][0] == h and len(unidos[-1][2].split()) < 45:
            unidos[-1][2] += " " + tx
        else:
            unidos.append([h, ts, tx])
    if not unidos:
        raise ErrorEntrada(f"{ruta.name}: no se encontró texto de transcripción.")
    if not any(h for h, _, _ in unidos):
        avisos.append(f"{ruta.name}: no se detectaron hablantes; no se puede distinguir cliente de equipo.")
    return unidos, avisos
