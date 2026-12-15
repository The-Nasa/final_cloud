# Modelo de Datos — `catalog-geo-service` (`catalog_geo_db`)

## 1. Tabla `buildings`

| Columna | Tipo SQL | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUID v4 del edificio |
| `name` | `VARCHAR(160)` | `NOT NULL` | Nombre comercial del edificio/proyecto |
| `developer_name` | `VARCHAR(140)` | `NOT NULL` | Constructora / inmobiliaria |
| `description` | `TEXT` | `NOT NULL` | Descripción arquitectónica y entorno |
| `address` | `VARCHAR(220)` | `NOT NULL` | Dirección exacta |
| `district` | `VARCHAR(80)` | `NOT NULL INDEX` | Distrito (Miraflores, San Isidro, Barranco, Surco...) |
| `city` | `VARCHAR(80)` | `NOT NULL DEFAULT 'Lima'` | Ciudad |
| `latitude` | `FLOAT` | `NOT NULL` | Latitud GPS (`-90..90`) |
| `longitude` | `FLOAT` | `NOT NULL` | Longitud GPS (`-180..180`) |
| `total_floors` | `INTEGER` | `NOT NULL` | Cantidad total de pisos del edificio |
| `construction_stage` | `VARCHAR(30)` | `NOT NULL` | `PLANS`, `IN_CONSTRUCTION`, `IMMEDIATE` |
| `delivery_year` | `INTEGER` | `NOT NULL` | Año de entrega |
| `amenities_json` | `TEXT` | `NOT NULL` | Lista JSON de amenidades comunes |
| `image_url` | `VARCHAR(400)` | `NOT NULL` | Imagen principal del edificio |
| `created_at` | `TIMESTAMP` | `NOT NULL` | Fecha UTC de registro |

## 2. Tabla `apartments`

| Columna | Tipo SQL | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUID v4 del departamento |
| `building_id` | `VARCHAR(36)` | `FOREIGN KEY (buildings.id)` | Edificio contenedor |
| `unit_number` | `VARCHAR(24)` | `NOT NULL` | Número/código interno (`101`, `802`, `PH-1601`) |
| `floor` | `INTEGER` | `NOT NULL INDEX` | Piso dentro del edificio (`1..total_floors`) |
| `tower` | `VARCHAR(40)` | `NOT NULL DEFAULT 'Torre Única'` | Torre o bloque interno |
| `orientation` | `VARCHAR(30)` | `NOT NULL` | `EXTERIOR_STREET`, `PARK_VIEW`, `INTERIOR`, `PANORAMIC` |
| `typology` | `VARCHAR(24)` | `NOT NULL` | `STUDIO`, `FLAT`, `DUPLEX`, `PENTHOUSE` |
| `total_area_m2` | `FLOAT` | `NOT NULL` | Área ocupada total en $m^2$ |
| `covered_area_m2` | `FLOAT` | `NOT NULL` | Área techada en $m^2$ |
| `terrace_area_m2` | `FLOAT` | `NOT NULL DEFAULT 0` | Área libre/terraza/balcón en $m^2$ |
| `bedrooms` | `INTEGER` | `NOT NULL` | Cantidad de dormitorios |
| `bathrooms` | `INTEGER` | `NOT NULL` | Cantidad de baños |
| `parking_spots` | `INTEGER` | `NOT NULL DEFAULT 0` | Estacionamientos incluidos |
| `has_storage` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Incluye depósito/baulera |
| `price_usd` | `FLOAT` | `NOT NULL INDEX` | Precio oficial de venta en USD |
| `maintenance_fee_usd` | `FLOAT` | `NOT NULL` | Cuota mensual de mantenimiento estimada |
| `layout_highlights` | `VARCHAR(280)` | `NOT NULL` | Detalle de distribución interna |
| `status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'AVAILABLE'` | `AVAILABLE`, `RESERVED`, `SOLD` |
| `created_at` | `TIMESTAMP` | `NOT NULL` | Fecha UTC de registro |

## 3. Tabla `building_inquiries`

| Columna | Tipo SQL | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUID v4 |
| `building_id` | `VARCHAR(36)` | `FOREIGN KEY (buildings.id)` | Edificio consultado |
| `author_name` | `VARCHAR(120)` | `NOT NULL` | Nombre del visitante |
| `author_email` | `VARCHAR(160)` | `NOT NULL` | Correo de contacto |
| `comment` | `TEXT` | `NOT NULL` | Consulta o comentario sobre el edificio |
| `created_at` | `TIMESTAMP` | `NOT NULL` | Fecha UTC |
