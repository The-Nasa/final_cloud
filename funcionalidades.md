# Requerimientos del Sistema — DomusGeo (Plataforma de Venta de Departamentos con Geolocalización)

## 1. Visión del Producto
**DomusGeo** es una plataforma web inmobiliaria en microservicios diseñada para comercializar departamentos nuevos y de entrega inmediata. Permite explorar proyectos inmobiliarios sobre un **mapa geográfico interactivo** y examinar con precisión los **datos internos de cada departamento dentro de su edificio** (piso, torre, número de unidad, orientación/vista, tipología, metraje techado vs. terraza, dormitorios, baños, estacionamientos y estado comercial), facilitando cotizaciones hipotecarias, agendamiento de visitas y reservas de compra.

---

## 2. Requerimientos Funcionales (RF)

### Módulo A — Identidad, Roles y Accesos (`auth-service`)
- **RF-01:** Registro de usuarios compradores (`buyer`) con nombre completo, correo electrónico, teléfono, documento de identidad y contraseña cifrada con `bcrypt`.
- **RF-02:** Inicio de sesión mediante credenciales válidas emitiendo un token **JWT** con claims de identidad (`sub`, `email`, `role`, `exp`).
- **RF-03:** Control de acceso basado en roles (**RBAC**) diferenciando tres perfiles: Comprador (`buyer`), Asesor Inmobiliario (`agent`) y Administrador (`admin`).
- **RF-04:** Consulta del perfil autenticado (`/api/auth/me`) y listado administrativo de usuarios para gestión comercial.

### Módulo B — Edificios y Ubicación Geográfica (`catalog-geo-service`)
- **RF-05:** Registro y consulta de **Edificios / Proyectos Inmobiliarios** incluyendo nombre, dirección exacta, distrito, ciudad, etapa de obra (`PLANS`, `IN_CONSTRUCTION`, `IMMEDIATE`), total de pisos, año de entrega y lista de amenidades comunes (gimnasio, piscina, rooftop, coworking, lobby 24/7, zona pet-friendly).
- **RF-06:** Almacenamiento y validación obligatoria de **coordenadas geográficas GPS** (`latitude` entre `-90` y `90`, `longitude` entre `-180` y `180`) para cada edificio, junto con resumen dinámico de unidades disponibles y precio mínimo ("desde USD").
- **RF-07:** **Búsqueda geoespacial de edificios** por radio en kilómetros respecto a un punto central (`lat`, `lng`, `radius_km` mediante cálculo Haversine), por caja delimitadora del mapa (`min_lat`, `max_lat`, `min_lng`, `max_lng`) y por distrito o etapa de construcción.
- **RF-08:** Registro y consulta pública de **consultas o reseñas sobre el edificio** (comentarios de visitantes interesados asociados a cada proyecto).

### Módulo C — Departamentos Dentro de los Edificios (`catalog-geo-service`)
- **RF-09:** Gestión completa de **Departamentos vinculados a un Edificio** con su ubicación interna exacta: código de unidad (`unit_number`, ej. `802`, `PH-1401`), **número de piso (`floor`, validado `1 <= floor <= building.total_floors`)**, **torre/bloque (`tower`)**, **orientación/vista** (`EXTERIOR_STREET`, `PARK_VIEW`, `INTERIOR`, `PANORAMIC`) y **tipología** (`STUDIO`, `FLAT`, `DUPLEX`, `PENTHOUSE`).
- **RF-10:** Ficha física y comercial detallada de cada departamento: área total ($m^2$), área techada ($m^2$), área de terraza/balcón ($m^2$), número de dormitorios, número de baños, plazas de estacionamiento incluidas, indicador de depósito/baulera (`has_storage`), precio de lista en USD (`price_usd`), cuota de mantenimiento mensual (`maintenance_fee_usd`) y estado (`AVAILABLE`, `RESERVED`, `SOLD`).
- **RF-11:** Consulta estructurada de **matriz de pisos por edificio** (`/api/catalog/buildings/{id}/floors`), agrupando los departamentos nivel por nivel desde el piso superior hasta el primer piso para visualización arquitectónica en el frontend.
- **RF-12:** Buscador multicriterio de departamentos con filtros por distrito, rango de precio (`min_price`, `max_price`), mínimo de dormitorios, piso mínimo/máximo, metraje mínimo, tipología, orientación, solo disponibles y ordenamiento controlado.
- **RF-13:** Actualización atómica del estado comercial e inventario de un departamento (`AVAILABLE` → `RESERVED` → `SOLD` o liberación a `AVAILABLE`) restringida a operaciones autorizadas.

### Módulo D — Cotización Hipotecaria, Visitas y Venta/Reserva (`sales-service`)
- **RF-14:** **Simulador financiero hipotecario** para cualquier departamento (`/api/sales/quote`), calculando cuota inicial, monto a financiar, cuota mensual estimada (sistema francés con TEA configurable y plazo en años) y gasto total mensual sumando mantenimiento del edificio.
- **RF-15:** Agendamiento de **visitas presenciales o virtuales** a un departamento/edificio indicando fecha preferida y notas del comprador.
- **RF-16:** Creación de **Reserva / Separación de Compra** de un departamento disponible: verifica disponibilidad en tiempo real contra `catalog-geo-service`, bloquea la unidad pasando su estado a `RESERVED`, registra el código de contrato, monto de separación y precio oficial del inmueble.
- **RF-17:** Confirmación de venta definitiva (`CONFIRMED` → marca el departamento como `SOLD`) o cancelación de reserva (`CANCELLED` → libera el departamento a `AVAILABLE`) por parte de un asesor/administrador, así como consulta de reservas propias del comprador.

### Módulo E — Experiencia Visual Geográfica e Interna (`frontend`)
- **RF-18:** Interfaz SPA responsiva con **Mapa Interactivo (Leaflet + OpenStreetMap)** que muestra los edificios geolocalizados con pines de precio, filtros dinámicos, **selector visual piso por piso** para inspeccionar los datos internos de cada departamento dentro del edificio, calculadora hipotecaria en vivo, reserva en línea y panel de gestión inmobiliaria.

---

## 3. Requerimientos No Funcionales y de Seguridad (RNF)
- **RNF-01 (Arquitectura Cloud-Native):** Microservicios desacoplados con *Database-per-Service* en PostgreSQL 16 y puerta de enlace unificada bajo un solo origen HTTP/HTTPS.
- **RNF-02 (Spec-Driven & OpenAPI 3.1):** Todos los endpoints REST deben estar documentados en `specs/01-services/<svc>/openapi.yaml` y verificados automáticamente por el arnés contra el código en ejecución.
- **RNF-03 (Observabilidad y Salud):** Endpoints `/healthz` y `/readyz` en todos los servicios backend y trazabilidad mediante `X-Correlation-ID`.
- **RNF-04 (Evaluación de Seguridad — PR #1):** Suite automatizada reproducible para auditar controles OWASP API Security Top 10 y análisis estático SAST, generando reportes de evidencia versionados.
- **RNF-05 (Defensa en Profundidad — PR #2):** Mitigación completa en código (prevención BOLA/IDOR, RBAC estricto, `extra="forbid"`, precio server-side, Rate Limiting `429`, sanitización/CSP, Security Headers y CORS restrictivo) más WAF perimetral **OWASP ModSecurity CRS**.
- **RNF-06 (Portabilidad Cloud AWS):** Despliegue automatizado mediante IaC (**Terraform**) sobre **AWS EC2** con TLS/HTTPS válido (`Caddy` + `sslip.io`) y script de destrucción limpia a costo cero.
