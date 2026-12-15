# Dominios, Bounded Contexts y Trazabilidad RF — DomusGeo

## 1. Mapa de Bounded Contexts y Propiedad de Datos

| Microservicio | Base de Datos Exclusiva | Tablas Propias | Responsabilidad Principal |
| :--- | :--- | :--- | :--- |
| `auth-service` | `auth_db` | `users` | Identidad, credenciales, JWT y roles (`buyer`, `agent`, `admin`). |
| `catalog-geo-service` | `catalog_geo_db` | `buildings`, `apartments`, `building_inquiries` | Edificios geolocalizados (GPS), matriz de pisos, departamentos internos y consultas del edificio. |
| `sales-service` | `sales_db` | `visits`, `reservations` | Simulador hipotecario, visitas agendadas, reservas y confirmación de ventas. |
| `frontend` | *(Stateless SPA)* | N/A | Mapa interactivo Leaflet, selector visual por pisos, calculadora y panel comercial. |

## 2. Reglas de Aislamiento (Verificadas por `harness/check_boundaries.py`)
- Ningún microservicio importa paquetes Python de otro microservicio hermano.
- Ningún microservicio se conecta a una base de datos distinta a la asignada en `DB_OWNERSHIP`.
- `sales-service` consulta disponibilidad y solicita transiciones de estado (`AVAILABLE` ↔ `RESERVED` → `SOLD`) a `catalog-geo-service` exclusivamente vía HTTP REST (`/api/catalog/apartments/{id}` y `/api/catalog/internal/apartments/{id}/transition`).

## 3. Matriz Completa de Trazabilidad de Requerimientos Funcionales (`RF-01` a `RF-18`)

| RF | Descripción Resumida | Servicio Propietario | Endpoint / Componente |
| :--- | :--- | :--- | :--- |
| **RF-01** | Registro de compradores con hash seguro | `auth-service` | `POST /api/auth/register` |
| **RF-02** | Autenticación y emisión de JWT | `auth-service` | `POST /api/auth/login` |
| **RF-03** | Control de acceso RBAC (`buyer`, `agent`, `admin`) | `auth-service` + todos | Claims JWT + dependencias de autorización |
| **RF-04** | Perfil propio y directorio de usuarios | `auth-service` | `GET /api/auth/me`, `GET /api/auth/users` |
| **RF-05** | Gestión de edificios, pisos totales, etapa y amenidades | `catalog-geo-service` | `GET/POST /api/catalog/buildings`, `GET /api/catalog/buildings/{id}` |
| **RF-06** | Coordenadas GPS (`latitude`, `longitude`) y resumen por edificio | `catalog-geo-service` | Modelo `Building` + validación geodésica |
| **RF-07** | Búsqueda geoespacial por radio Haversine (km) y bounding box | `catalog-geo-service` | `GET /api/catalog/buildings?lat=&lng=&radius_km=` |
| **RF-08** | Consultas y comentarios públicos por edificio | `catalog-geo-service` | `GET/POST /api/catalog/buildings/{id}/inquiries` |
| **RF-09** | Departamentos internos: piso, torre, unidad, orientación, tipología | `catalog-geo-service` | `POST /api/catalog/apartments`, `GET /api/catalog/apartments/{id}` |
| **RF-10** | Áreas ($m^2$ total/techada/terraza), habitaciones, cocheras, precio | `catalog-geo-service` | Modelo `Apartment` + DTO detallado |
| **RF-11** | Matriz arquitectónica de departamentos agrupados por piso | `catalog-geo-service` | `GET /api/catalog/buildings/{id}/floors` |
| **RF-12** | Buscador multicriterio y ordenamiento de departamentos | `catalog-geo-service` | `GET /api/catalog/apartments` |
| **RF-13** | Transición de estado comercial (`AVAILABLE`, `RESERVED`, `SOLD`) | `catalog-geo-service` | `PATCH /api/catalog/apartments/{id}/status` + ruta interna |
| **RF-14** | Simulador de cuota hipotecaria y mantenimiento mensual | `sales-service` | `POST /api/sales/quote` |
| **RF-15** | Agendamiento y consulta de visitas a departamentos | `sales-service` | `GET/POST /api/sales/visits` |
| **RF-16** | Reserva/separación bloqueando departamento vía REST | `sales-service` | `POST /api/sales/reservations` |
| **RF-17** | Consulta de contrato y confirmación/cancelación de venta | `sales-service` | `GET /api/sales/reservations/{id}`, `PATCH .../status` |
| **RF-18** | SPA con Mapa Leaflet + Selector por Pisos + Reserva + Panel | `frontend` | `ExploradorMapa`, `DetalleEdificioPisos`, `PanelVentas` |
