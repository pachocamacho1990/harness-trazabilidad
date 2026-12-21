#!/usr/bin/env python3
"""CLI del harness de trazabilidad. Uso: arnes.py <comando> <caso>"""
import argparse, shutil, sys, time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding="utf-8")
import nucleo as n
import reporte
import tablero


def desplegar(c, p=None, abrir=False):
    """Actualiza el tablero. Un fallo aquí nunca debe frenar la verificación."""
    try:
        r = tablero.escribir(c, p)
        if r and abrir:
            print(("Tablero abierto en el navegador: " if tablero.abrir(r) else "Tablero (pide a la persona que lo abra): ") + n.rel(r))
    except Exception as e:
        print(f"AVISO: no se pudo actualizar el tablero ({e}).")


def emitir(c):
    r = n.consolidar(c)
    reporte.linea_base(c)
    reporte.informe(c, r)
    n.escribir_json(c.t / "resultado.json", r)
    print(f"{r['dictamen']}. {len(r['hallazgos'])} brechas, {len(r['extras'])} contenidos no pedidos.")
    for k in r["hallazgos"]:
        print(f"  [{k['severidad']}] {k['requisito']} {k['veredicto']} en {k['documento'] or 'todos'}")
    print(f"Informe: {n.rel(c.informe)}/informe.html · Matriz: {n.rel(c.informe)}/matriz.csv")
    desplegar(c, abrir=True)


def mostrar(c, abrir=False):
    p = n.siguiente(c)
    if p["fase"] == "informe":   # no requiere criterio: se emite sin esperar otra orden
        print("Todas las tareas están completas. Emitiendo el informe.")
        emitir(c)
        p = n.siguiente(c)
    else:
        desplegar(c, p, abrir)
    print(f"FASE: {p['fase']}" + ("  (puede requerir a la persona)" if p["humano"] else ""))
    if p["fase"] == "aprobacion":
        tablero.abrir(reporte.linea_base(c))
    if p["nota"]:
        print(p["nota"])
    for e in p["errores"][:25]:
        print("  - " + e)
    if p["tareas"]:
        print(f"{len(p['tareas'])} tarea(s). Lanza hasta {n.CFG['max_agentes_en_paralelo']} subagentes en paralelo, cada uno con su prompt exacto:")
        for t in p["tareas"]:
            print(f"\n@{t['agente']}\n{t['prompt']}")
    return p


def evaluar(c):
    """Compara el resultado con un archivo de defectos conocidos."""
    r, esp = n.leer_json(c.t / "resultado.json"), n.leer_json(c.dir / "esperado.json")
    ubicar = lambda txt, pref: {i for i, f in c.frag.items() if i.startswith(pref) and n.normal(txt) in n.normal(f["texto"])}
    ok = 0
    for e in esp["requisitos"]:
        ids = ubicar(e["cita"], "T-")
        cand = [m for m in r["matriz"] if ids & {x["frag"] for x in m["evidencias"]}]
        visto = sorted({m["celdas"][e["documento"]]["veredicto"] for m in cand})
        bien = bool(set(visto) & set(e["acepta"])) and not (e.get("trampa") and set(visto) - set(e["acepta"]))
        ok += bien
        print(f"{'OK   ' if bien else 'FALLA'} {e['nombre']} [{e['documento']}] esperado {e['acepta']}, obtuvo {visto or 'sin requisito'}")
    for e in esp["extras"]:
        ids = ubicar(e["cita"], n.DOCS[e["documento"]]["prefijo"])
        bien = any(ids & set(x["frags"]) for x in r["extras"])
        ok += bien
        print(f"{'OK   ' if bien else 'FALLA'} {e['nombre']} [{e['documento']}] contenido no pedido")
    total = len(esp["requisitos"]) + len(esp["extras"])
    print(f"\n{ok} de {total} casos conocidos detectados correctamente.")
    return 0 if ok == total else 1


def mirar(carpeta):
    """Lista los archivos de una carpeta con el comienzo de su texto, para poder clasificarlos."""
    d = Path(carpeta).expanduser()
    if not d.is_dir():
        raise n.ErrorEntrada(f"No existe la carpeta {d}")
    fs = [f for f in sorted(d.rglob("*")) if f.is_file()
          and not any(x.startswith((".", "~$")) for x in f.relative_to(d).parts)]
    print(f"{len(fs)} archivo(s) en {d}" + (". Se muestran los primeros 40." if len(fs) > 40 else ""))
    for f in fs[:40]:
        print(f"\n== {f}")
        if f.suffix.lower() not in n.lectores.SOPORTADOS:
            print("   formato no soportado")
            continue
        try:
            t = (n.lectores.texto_plano(f) if f.suffix.lower() in (".vtt", ".srt")
                 else " / ".join(x for _, x in n.lectores.leer_documento(f)[0]))
            t = " ".join(t.split())
            print(f"   {len(t.split())} palabras. Comienza: {t[:350]}")
        except Exception as e:
            print(f"   no se pudo leer: {e}")


def agregar(c, tipo, archivos, reemplazar, viejos=()):
    """Copia archivos a la entrada del caso. Nunca mueve ni modifica los originales."""
    if tipo not in ("transcripcion", *n.DOCS):
        raise n.ErrorEntrada(f"Tipo '{tipo}' desconocido. Usa: transcripcion, {', '.join(n.DOCS)}")
    if not archivos:
        raise n.ErrorEntrada("Indica al menos un archivo.")
    n.nuevo(c.nombre)
    fs = [Path(a).expanduser() for a in archivos]
    for f in fs:
        if not f.is_file():
            raise n.ErrorEntrada(f"No existe el archivo {f}")
        if f.suffix.lower() not in n.lectores.SOPORTADOS:
            raise n.ErrorEntrada(f"{f.name}: formato no soportado. Usa {', '.join(sorted(n.lectores.SOPORTADOS))}.")
        if (c.entrada / tipo / f.name).exists() and not reemplazar:
            raise n.ErrorEntrada(f"{f.name} ya está en el caso. Para cambiarlo por la versión nueva agrega --reemplazar.")
    if len({f.name for f in fs}) < len(fs):
        raise n.ErrorEntrada("Hay dos archivos con el mismo nombre; renombra uno.")
    destino = c.entrada / tipo
    for v in viejos:
        if not (destino / v).is_file():
            raise n.ErrorEntrada(f"'{v}' no está en {tipo}/ de este caso.")
    guardar = c.dir / "versiones" / time.strftime("%Y%m%d-%H%M%S") / tipo
    for v in sorted({*viejos, *(f.name for f in fs if (destino / f.name).exists())}):
        guardar.mkdir(parents=True, exist_ok=True)
        shutil.move(str(destino / v), str(guardar / v))
        print(f"Versión anterior guardada: {n.rel(guardar / v)}")
    for f in fs:
        shutil.copy2(f, c.entrada / tipo / f.name)
        print(f"Copiado: {n.rel(c.entrada / tipo / f.name)}")
    otros = sorted({f.name for f in (c.entrada / tipo).iterdir() if f.is_file()} - {f.name for f in fs})
    if otros:
        print(f"AVISO: también se analizarán, por estar ya en {tipo}/: {', '.join(otros)}. Si alguno es una versión vieja, repite con --reemplazar --sustituye \"nombre\".")


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("comando", choices=["nuevo", "preparar", "siguiente", "validar", "linea-base", "aprobar", "informe", "evaluar", "casos", "mirar", "agregar", "tablero"])
    a.add_argument("caso", nargs="?", help="nombre del caso; en 'mirar', la carpeta")
    a.add_argument("resto", nargs="*", help="en 'agregar': tipo y archivos")
    a.add_argument("--reemplazar", action="store_true")
    a.add_argument("--sustituye", nargs="+", default=[], metavar="ARCHIVO", help="versiones viejas que dejan de usarse")
    a.add_argument("--por")
    x = a.parse_args()
    if x.comando == "casos":
        for d in sorted(p for p in n.CASOS.glob("*") if (p / "entrada").is_dir()):
            print(f"{d.name}: {n.siguiente(n.Caso(d.name))['fase']}")
        return 0
    if not x.caso:
        a.error("falta el nombre del caso o la carpeta")
    if x.comando == "mirar":
        mirar(x.caso)
        return 0
    c = n.Caso(x.caso)
    if x.comando == "agregar":
        agregar(c, x.resto[0] if x.resto else "", x.resto[1:], x.reemplazar, x.sustituye)
        return 0
    if x.comando == "nuevo":
        n.nuevo(x.caso)
        print(f"Creado casos/{x.caso}/entrada/. Coloca los archivos en: transcripcion/, " + ", ".join(f"{d}/" for d in n.DOCS))
        return 0
    if x.comando == "preparar":
        c, cambio = n.preparar(x.caso)
        m = c.manifiesto
        print(f"Cambio detectado: {cambio}")
        for g, w in m["palabras"].items():
            print(f"  {g}: {w} palabras, {len(m['bloques'][g])} bloque(s), archivos: {', '.join(m['archivos'][g])}")
        print(f"  Hablantes: {', '.join(m['hablantes']) or 'no detectados'}")
        for v in m["avisos"]:
            print("  AVISO: " + v)
        marca = n.SESIONES / "ultima"
        if not marca.exists() or time.time() - marca.stat().st_mtime > 300:
            print("  AVISO: los hooks no están activos. Ejecuta tú configurar.py desde la raíz y repite este comando. "
                  "Si el aviso sigue, pide a la persona cerrar Claude Code, volver a abrirlo aquí y confiar en la carpeta.")
        print()
        mostrar(c, abrir=True)
        return 0
    if not (c.t / "manifiesto.json").exists():
        raise n.ErrorEntrada(f"Primero ejecuta: arnes.py preparar {x.caso}")
    if x.comando == "siguiente":
        mostrar(c)
    elif x.comando == "tablero":
        desplegar(c, abrir=True)
    elif x.comando == "validar":
        mal = 0
        for p in [c.t / "participantes.json", c.t / "requisitos.json", *sorted(c.partes.glob("*.json"))]:
            if p.exists() and (e := n.validar_archivo(c, p)):
                mal += 1
                print(f"{p.name}:\n  - " + "\n  - ".join(e))
        print("Todo válido." if not mal else f"{mal} archivo(s) con errores.")
        return 1 if mal else 0
    elif x.comando == "linea-base":
        print(n.rel(reporte.linea_base(c)))
    elif x.comando == "aprobar":
        if not x.por:
            a.error('indica quién aprueba: --por "Nombre"')
        if (f := n.siguiente(c)["fase"]) != "aprobacion":
            raise n.ErrorEntrada(f"No corresponde aprobar ahora; la fase es '{f}'.")
        n.escribir_json(c.t / "aprobacion.json", dict(por=x.por, fecha=time.strftime("%Y-%m-%d %H:%M"), huella=n.huella(c.t / "requisitos.json")))
        mostrar(c)
    elif x.comando == "informe":
        if (f := n.siguiente(c)["fase"]) not in ("informe", "terminado"):
            raise n.ErrorEntrada(f"Aún no se puede emitir el informe; la fase es '{f}'.")
        emitir(c)
    elif x.comando == "evaluar":
        return evaluar(c)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except n.ErrorEntrada as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
