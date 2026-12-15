# Especificación de Evaluación y Verificación de Seguridad (`SEC-01` a `SEC-06`)

## 1. Objetivo
Definir criterios reproducibles y automatizados mediante `harness/security_compliance.py` para:
1. **Evidenciar vulnerabilidades en la línea base funcional (Pull Request #1 — `--mode security-audit`):** documentar hallazgos de análisis estático (SAST) y pruebas de controles OWASP API Security Top 10 con calificación CVSS v3.1.
2. **Certificar la mitigación integral (Pull Request #2 — `--mode security-gate`):** exigir que los 6 controles defensivos y el análisis SAST aprueben al 100% junto con el WAF perimetral ModSecurity CRS.

## 2. Catálogo de Verificaciones Automatizadas

| Control | Categoría OWASP | Verificación Automatizada | Resultado Esperado en PR #2 (`security-gate`) |
| :--- | :--- | :--- | :--- |
| **SEC-01** | `API1:2023` BOLA / IDOR | Comprador B consulta `GET /api/sales/reservations/{id_A}` perteneciente al Comprador A. | Rechazo `403 Forbidden` (aislamiento por propietario). |
| **SEC-02** | `API5:2023` BFLA | Usuario con rol `buyer` intenta modificar estado de inventario `PATCH /api/catalog/apartments/{id}/status`. | Rechazo `403 Forbidden` (solo `agent` o `admin`). |
| **SEC-03** | `API3:2023` Mass Assignment | Envío de atributos no autorizados (`role`, `agreed_price_usd`, campos extra) en registro y reserva. | Rechazo `422 Unprocessable Entity` (`extra="forbid"`) y precio fijado en servidor. |
| **SEC-04** | `API2/API4:2023` Rate Limiting | Superación del umbral configurado de intentos consecutivos en `POST /api/auth/login`. | Rechazo `429 Too Many Requests` con cabecera `Retry-After`. |
| **SEC-05** | `A03:2021` Input Whitelist & Sanitización | Criterio `sort_by` fuera de lista blanca en búsqueda y caracteres/etiquetas HTML en consultas de edificio. | Rechazo `422` ante `sort_by` inválido, texto sanitizado y `Content-Security-Policy` activa. |
| **SEC-06** | `API8:2023` Hardening, SAST & WAF | Inspección de Security Headers, CORS restrictivo, `ruff check services --select S` y configuración WAF CRS. | Headers presentes, CORS sin comodín `*`, `0` hallazgos SAST y WAF operativo. |
