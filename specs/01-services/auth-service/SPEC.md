# Especificación del Microservicio — `auth-service`

## 1. Propósito
Gestiona el ciclo de vida de usuarios de **DomusGeo** (`RF-01..RF-04`), autenticación con contraseña hasheada (`bcrypt`), emisión de tokens JWT firmados y consulta de perfiles según rol (`buyer`, `agent`, `admin`).

## 2. Reglas de Negocio
- El correo electrónico se normaliza a minúsculas y es único en `auth_db`.
- Roles soportados:
  - `buyer`: cliente interesado en cotizar, agendar visitas y reservar departamentos.
  - `agent`: asesor inmobiliario autorizado a gestionar inventario, visitas y reservas.
  - `admin`: administrador general de edificios, departamentos, ventas y usuarios.
- Al arrancar, el servicio garantiza de forma idempotente cuentas semilla demo (`admin@domusgeo.pe`, `asesor@domusgeo.pe`, `comprador@domusgeo.pe`) con contraseñas configurables por entorno para pruebas E2E y demostración.

## 3. Endpoints Expuestos
- `GET /healthz` y `GET /api/auth/healthz`: sonda de vida (`200 OK`).
- `GET /readyz` y `GET /api/auth/readyz`: sonda de disponibilidad verificando conexión SQL (`200 OK`).
- `POST /api/auth/register`: registro público de comprador (`201 Created`).
- `POST /api/auth/login`: autenticación y entrega de `access_token` JWT (`200 OK`).
- `GET /api/auth/me`: datos del usuario autenticado (`200 OK`).
- `GET /api/auth/users`: listado de usuarios registrados para gestión (`200 OK`).
