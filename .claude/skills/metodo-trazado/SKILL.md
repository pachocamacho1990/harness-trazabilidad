---
name: metodo-trazado
description: Método y formato para contrastar requisitos contra documentos de análisis, en ambos sentidos.
user-invocable: false
---

# Trazar requisitos y documentos

## De requisito a documento

| Veredicto | Cuándo |
|---|---|
| `cubierto` | El documento satisface todos los criterios. Puede usar otras palabras. |
| `parcial` | Satisface algunos criterios, o lo menciona sin especificarlo lo suficiente para construirlo. |
| `ausente` | No aparece. |
| `contradice` | Dice algo incompatible: otro valor, otro responsable, otra condición, o incluye algo excluido. |
| `no_aplica` | Ese tipo de documento no tiene por qué recogerlo. |

**Juzga criterio por criterio.** Un requisito con dos canales de notificación y un documento que solo menciona uno es `parcial`, por bien escrito que esté.

**Compara valores con lupa.** Números, plazos, roles, unidades y condiciones de borde ("mayor a" frente a "desde"). La mayoría de las contradicciones reales son un número que cambió durante la reunión.

**Busca por concepto, no por palabra.** El cliente dice "remito" y el documento "nota de entrega". Antes de declarar `ausente`, busca al menos tres términos o sinónimos y anótalos en `busquedas`.

**Un título no cubre nada.** Una sección "Notificaciones" sin contenido es `parcial` o `ausente`.

**`no_aplica` es la excepción.** Un tiempo de respuesta puede no estar en una historia de usuario, pero sí en el análisis técnico. Si dudas, usa `ausente` y explícalo: el refutador lo revisará.

**Exclusiones (`alcance_excluido`).** `cubierto` si el documento respeta la exclusión, aunque no la mencione. `contradice` si incluye lo excluido.

**Requisitos ambiguos.** Traza lo que sí se dijo. Si el documento fijó por su cuenta el valor que el cliente dejó abierto, es `parcial`, y la explicación debe decir que es una suposición por confirmar.

```json
{
  "resultados": [
    {
      "requisito": "REQ-001",
      "veredicto": "contradice",
      "explicacion": "El cliente fijó 15 % y el documento conserva el 10 % inicial.",
      "evidencias": [{"frag": "AF-0021", "cita": "descuentos superiores al 10%"}],
      "correccion": "Cambiar el umbral a 15 % en la regla RN-03."
    },
    {
      "requisito": "REQ-002",
      "veredicto": "ausente",
      "explicacion": "No hay ninguna mención a la exportación.",
      "busquedas": ["exportar", "Excel", "descarga", "planilla"],
      "correccion": "Agregar la exportación del reporte a Excel."
    }
  ]
}
```

`evidencias` es obligatoria en cubierto, parcial y contradice. `correccion` es obligatoria en parcial, ausente y contradice: di qué cambiar y dónde, para que el analista lo haga sin releer la reunión.

## De documento a requisito

Aquí la pregunta es la contraria: esto que escribió el equipo, ¿lo pidió alguien?

| Clasificación | Cuándo |
|---|---|
| `respaldado` | Corresponde a uno o más requisitos. |
| `derivado` | No se pidió, pero es consecuencia necesaria de un requisito (iniciar sesión, tablas, manejo de errores). |
| `sin_respaldo` | Añade alcance, costo o reglas que nadie pidió. |
| `contradice` | Incluye algo que el cliente excluyó o decidió de otra forma. |
| `omitido_en_linea_base` | El cliente sí lo pidió en la transcripción, pero falta en `requisitos.json`. Cita dónde. |

Antes de usar `sin_respaldo`, busca al menos tres términos en la transcripción completa y anótalos en `busquedas`.

No confundas diseño con alcance: elegir una base de datos es `derivado`; un módulo de puntos de fidelidad es `sin_respaldo`.

```json
{
  "elementos": [
    {"frags": ["AF-0004", "AF-0005"], "resumen": "Consulta de stock por depósito", "clasificacion": "respaldado", "requisitos": ["REQ-002"]},
    {"frags": ["AF-0030"], "resumen": "Programa de puntos", "clasificacion": "sin_respaldo", "motivo": "Nadie lo mencionó en la reunión.", "busquedas": ["puntos", "fidelidad", "premios"]}
  ],
  "sin_contenido": [{"desde": "AF-0001", "hasta": "AF-0003", "motivo": "Portada e índice"}]
}
```

`omitido_en_linea_base` lleva además `motivo` y `evidencias` de la transcripción. Cada fragmento del bloque debe quedar en un elemento o en `sin_contenido`. Agrupa los fragmentos que tratan de lo mismo, pero no escondas un añadido dentro de un grupo respaldado.

En ambos sentidos, `cita` es una copia exacta de una parte continua del fragmento.
