# Modelo de Seguridad y Estrategia DevSecOps en Dos Pull Requests

## 1. Enfoque DevSecOps
El proyecto estructura su ciclo de aseguramiento en dos entregas verificables mediante `harness/run_harness.py`:

1. **Pull Request #1 (`--mode security-audit`):** Evalúa la línea base funcional de la aplicación mediante **análisis estático (SAST con `ruff --select S`)** y una **suite automatizada de verificación de controles OWASP API Security Top 10 (2023)**, registrando evidencias trazables de las brechas detectadas sin afectar las capacidades de negocio.
2. **Pull Request #2 (`--mode security-gate`):** Aplica defensa en profundidad (remediación en código, validación estricta de esquemas, RBAC/ownership, rate limiting, cabeceras de seguridad y **WAF perimetral OWASP ModSecurity CRS**) exigiendo **100% de controles aprobados y 0 alertas SAST**.

## 2. Controles OWASP Evaluados (`SEC-01` a `SEC-06`)

- **SEC-01 (`OWASP API1:2023` — Prevención BOLA/IDOR):** Verificación obligatoria de propiedad (`reservation.buyer_id == current_user.id`) o rol autorizado (`agent`, `admin`) al consultar contratos de reserva individuales.
- **SEC-02 (`OWASP API5:2023` — Prevención BFLA):** Restricción estricta por rol (`admin`, `agent`) en mutaciones administrativas de edificios, inventario de departamentos y confirmación/cancelación de ventas.
- **SEC-03 (`OWASP API3:2023` — Prevención Mass Assignment):** `ConfigDict(extra="forbid")` en todos los DTOs de entrada, prohibición de auto-asignación de rol en registro y cálculo del precio oficial del departamento exclusivamente en servidor desde `catalog-geo-service`.
- **SEC-04 (`OWASP API2/API4:2023` — Rate Limiting y Anti-Brute-Force):** Límite de intentos por ventana temporal en autenticación (`429 Too Many Requests` + cabecera `Retry-After`) ignorando `X-Forwarded-For` no confiable (`TRUSTED_PROXY_HEADERS=false`).
- **SEC-05 (`OWASP A03:2021` — Whitelisting de Filtros y Sanitización/CSP):** Lista blanca tipada en criterios de ordenamiento (`Literal[...]`), consultas ORM parametrizadas, validación/sanitización de texto en consultas de edificios y política `Content-Security-Policy`.
- **SEC-06 (`OWASP API8:2023` — Hardening HTTP, SAST Limpio y WAF):** Cabeceras `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, CORS con orígenes explícitos, `0` hallazgos en `ruff check services --select S` y proxy WAF `owasp/modsecurity-crs:nginx`.
