# Reporte de Certificación Funcional y SDD — Gate 1 & Gate 2 (`DomusGeo`)

- **Repositorio:** `https://github.com/The-Nasa/final_cloud`
- **Comando de Verificación:** `python harness/run_harness.py --mode full`
- **Resultado Global:** **PASS (100%)**

## 1. Resumen de Verificaciones del Arnés Determinista

| Check del Arnés | Estado | Detalle Verificado |
| :--- | :---: | :--- |
| `preflight` | **PASS** | Estructura SDD, `AGENTS.md`, `funcionalidades.md` y Golden Template presentes. |
| `secrets` | **PASS** | `0` credenciales AWS, llaves privadas o secretos JWT hardcodeados. |
| `rf_traceability` | **PASS** | **18 / 18** Requerimientos Funcionales (`RF-01`..`RF-18`) trazados en dominios y plan de pruebas. |
| `openapi` | **PASS** | Conformidad 100% entre `specs/01-services/*/openapi.yaml` y código FastAPI vivo (`auth`, `catalog-geo`, `sales`). |
| `tasks` | **PASS** | Tableros `specs/03-tasks/*.md` auditados sin errores de formato. |
| `boundaries` | **PASS** | Aislamiento estricto *Database-per-Service* (`auth_db`, `catalog_geo_db`, `sales_db`), cero imports cruzados y `USER appuser` no-root. |
| `unit_tests` | **PASS** | Suites `pytest` en memoria aprobadas al 100% en los 3 microservicios backend. |
| `e2e` | **PASS** | **16 / 16** pasos E2E aprobados contra el ecosistema Docker en `http://localhost:8080`. |

## 2. Desglose de Pasos E2E Verificados en Docker (`harness/e2e_smoke.py`)
1. `readyz_auth`, `readyz_catalog`, `readyz_sales`: `HTTP 200 OK` contra PostgreSQL 16 multi-BD.
2. `frontend_spa_served`: SPA React + Leaflet entregada por Gateway Nginx (`HTTP 200 OK`).
3. `buildings_seeded_with_gps`: 5 edificios inmobiliarios en Lima con coordenadas GPS reales (`latitude`, `longitude`).
4. `haversine_radius_filter`: Búsqueda geoespacial por radio en kilómetros devolviendo `distance_km` exacto.
5. `building_floor_matrix`: Matriz arquitectónica piso por piso (`/api/catalog/buildings/{id}/floors`) verificada.
6. `available_apartments_search` & `mortgage_simulator_quote`: Buscador de unidades internas y cálculo de cuota hipotecaria + mantenimiento.
7. `buyer_registration`, `buyer_jwt_login`, `schedule_visit`: Flujo completo de comprador autenticado.
8. `create_reservation`, `apartment_locked_reserved`, `anti_double_booking_409`: Reserva atómica pasando el departamento a `RESERVED` y bloqueando intentos duplicados con `409 Conflict`.
