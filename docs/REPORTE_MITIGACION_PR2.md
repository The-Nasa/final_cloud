# Reporte de Mitigación de Vulnerabilidades y Retest — Pull Request #2 (Defensa en Profundidad)

- **Proyecto:** `DomusGeo` — Plataforma de Venta de Departamentos con Geolocalización y Matriz por Pisos
- **Rama de Solución:** `fix/security-mitigations` (Pull Request #2 → `main`)
- **Comando de Certificación:** `python harness/run_harness.py --mode security-gate`
- **Resultado del Security Gate:** **100% PASS (`6 / 6` controles OWASP aprobados · `0` alertas SAST · `16 / 16` pasos E2E operativos detrás del WAF)**
- **Artefactos de Evidencia en el Repo:**
  - `security/evidence/pr2-mitigated/security_retest_pr2.json`
  - `security/evidence/pr2-mitigated/sast_ruff_pr2.txt`
  - `docker-compose.security.yml` y `security/waf/` (`owasp/modsecurity-crs:nginx`)

---

## 1. Comparativa Ejecutiva: Antes (PR #1) vs. Después (PR #2)

| ID | Vulnerabilidad / Control OWASP | Estado PR #1 (`security-audit`) | Estado PR #2 (`security-gate`) | Solución Implementada |
| :--- | :--- | :---: | :---: | :--- |
| **SEC-01** | `API1:2023` — BOLA / IDOR en Contratos de Reserva | **VULNERABLE** (`HTTP 200`, PII expuesta) | **MITIGADO (`HTTP 403`)** | Validación estricta de titularidad `res.buyer_id == claims["sub"]` (salvo rol `admin`/`agent`) en `sales-service`. |
| **SEC-02** | `API5:2023` — BFLA en Inventario de Departamentos | **VULNERABLE** (`HTTP 200` para rol `buyer`) | **MITIGADO (`HTTP 403`)** | Dependencia `require_staff_role` exigiendo claims JWT firmados con rol `admin` o `agent` en `catalog-geo-service`. |
| **SEC-03** | `API3:2023` — Mass Assignment (Escalada de Rol y Precio) | **VULNERABLE** (`HTTP 201`, `role="admin"`) | **MITIGADO (`HTTP 422`)** | `ConfigDict(extra="forbid")` en todos los DTOs, eliminación de `role` en registro público y fijación del precio exclusivamente server-side. |
| **SEC-04** | `API2 / API4:2023` — Fuerza Bruta / Sin Rate Limiting | **VULNERABLE** (`7 × HTTP 401`) | **MITIGADO (`HTTP 429` + `Retry-After`)** | `LoginRateLimiter` por ventana deslizante (`5` intentos / `60s`) con protección anti-spoofing `TRUSTED_PROXY_HEADERS=false`. |
| **SEC-05** | `A03:2021` — Filtros sin Whitelist, Markup HTML y Falta de CSP | **VULNERABLE** (`HTTP 200`, markup crudo, sin CSP) | **MITIGADO (`HTTP 422` + `CSP`)** | Whitelist tipada `Literal[...]` en `sort_by`, validador de texto plano rechazando `<`/`>` en consultas de edificio y cabecera `Content-Security-Policy`. |
| **SEC-06** | `API8:2023` — Misconfiguration, Headers, CORS `*` y WAF | **VULNERABLE** (`ACAO: *`, sin headers, sin WAF) | **MITIGADO (`PASS`)** | `SecurityHeadersMiddleware` (`nosniff`, `DENY`, `Referrer-Policy`, `Permissions-Policy`), CORS restringido por lista blanca y proxy WAF **OWASP ModSecurity CRS v4**. |
| **SAST** | `ruff check services --select S` (`S110`, `S104`) | **2 Hallazgos** (`auth-service`) | **0 Hallazgos (`All checks passed!`)** | Registro estructurado de excepciones con `logging` y bind parametrizado por entorno (`127.0.0.1` por defecto fuera de contenedor). |

---

## 2. Arquitectura de Defensa en Profundidad Desplegada

```text
[ Cliente / Internet HTTPS ]
             │
             ▼
[ Capa 1: Caddy TLS Automático (AWS EC2 Let's Encrypt sslip.io) ]
             │
             ▼
[ Capa 2: WAF Perimetral (owasp/modsecurity-crs:nginx — OWASP CRS v4) ]
   ├── Bloquea vectores de inyección y escáneres con 403 ProblemDetails (RFC 9457)
   └── Preserva Authorization y X-Correlation-ID para interoperabilidad REST
             │
             ▼
[ Capa 3: Gateway Nginx + Hardening Interno en Microservicios FastAPI ]
   ├── Ownership anti-BOLA (SEC-01) y RBAC por rol (SEC-02)
   ├── DTOs estrictos extra="forbid" y precios server-side (SEC-03)
   ├── Rate Limiting 429 + Retry-After (SEC-04)
   └── Whitelists tipadas, validación de texto plano, CSP y Security Headers (SEC-05/06)
```

---

## 3. Reproducción Exacta del Retest

```powershell
cd departamentos
docker compose -f docker-compose.yml -f docker-compose.security.yml up -d --build
.\.venv\Scripts\python.exe harness\run_harness.py --mode security-gate
```
