# Integración API del Frontend — `frontend`

Toda comunicación de la SPA utiliza rutas relativas a través del Gateway unificado (`/api/...`), garantizando compatibilidad idéntica en Docker local (`http://localhost:8080`), detrás del WAF ModSecurity y en AWS EC2 HTTPS (`https://<ip>.sslip.io`):

- Autenticación: `POST /api/auth/login`, `POST /api/auth/register`, `GET /api/auth/me`
- Edificios y GPS: `GET /api/catalog/buildings`, `POST /api/catalog/buildings`, `GET /api/catalog/buildings/{id}`, `GET /api/catalog/buildings/{id}/floors`, `GET/POST /api/catalog/buildings/{id}/inquiries`
- Departamentos: `GET /api/catalog/apartments`, `POST /api/catalog/apartments`, `GET /api/catalog/apartments/{id}`, `PATCH /api/catalog/apartments/{id}/status`
- Ventas y Cotizaciones: `POST /api/sales/quote`, `GET/POST /api/sales/visits`, `GET/POST /api/sales/reservations`, `GET /api/sales/reservations/{id}`, `PATCH /api/sales/reservations/{id}/status`
