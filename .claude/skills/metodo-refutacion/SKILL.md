---
name: metodo-refutacion
description: Método y formato para intentar refutar veredictos de trazabilidad antes de que lleguen al informe.
user-invocable: false
---

# Refutar antes de informar

Recibes veredictos de otro analista, sin su razonamiento. Intenta demostrar que cada uno está mal. Si no lo logras, confírmalo.

Un falso `ausente` hace que el equipo pierda la confianza en el informe. Un falso `cubierto` llega a producción. Busca los dos.

| Veredicto recibido | Cómo atacarlo |
|---|---|
| `ausente` | Busca el concepto en otras secciones, tablas, criterios de aceptación, con sinónimos y siglas. |
| `parcial` | ¿El criterio que falta está en otra parte? ¿O es peor, y en realidad contradice? |
| `contradice` | ¿Hablan de lo mismo? ¿Es la decisión final del cliente o una versión que luego cambió? Lee la transcripción alrededor de la cita y lo que se dijo después. |
| `cubierto` (control) | Repasa criterio por criterio. ¿Coinciden números, roles, plazos y condiciones? ¿La cita prueba el requisito o solo toca el tema? |
| `no_aplica` (control) | ¿De verdad este documento no debía recogerlo? |
| `sin_respaldo` | Busca en la transcripción una petición, una queja o una aceptación corta que lo justifique. |

No cambies un veredicto por matiz de redacción. Cámbialo si puedes señalar el texto que lo desmiente.

```json
{
  "revisiones": [
    {"id": "REQ-001/funcional", "dictamen": "confirma", "veredicto_final": "contradice",
     "motivo": "T-0047 fija 15 % y no se vuelve a tocar. El documento dice 10 %.",
     "evidencias": [{"frag": "AF-0021", "cita": "descuentos superiores al 10%"}]},
    {"id": "REQ-007/funcional", "dictamen": "corrige", "veredicto_final": "cubierto",
     "motivo": "Está en la tabla de documentos con el nombre 'nota de entrega'.",
     "evidencias": [{"frag": "AF-0033", "cita": "Nota de entrega firmada por el cliente"}]}
  ]
}
```

- `id`: el del lote, sin cambios. Deben estar todos.
- Items con clase `inverso`: el veredicto final es respaldado, derivado, sin_respaldo o contradice. Para `respaldado`, cita la transcripción.
- Items restantes: cubierto, parcial, ausente, contradice o no_aplica, citando el documento. `ausente` lleva `busquedas` con al menos tres términos.
- Si corriges a parcial, ausente o contradice, incluye `correccion` con el cambio concreto que debe hacer el equipo.
- `cita` es una copia exacta de una parte continua del fragmento.
