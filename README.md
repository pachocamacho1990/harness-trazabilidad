# Harness de trazabilidad de requisitos

Este harness responde una pregunta: **¿los documentos que escribió el equipo cumplen lo que el cliente pidió en la reunión?**

Le entregas la transcripción de la reunión y los documentos del equipo. Claude Code los compara y produce un informe con lo que falta, lo que contradice al cliente y lo que nadie pidió. Cada hallazgo muestra la frase de la reunión junto a la del documento.

No necesitas saber programar. Claude te guía durante todo el proceso.

## Qué necesitas

- **Claude Code** instalado y con la sesión iniciada.
- **Python 3.9 o superior.** Para comprobarlo, escribe `python --version` en una terminal (en Mac, `python3 --version`).
- **Una carpeta con tus documentos**, donde esté al menos:
  - la transcripción de la reunión, idealmente con el nombre de quien habla;
  - uno de estos documentos: análisis funcional, historias de usuario o análisis técnico.

Los archivos pueden estar mezclados y tener cualquier nombre. Formatos: Word (`.docx`), Excel (`.xlsx`), `.csv`, `.pdf`, `.txt`, `.md` y, para transcripciones, también `.vtt` y `.srt`. Un `.doc` antiguo hay que guardarlo como `.docx`.

> **Antes de usar información de un cliente:** el contenido se envía al modelo que usa Claude Code. Confirma que tu contrato y las políticas de tu empresa lo permiten.

## Primera vez: paso a paso

**1. Descarga el harness.** En [la página del repositorio](https://github.com/pachocamacho1990/harness-trazabilidad), pulsa *Code → Download ZIP* y descomprímelo en una ubicación fija, por ejemplo `Documentos/harness-trazabilidad`. Si usas Git, también puedes clonarlo:

```
git clone https://github.com/pachocamacho1990/harness-trazabilidad.git
```

La carpeta contiene una carpeta `.claude` que puede aparecer oculta. No la borres ni la muevas.

**2. Copia tus documentos en la carpeta `documentos/`.** Da igual si están mezclados. Si son varios proyectos, usa una subcarpeta por proyecto.

**3. Abre Claude Code en la carpeta del harness.** En una terminal, entra a la carpeta y escribe `claude`:

```
cd ruta/a/harness-trazabilidad
claude
```

Si no sabes la ruta, escribe `cd ` (con un espacio) y arrastra la carpeta a la terminal. Si Claude Code pregunta si confías en la carpeta, acepta. Sin eso, los controles del harness no se activan.

**4. Escribe con tus palabras.** Basta un "hola". Claude configura lo que falte en tu computador, encuentra tus documentos, los clasifica y empieza. Si la carpeta `documentos/` está vacía, te guía. La primera vez puede pedirte permiso para ejecutar la configuración: acéptalo.

No hay comandos que aprender. Por ejemplo, puedes decir:

- "Quiero practicar primero": usa un caso ficticio con errores puestos a propósito.
- "Mis documentos están en Descargas/proyecto-x".
- "Ya copié la versión corregida del análisis funcional".
- "Sigue donde quedamos" o "¿cómo va?".
- "Abre el tablero".

## Qué verás

**El tablero se abre solo en tu navegador** y se actualiza cada pocos segundos: en qué paso va, qué tareas terminaron y los resultados a medida que aparecen. Cuando termina, la misma página se convierte en el dashboard del análisis, con la matriz, los filtros y la evidencia de cada hallazgo.

**Claude trabaja solo y se detiene en un momento fijo: cuando debes revisar la lista de requisitos.** Se abre en el navegador y el tablero te avisa. Mira si falta algo, si algo no se acordó y si la prioridad es correcta. Todo lo demás se compara contra esa lista, así que es la revisión más importante. Para continuar, responde en Claude Code y confirma el registro de tu aprobación.

También te preguntará si tiene una duda que cambie el resultado, por ejemplo dos versiones de un documento o una persona que no sabe si es del cliente.

Si cierras y vuelves otro día, abre Claude Code en la misma carpeta, saluda y Claude retoma donde quedó.

## Qué recibes

Todo queda en `casos/nombre-del-caso/informe/`:

| Archivo | Contenido |
|---|---|
| `tablero.html` | Avance en vivo y, al terminar, dashboard interactivo del análisis |
| `informe.html` | Documento para compartir o imprimir a PDF: dictamen, matriz, qué corregir y preguntas para el cliente |
| `matriz.csv` | La matriz completa, para abrir en Excel |
| `linea-base.html` | La lista de requisitos que aprobaste |

Cómo leer la matriz:

| Resultado | Significado |
|---|---|
| ✓ Cubierto | El documento cumple todo lo pedido |
| ◐ Parcial | Cumple una parte o no lo detalla lo suficiente |
| ○ Ausente | No aparece |
| ✕ Contradice | Dice algo distinto a lo que el cliente decidió |
| – No aplica | Ese documento no tiene por qué recogerlo |

También puedes preguntarle a Claude: "explícame el hallazgo REQ-004".

## Cuando el equipo corrija un documento

Copia la versión nueva en `documentos/` y díselo a Claude, o simplemente salúdalo si acabas de abrirlo. Claude la detecta, sustituye la anterior (que queda guardada en `versiones/`) y rehace solo lo afectado. El dashboard muestra cuántas brechas se resolvieron, persisten o son nuevas.

---

## Guía para Claude Code

*Esta sección son instrucciones para Claude cuando acompaña a una persona. Los comandos `arnes.py` se ejecutan desde la raíz con `python3 .claude/harness/arnes.py`, usando el nombre de Python que aparece al iniciar la sesión.*

Supón que la persona conoce su proyecto, pero no el harness ni la terminal. Ejecuta tú todos los comandos y avanza sin pedir permiso entre pasos. Habla en lenguaje cotidiano, sin mencionar JSON, fases ni nombres de agentes.

**Paso 1. Ubicar.** Explica en dos frases qué hace el harness y qué recibirá. Ofrece dos caminos: que copie sus archivos en `documentos/` (o te diga la ruta donde ya están) o practicar con el demo. Para el demo, usa la skill `verificar` con el caso `demo`.

**Paso 2. Mirar.** Ejecuta `arnes.py mirar "<carpeta>"`. Muestra cada archivo y cómo comienza, también en Word y Excel. Si hay subcarpetas por proyecto, trata cada una como un caso, de a uno.

**Paso 3. Clasificar.**

| Tipo | Cómo reconocerlo |
|---|---|
| `transcripcion` | Diálogo con hablantes o marcas de tiempo. Un acta o resumen **no** es una transcripción: adviértelo, porque ya perdió detalles. |
| `funcional` | Qué debe hacer el sistema: procesos, reglas de negocio, alcance |
| `historias` | "Como… quiero… para…", criterios de aceptación |
| `tecnico` | Cómo se construye: arquitectura, datos, integraciones, servicios |

Si la clasificación es clara, muestra una tabla corta y continúa. Pregunta solo en estos casos:
- Hay dos versiones del mismo documento y no es evidente cuál es la vigente.
- Los archivos parecen de clientes o proyectos distintos.
- Hay varias reuniones y sus nombres no ordenan por fecha. La última decisión manda, así que deben ordenar cronológicamente (`2026-03-02 kickoff.vtt`).

Si un archivo mezcla tipos, clasifícalo por su contenido principal. Si no corresponde a ninguno, déjalo fuera. En ambos casos, dilo.

Si falta la transcripción, detente y pídela: sin ella no hay contra qué comparar. Si falta algún documento del equipo, sigue con los que haya; el informe lo indicará.

**Paso 4. Crear el caso.** Elige un nombre corto, sin espacios (`cliente-proyecto`), y ejecuta uno por tipo:

```
arnes.py agregar <caso> <tipo> "<archivo>" "<otro archivo>"
```

Crea las carpetas y copia los archivos sin tocar los originales.

**Paso 5. Verificar.** Usa la skill `verificar` con el caso. Avisa que el tablero se abrirá en el navegador y que harás una pausa para que revise los requisitos.

**Paso 6. Acompañar la aprobación.** La lista se abre sola. Resume cuántos requisitos hay y señala primero los ambiguos y las interpretaciones discutibles. No sugieras aprobar sin leer. Cuando apruebe, registra la aprobación y sigue hasta el final.

**Paso 7. Entregar.** El dashboard se abre solo. Da el dictamen en una frase, las brechas críticas y altas, y las preguntas para el cliente. Menciona los límites que declare el informe. Ofrece un siguiente paso concreto, como redactar el correo con las preguntas.

**Si aparece una versión nueva** de un documento ya analizado: `arnes.py agregar <caso> <tipo> "<archivo>" --reemplazar`. Si cambió el nombre, añade `--sustituye "<nombre viejo>"`. Luego usa la skill `verificar`.

---

## Si algo falla

| Qué ves | Qué hacer |
|---|---|
| Falta Python | Claude te propone cómo instalarlo. Si lo haces tú, descárgalo de python.org y, en Windows, marca "Add to PATH". Después cierra la terminal y vuelve a abrirla. |
| Claude no sabe qué es el harness | Claude Code se abrió en otra carpeta. Ciérralo y ábrelo en la del harness. |
| El tablero no se abre | Abre `casos/nombre-del-caso/informe/tablero.html` con doble clic. |
| El tablero dice que no hay avances | Claude Code se cerró o espera una respuesta tuya. Vuelve a esa ventana. |
| "Los hooks no están activos" | Claude lo corrige solo. Si insiste, cierra Claude Code, ábrelo de nuevo y acepta confiar en la carpeta. |
| El PDF casi no tiene texto | Está escaneado. Consigue el Word o pásale reconocimiento de texto. |
| Falta el lector de PDF | Claude te propone instalarlo: acepta, o guarda el documento como `.docx`. |
| No se detectaron hablantes | Descarga la transcripción con nombres. Sin ellos no se distingue lo que pidió el cliente de lo que propuso el equipo. |
| "Verificación detenida… sin avance" | Dile a Claude que continúe. Si se repite, pídele que explique qué lo bloquea. |

## Límites

- No interpreta diagramas ni imágenes. El informe avisa cuando un Word los trae, y en PDF lo advierte siempre.
- Comprueba que cada cita existe, no que esté bien interpretada. Un analista debe revisar el informe antes de decidir.
- En esta carpeta están bloqueados la búsqueda web y los conectores externos.
- Los bloqueos evitan errores del agente. No son una barrera de seguridad frente a una persona con acceso a la carpeta.

## Para quien lo administra

```mermaid
flowchart TD
  A[Transcripción] --> B[Extraer requisitos por bloques]
  B --> C[Consolidar lista de requisitos]
  C --> D{Auditar: ¿falta algo?}
  D -- sí, hasta 3 rondas --> C
  D -- no --> E[Aprobación de una persona]
  E --> F[Requisito → documento]
  E --> G[Documento → requisito]
  G -- pedido omitido --> C
  F --> H[Refutar hallazgos]
  G --> H
  H --> I[Informe]
```

| Pieza | Función |
|---|---|
| Skills `empezar` y `verificar` | Guían a la persona y conducen el ciclo |
| Skills `metodo-*` | Criterios de extracción, trazado y refutación. Aquí se adapta el método a cada organización. |
| 5 subagentes | Extraen, auditan, trazan en ambos sentidos y refutan, cada uno sin ver lo que no debe |
| 4 hooks | Informan el estado, actualizan el tablero, protegen originales, validan citas y no dejan terminar con trabajo pendiente |
| `.claude/harness/arnes.py` | Divide el trabajo según el tamaño y decide la siguiente fase |
| `.claude/harness/tablero.py` | Genera el tablero en vivo y el dashboard final |
| `.claude/harness/config.json` | Tipos de documento, tamaños, rondas de auditoría, aprobación humana (`aprobacion_humana`) y apertura del navegador (`abrir_navegador`) |

Con `aprobacion_humana` en `false` el proceso corre completo sin pausa fija. El informe lo declara como límite, porque un requisito mal interpretado pasaría sin revisión.

Después de cambiar una skill o la configuración, pide a Claude que verifique el demo y luego lo evalúe: compara el resultado con 15 comprobaciones conocidas.

## Licencia

[MIT](LICENSE). Puedes usarlo, modificarlo y compartirlo si conservas el aviso de licencia.
