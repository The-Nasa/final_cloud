# Arquitectura General — DomusGeo (`departamentos/`)

## 1. Visión Arquitectónica
**DomusGeo** adopta una arquitectura de **Microservicios Cloud-Native** con aislamiento estricto de datos (*Database-per-Service* sobre PostgreSQL 16) y un único punto de entrada unificado (API Gateway Nginx en desarrollo y **OWASP ModSecurity CRS WAF + Caddy HTTPS** en producción AWS EC2).

```text
                       [ Navegador / Cliente SPA ]
                                   │
                                   ▼
             [ Capa Perimetral: Caddy TLS + WAF ModSecurity ]  (PR #2 / AWS EC2)
                                   │
                                   ▼
                 [ Nginx API Gateway (Puerto 8080 / 80) ]
            ┌──────────────┬───────────────┬──────────────┬──────────────┐
            ▼              ▼               ▼              ▼              │
      / -> frontend   /api/auth/*    /api/catalog/*  /api/sales/*        │
      (React+Leaflet) (auth-service) (catalog-geo)  (sales-service)      │
                           │               │              │              │
                           ▼               ▼              ▼              │
                       [auth_db]    [catalog_geo_db]  [sales_db]         │
                           └─────── PostgreSQL 16 ────────┘              │
```

## 2. Componentes del Ecosistema
1. **`auth-service` (`:8000`):** Gestión de identidades, hash `bcrypt`, emisión y validación de JWT (`HS256`), y RBAC (`buyer`, `agent`, `admin`).
2. **`catalog-geo-service` (`:8000`):**
   - **Agregado `Building`:** Ubicación geográfica GPS (`latitude`, `longitude`), dirección, distrito, pisos totales, etapa constructiva, amenidades e índice de consultas del proyecto.
   - **Motor Geoespacial:** Filtro por distancia esférica **Haversine** (`lat`, `lng`, `radius_km`) y por *bounding box* visible del mapa (`min_lat`, `max_lat`, `min_lng`, `max_lng`).
   - **Agregado `Apartment`:** Ubicación interna dentro del edificio (`floor`, `tower`, `unit_number`, `orientation`, `typology`), distribución física (`total_area_m2`, `covered_area_m2`, `terrace_area_m2`, `bedrooms`, `bathrooms`, `parking_spots`, `has_storage`) y precio/estado comercial (`AVAILABLE`, `RESERVED`, `SOLD`).
3. **`sales-service` (`:8000`):** Simulador financiero hipotecario (método francés), agendamiento de visitas y ciclo de vida de reservas/ventas coordinado por HTTP interno con `catalog-geo-service`.
4. **`frontend` (`:80`):** SPA en React 18 + Vite + Tailwind CSS + **Leaflet (OpenStreetMap)** para navegación cartográfica de edificios y exploración piso por piso de cada departamento.
