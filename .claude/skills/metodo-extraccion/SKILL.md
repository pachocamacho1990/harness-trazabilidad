---
name: metodo-extraccion
description: Método y formato para extraer y auditar requisitos a partir de la transcripción de una reunión con cliente.
user-invocable: false
---

# Extraer lo que pidió el cliente

La gente no habla en requisitos. Los pide de estas formas, y las últimas son las que más se pierden:

| Forma | Ejemplo |
|---|---|
| Petición directa | "Necesitamos que el vendedor vea el stock" |
| Queja del presente | "Hoy nos enteramos del quiebre cuando el cliente ya reclamó" → alerta de quiebre |
| Regla contada como anécdota | "La otra vez Marta aprobó uno de 20 y no podía" → límite de aprobación |
| Aceptación corta | Equipo: "¿Lo mandamos también por WhatsApp?" Cliente: "Dale" |
| Corrección tardía | "No, pará, dijimos diez pero que sean quince" |
| Exclusión | "Eso para más adelante" |
| Dato suelto | "Somos unos cuarenta vendedores" → volumen |
| Condición de otro | "Auditoría nos exige guardar todo" → restricción |

Un fragmento puede contener varios. Una petición puede repartirse en varios fragmentos: cítalos todos.

Las transcripciones automáticas traen errores ("sap" por SAP, nombres mal escritos, frases cortadas). Interpreta en `enunciado`, pero copia la cita tal como está.

## Formato de extracción

```json
{
  "candidatos": [
    {
      "id": "B01-C01",
      "enunciado": "El vendedor consulta el stock disponible por depósito.",
      "tipo": "funcional",
      "evidencias": [{"frag": "T-0004", "cita": "que el vendedor vea el stock de cada depósito"}],
      "nota": "Opcional: dudas, tensión con otro fragmento, quién lo propuso."
    }
  ],
  "sin_requisito": [{"desde": "T-0001", "hasta": "T-0003", "motivo": "Saludos"}]
}
```

`tipo`: funcional, no_funcional, regla_negocio, dato, integracion, restriccion, alcance_excluido.

Cada fragmento del bloque debe quedar citado en un candidato o dentro de un rango de `sin_requisito`. Esa contabilidad es lo que garantiza que nada se saltó, así que los rangos deben ser honestos: no cubras con un rango amplio un tramo que contiene una petición. Ante la duda, crea el candidato; descartarlo después es barato.

`cita` es una copia exacta de una parte continua del fragmento. No uses puntos suspensivos para unir trozos: usa dos evidencias.

## Formato de auditoría

```json
{
  "hallazgos": [
    {
      "id": "A1-01",
      "clase": "omision",
      "descripcion": "El cliente pidió exportar el reporte a Excel y no está en la línea base.",
      "evidencias": [{"frag": "T-0033", "cita": "y que lo pueda bajar a Excel"}]
    }
  ]
}
```

`clase`: omision, distorsion (el requisito dice algo distinto a lo dicho), decision_reemplazada (recoge una versión que el cliente cambió), no_acordado (el cliente no lo pidió ni lo aceptó), duplicado. El número en `A1-01` es la ronda.
