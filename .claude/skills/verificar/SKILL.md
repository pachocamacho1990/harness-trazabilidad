---
name: verificar
description: Verifica si el análisis funcional, las historias de usuario y el análisis técnico cumplen lo que el cliente pidió en la transcripción de una reunión. Úsala para verificar, auditar o volver a verificar un caso, y para crear uno nuevo.
argument-hint: "[caso]"
---

# Verificar un caso

Caso: $ARGUMENTS

Si no hay caso, ejecuta `arnes.py casos` y pregunta cuál. Si el caso no existe o la persona señala una carpeta de documentos, usa la skill `empezar` para reunir los archivos. Con varias reuniones, los nombres de archivo deben ordenar cronológicamente (`2026-03-02 kickoff.vtt`): la última decisión manda.

## El ciclo

1. `arnes.py preparar <caso>`. Hazlo también si el caso ya existía: detecta qué archivos cambiaron y conserva lo que sigue siendo válido.
2. `arnes.py siguiente <caso>`. Haz exactamente lo que indica.
3. Repite el paso 2 hasta que la fase sea `terminado` o necesites una respuesta de la persona. No te detengas entre fases ni pidas permiso para continuar.

El tablero se abre al preparar y muestra el avance; no narres cada tarea. Basta una línea al cambiar de fase.

Cuando `siguiente` liste tareas, lanza cada una con el subagente y el prompt que trae, sin añadir tu opinión ni resultados de otros agentes: su valor está en que juzgan por separado. Lanza en paralelo las que indique y espera a que terminen todas antes de volver a pedir `siguiente`. Si una tarea reaparece con errores, relánzala con el prompt nuevo. Si reaparece tres veces, detente y explica el problema a la persona.

## Lo que haces tú

**participantes.** Deduce de `texto/transcripcion.txt` quién es del cliente y quién del equipo. Si la conversación lo deja claro (quien pide y decide es el cliente; quien pregunta y toma nota es el equipo), escribe el archivo, informa tu deducción en una línea y sigue. Pregunta si alguno queda en duda: de esto depende qué cuenta como pedido.

**consolidacion.** Une los candidatos en `trabajo/requisitos.json`. El formato y los criterios están en [consolidacion.md](consolidacion.md); léelo antes de escribir.

**incorporar_auditoria** y **retroalimentar.** Comprueba cada hallazgo en la transcripción antes de aceptarlo. Puedes rechazarlo con motivo. Agrega los requisitos nuevos al final; no renumeres.

**aprobacion.** Esta fase solo aparece si `aprobacion_humana` está en `true` en `config.json`; por defecto no hay pausa. La lista se genera y se abre sola en el navegador. Resume en pocas líneas: cuántos requisitos hay, cuáles son ambiguos y qué interpretaciones conviene que revise. Espera su respuesta. Si pide cambios, edita `requisitos.json` y ejecuta `siguiente`: se vuelve a generar. Registra la aprobación solo cuando la persona la dé, con el nombre que indique.

**informe.** Se emite solo al completar la última tarea, y el tablero pasa a mostrar el análisis completo. Cierra con el dictamen, las brechas críticas y altas con su corrección, las preguntas para el cliente y la ruta del informe. Menciona los límites que el informe declare.

## Volver a verificar

Cuando el equipo corrija un documento, tráelo con `arnes.py agregar <caso> <tipo> "<archivo>" --reemplazar` (y `--sustituye "<nombre viejo>"` si el nombre cambió) y empieza el ciclo otra vez. Solo se rehace lo que depende de ese documento, y el informe muestra qué se resolvió, qué persiste y qué apareció.
