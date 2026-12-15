# Modelo de Datos — `sales-service` (`sales_db`)

## 1. Tabla `visits`

| Columna | Tipo SQL | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUID v4 de la visita |
| `apartment_id` | `VARCHAR(36)` | `NOT NULL INDEX` | Departamento a visitar |
| `building_id` | `VARCHAR(36)` | `NOT NULL` | Edificio correspondiente |
| `buyer_id` | `VARCHAR(36)` | `NOT NULL INDEX` | Usuario comprador |
| `buyer_name` | `VARCHAR(140)` | `NOT NULL` | Nombre del comprador |
| `buyer_email` | `VARCHAR(160)` | `NOT NULL` | Correo del comprador |
| `visit_mode` | `VARCHAR(20)` | `NOT NULL` | `IN_PERSON` o `VIRTUAL` |
| `scheduled_date` | `VARCHAR(32)` | `NOT NULL` | Fecha/hora solicitada ISO |
| `notes` | `VARCHAR(400)` | `NOT NULL DEFAULT ''` | Notas adicionales |
| `status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'SCHEDULED'` | `SCHEDULED`, `COMPLETED`, `CANCELLED` |
| `created_at` | `TIMESTAMP` | `NOT NULL` | Fecha UTC |

## 2. Tabla `reservations`

| Columna | Tipo SQL | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUID v4 de la reserva |
| `contract_code` | `VARCHAR(32)` | `UNIQUE NOT NULL` | Código único (`DMG-2026-XXXX`) |
| `apartment_id` | `VARCHAR(36)` | `NOT NULL INDEX` | Departamento reservado |
| `building_id` | `VARCHAR(36)` | `NOT NULL` | Edificio del departamento |
| `building_name` | `VARCHAR(160)` | `NOT NULL` | Snapshot del nombre del edificio |
| `unit_label` | `VARCHAR(80)` | `NOT NULL` | Snapshot (`Torre A - Piso 8 - Dpto 802`) |
| `buyer_id` | `VARCHAR(36)` | `NOT NULL INDEX` | ID del comprador propietario |
| `buyer_name` | `VARCHAR(140)` | `NOT NULL` | Nombre del comprador |
| `buyer_email` | `VARCHAR(160)` | `NOT NULL` | Correo del comprador |
| `buyer_document` | `VARCHAR(24)` | `NOT NULL` | Documento privado del comprador |
| `buyer_phone` | `VARCHAR(32)` | `NOT NULL` | Teléfono privado del comprador |
| `listed_price_usd` | `FLOAT` | `NOT NULL` | Precio de lista oficial |
| `agreed_price_usd` | `FLOAT` | `NOT NULL` | Precio final registrado |
| `reservation_fee_usd` | `FLOAT` | `NOT NULL` | Monto de separación |
| `financing_years` | `INTEGER` | `NOT NULL DEFAULT 20` | Plazo hipotecario estimado |
| `down_payment_pct` | `FLOAT` | `NOT NULL DEFAULT 20.0` | Porcentaje de cuota inicial |
| `notes` | `VARCHAR(400)` | `NOT NULL DEFAULT ''` | Observaciones comerciales |
| `status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'ACTIVE'` | `ACTIVE`, `CONFIRMED`, `CANCELLED` |
| `created_at` | `TIMESTAMP` | `NOT NULL` | Fecha UTC |
