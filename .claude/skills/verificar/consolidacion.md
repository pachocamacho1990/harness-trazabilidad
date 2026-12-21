# Consolidar requisitos

Entrada: `partes/extraccion_*.json`. Salida: `trabajo/requisitos.json`.

```json
{
  "requisitos": [
    {
      "id": "REQ-001",
      "enunciado": "Los pedidos con descuento mayor al 15 % requieren aprobación del gerente comercial.",
      "tipo": "regla_negocio",
      "prioridad": "alta",
      "estado": "confirmado",
      "criterios": ["El umbral es 15 %", "Aprueba el gerente comercial"],
      "evidencias": [
        {"frag": "T-0012", "cita": "si pasa del diez por ciento lo aprueba el gerente"},
        {"frag": "T-0047", "cita": "subámoslo a quince"}
      ],
      "origen": ["B01-C04", "B02-C01"],
      "nota": "El umbral pasó de 10 % a 15 % en T-0047."
    }
  ],
  "descartados": [{"candidato": "B01-C09", "motivo": "Duplicado de REQ-004"}],
  "auditoria_resuelta": [{"id": "A1-01", "accion": "incorporado", "motivo": "Agregado como REQ-014"}]
}
```

- `tipo`: funcional, no_funcional, regla_negocio, dato, integracion, restriccion, alcance_excluido.
- `estado`: confirmado o ambiguo. Un ambiguo lleva `pregunta_cliente`, redactada para enviarla tal cual.

## Criterios

**Un requisito, una cosa verificable.** "Notificar por correo y WhatsApp" es un requisito con dos criterios, porque es una sola necesidad. "Notificar y exportar a Excel" son dos requisitos.

**Gana la última decisión.** Si el cliente cambió de idea, el enunciado recoge la versión final y las evidencias citan ambas. No dejes la versión vieja como requisito.

**Lo que quedó fuera también se verifica.** Si el cliente dijo que algo no va o va en otra fase, es `alcance_excluido`, con el enunciado en negativo ("La fase 1 no incluye app móvil").

**Una propuesta del equipo no es un pedido.** Cuenta si el cliente la aceptó: cita la aceptación. Si no respondió o respondió con evasivas, es `ambiguo`.

**No completes lo que falta.** Si el cliente dijo "rápido", el requisito es ambiguo; no inventes "2 segundos".

**Prioridad según lo que dijo el cliente.** Alta: lo pidió como indispensable, es legal, afecta dinero o bloquea la operación. Baja: lo planteó como deseable. En lo demás, media.

**Cada candidato termina en algún lado:** en `origen` de un requisito o en `descartados` con motivo.

**Las citas son literales.** Cópialas del candidato o del fragmento, sin corregir la ortografía de la transcripción.
