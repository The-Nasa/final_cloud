# Especificación del Microservicio — `sales-service`

## 1. Propósito
Orquesta el proceso comercial de **DomusGeo** (`RF-14..RF-17`): simulación financiera hipotecaria, agendamiento de visitas y reservas/ventas de departamentos sincronizadas vía HTTP REST con `catalog-geo-service`.

## 2. Reglas de Negocio
- **Simulador Hipotecario (`RF-14`):** Recibe `apartment_id`, porcentaje de cuota inicial (`down_payment_pct`, ej. `10%..60%`), tasa efectiva anual (`annual_rate_pct`, ej. `8.5%`) y plazo en años (`term_years`, `5..30`). Consulta el precio y mantenimiento real en `catalog-geo-service` y devuelve cuota inicial USD, monto financiado, cuota hipotecaria mensual y pago mensual total con mantenimiento.
- **Reserva Atómica (`RF-16`):** Antes de registrar una reserva, `sales-service` verifica en `catalog-geo-service` que el departamento esté `AVAILABLE` y ejecuta la transición interna a `RESERVED`. Si ya fue tomado, responde `409 Conflict`.
- **Confirmación o Cancelación (`RF-17`):** Pasar una reserva a `CONFIRMED` transiciona el departamento a `SOLD`; pasarla a `CANCELLED` lo devuelve a `AVAILABLE`.
