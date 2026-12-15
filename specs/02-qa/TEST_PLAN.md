# Plan Integral de Pruebas Funcionales y E2E — DomusGeo

## 1. Estrategia de Verificación
El arnés determinista (`harness/run_harness.py`) ejecuta cuatro niveles de aseguramiento funcional antes de abrir cualquier Pull Request:
1. **Validación SDD y Contratos OpenAPI 3.1 (`check_openapi.py`):** 100% de correspondencia entre `specs/01-services/*/openapi.yaml` y las rutas expuestas por FastAPI.
2. **Aislamiento de Microservicios (`check_boundaries.py`):** Cero imports cruzados, usuario no-root en `Dockerfile` y bases de datos separadas (`auth_db`, `catalog_geo_db`, `sales_db`).
3. **Pruebas Unitarias por Microservicio (`pytest`):** Ejecutadas en memoria sobre cada servicio backend.
4. **Suite E2E Multi-Servicio en Docker (`harness/e2e_smoke.py`):** Verifica el flujo completo a través del Gateway Nginx en `http://localhost:8080`.

## 2. Cobertura y Trazabilidad de Requerimientos Funcionales (`RF-01` a `RF-18`)

| RF | Caso de Prueba Verificado | Nivel |
| :--- | :--- | :--- |
| **RF-01** | Registro exitoso de nuevo comprador y rechazo `409` ante correo duplicado | Unit + E2E |
| **RF-02** | Login válido devuelve JWT firmado; contraseña errónea devuelve `401` | Unit + E2E |
| **RF-03** | Decodificación de rol (`buyer`, `agent`, `admin`) en operaciones protegidas | Unit + Security |
| **RF-04** | Consulta `/api/auth/me` y listado `/api/auth/users` | Unit + E2E |
| **RF-05** | Alta y listado de edificios con pisos totales, etapa constructiva y amenidades | Unit + E2E |
| **RF-06** | Validación de coordenadas GPS (`latitude`, `longitude`) y métricas agregadas del edificio | Unit + E2E |
| **RF-07** | Filtro geoespacial Haversine por radio en km (`lat`, `lng`, `radius_km`) y bounding box | Unit + E2E |
| **RF-08** | Publicación y lectura de consultas/comentarios sobre un edificio | Unit + E2E |
| **RF-09** | Registro de departamento validando `1 <= floor <= total_floors`, torre, orientación y tipología | Unit + E2E |
| **RF-10** | Exactitud de áreas ($m^2$ total, techada, terraza), dormitorios, baños, cocheras y precio | Unit + E2E |
| **RF-11** | Matriz de pisos `/api/catalog/buildings/{id}/floors` ordenada del piso superior al piso 1 | Unit + E2E |
| **RF-12** | Búsqueda multicriterio de departamentos por precio, piso, dormitorios, orientación y distrito | Unit + E2E |
| **RF-13** | Transición de estado comercial (`AVAILABLE` → `RESERVED` → `SOLD`) e impedimento de doble reserva | Unit + E2E |
| **RF-14** | Cálculo financiero exacto del simulador hipotecario y mantenimiento mensual (`/api/sales/quote`) | Unit + E2E |
| **RF-15** | Agendamiento y listado de visitas presenciales/virtuales (`/api/sales/visits`) | Unit + E2E |
| **RF-16** | Creación de reserva bloqueando departamento en `catalog-geo-service` y rechazo `409` si ya está reservado | Unit + E2E |
| **RF-17** | Confirmación de venta definitiva (`SOLD`) y cancelación con liberación de unidad (`AVAILABLE`) | Unit + E2E |
| **RF-18** | Renderizado y disponibilidad de la SPA con mapa Leaflet y consumo de endpoints por Gateway | Build + E2E |
