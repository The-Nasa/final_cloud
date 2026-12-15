# Reporte de Evaluación y Pruebas de Seguridad — Pull Request #1 (Línea Base Vulnerable)

- **Proyecto:** `DomusGeo` — Plataforma de Venta de Departamentos con Geolocalización y Matriz por Pisos
- **Rama Evaluada:** `feat/app-and-security-evidence` (Pull Request #1 → `main`)
- **Marco de Referencia:** OWASP API Security Top 10 (2023) + OWASP Top 10 (2021) + CVSS v3.1 + SAST (`ruff --select S` / reglas Bandit)
- **Artefactos Crudos de Evidencia en el Repo:**
  - `security/evidence/pr1-assessment/security_audit_pr1.json`
  - `security/evidence/pr1-assessment/sast_ruff_pr1.txt`
  - `security/evidence/pr1-assessment/01_mapa_geolocalizado.png`
  - `security/evidence/pr1-assessment/02_pisos_y_departamentos.png`
  - `qa/harness_pr1_functional.json`

---

## 0. Evidencia Visual de la Aplicación en Ejecución (Mapa GPS + Pisos y Departamentos)

### Vista 1 — Explorador Geográfico de Edificios (Leaflet + OpenStreetMap + Filtro Haversine)
![Mapa Geolocalizado de Edificios](../security/evidence/pr1-assessment/01_mapa_geolocalizado.png)

### Vista 2 — Radiografía Interna por Pisos, Datos del Departamento y Simulador Hipotecario
![Matriz de Pisos y Ficha Interna del Departamento](../security/evidence/pr1-assessment/02_pisos_y_departamentos.png)

---

## 1. Resumen Ejecutivo

Sobre la versión funcional v1 de **DomusGeo** (100% operativa en sus 18 requerimientos funcionales de geolocalización GPS de edificios, visualización de departamentos por piso/orientación y reservas de venta) se ejecutó el arnés automatizado de auditoría de seguridad (`python harness/run_harness.py --mode security-audit`).

- **Resultado Funcional (Gate 2):** `100% PASS` (16/16 pruebas E2E en Docker y 100% conformidad OpenAPI 3.1).
- **Resultado de Seguridad en Línea Base (PR #1):** Se identificaron y demostraron con evidencia reproducible **6 brechas de seguridad dinámicas (`0/6` controles OWASP cumplidos)** y **2 hallazgos estáticos SAST**, los cuales quedan documentados en este primer Pull Request para su remediación integral en el **Pull Request #2**.

---

## 2. Matriz de Hallazgos Dinámicos — OWASP API Security Top 10 (2023)

| ID | Categoría OWASP | Severidad (CVSS v3.1) | Endpoint Evaluado | Evidencia Reproducible Capturada (`security_audit_pr1.json`) |
| :--- | :--- | :---: | :--- | :--- |
| **SEC-01** | **API1:2023** — Broken Object Level Authorization (BOLA / IDOR) | **ALTA (`8.1`)** | `GET /api/sales/reservations/{id}` | Un comprador autenticado distinto (`buyer_b`) consultó el ID de contrato de `buyer_a` recibiendo **`HTTP 200 OK`** en lugar de `403`, exponiendo PII (`buyer_document`, `buyer_phone` y condiciones financieras). |
| **SEC-02** | **API5:2023** — Broken Function Level Authorization (BFLA) | **ALTA (`7.5`)** | `PATCH /api/catalog/apartments/{id}/status` | Un usuario con rol básico `buyer` pudo alterar directamente el estado de inventario administrativo de un departamento recibiendo **`HTTP 200 OK`** por ausencia de verificación de rol `admin`/`agent`. |
| **SEC-03** | **API3:2023** — Broken Object Property Level Authorization (Mass Assignment) | **ALTA (`8.8`)** | `POST /api/auth/register` y `POST /api/sales/reservations` | Los DTOs iniciales carecen de `ConfigDict(extra="forbid")` y aceptan campos privilegiados desde el cliente (`"role": "admin"`, `"agreed_price_usd"`), respondiendo **`HTTP 201 Created`** con escalada de rol (`privileged_role_accepted: true`). |
| **SEC-04** | **API2 / API4:2023** — Ausencia de Rate Limiting en Autenticación | **MEDIA (`6.5`)** | `POST /api/auth/login` | Ráfaga consecutiva de intentos fallidos sobre `/api/auth/login` respondió `[401, 401, 401, 401, 401, 401, 401]` sin activar **`HTTP 429 Too Many Requests`** ni cabecera `Retry-After`. |
| **SEC-05** | **A03:2021** — Filtros Dinámicos sin Whitelist, Markup sin Sanitizar y Falta de CSP | **ALTA (`7.3`)** | `GET /api/catalog/apartments?sort_by=...` y `POST .../inquiries` | El parámetro `sort_by` acepta cadenas arbitrarias (`HTTP 200` en vez de `422`), los comentarios de edificios almacenan etiquetas `<markup-tag>` sin neutralizar y no se emite cabecera `Content-Security-Policy`. |
| **SEC-06** | **API8:2023** — Security Misconfiguration & Ausencia de WAF | **MEDIA (`6.1`)** | `GET /api/catalog/healthz` (Gateway + Servicios) | Respuesta con `Access-Control-Allow-Origin: *`, ausencia de `X-Content-Type-Options`, `X-Frame-Options` y `Referrer-Policy`, y tráfico expuesto sin capa perimetral WAF ModSecurity CRS. |

---

## 3. Evidencia de Análisis Estático de Seguridad — SAST (`sast_ruff_pr1.txt`)

Ejecución de `ruff check services --select S` sobre el código productivo de los microservicios:

1. **`SAST-01` (`S110` — `try-except-pass`):** `services/auth-service/app/main.py:87` — Captura silenciosa de excepciones sin trazabilidad en logs de seguridad durante inicialización de cuentas.
2. **`SAST-02` (`S104` — `Possible binding to all interfaces`):** `services/auth-service/app/main.py:201` — Bind directo hardcodeado a `0.0.0.0` en lugar de lectura controlada por variable de entorno (`127.0.0.1` por defecto fuera de contenedor).

---

## 4. Reproducción Exacta de las Evidencias

```powershell
cd departamentos
docker compose up -d --build
.\.venv\Scripts\python.exe harness\run_harness.py --mode security-audit --json-out security\evidence\pr1-assessment\security_audit_pr1.json
```

---

## 5. Plan de Mitigación Comprometido para el Pull Request #2 (`fix/security-mitigations`)

1. **Mitigación `SEC-01` (BOLA):** Validación estricta `reservation.buyer_id == claims["sub"]` o rol `admin`/`agent` en `sales-service` (`HTTP 403`).
2. **Mitigación `SEC-02` (BFLA):** Dependencia `require_roles("admin", "agent")` en mutaciones de inventario de `catalog-geo-service` (`HTTP 403`).
3. **Mitigación `SEC-03` (Mass Assignment):** `ConfigDict(extra="forbid")` en todos los esquemas de entrada, eliminación de `role` en registro público y fijación del precio exclusivamente server-side (`HTTP 422`).
4. **Mitigación `SEC-04` (Rate Limiting):** Limitador por ventana deslizante en `/api/auth/login` con respuesta `429 Too Many Requests` + `Retry-After` y protección contra spoofing de `X-Forwarded-For`.
5. **Mitigación `SEC-05` (Whitelist + Sanitización + CSP):** Tipado estricto `Literal[...]` en `sort_by`, rechazo/escape de etiquetas HTML en consultas de edificios y cabecera `Content-Security-Policy`.
6. **Mitigación `SEC-06` + `SAST` + `WAF`:** `SecurityHeadersMiddleware`, CORS por lista blanca explícita, corrección de `S110`/`S104` (`0` alertas SAST) e incorporación de **`owasp/modsecurity-crs:nginx`** en `docker-compose.security.yml`.
