# DomusGeo — Spec-Driven Software Factory & DevSecOps Harness

Este repositorio implementa **DomusGeo**, una aplicación Cloud-Native de venta de departamentos con **geolocalización de edificios** y **gestión detallada de unidades internas por piso, torre y orientación**, gobernada de punta a punta mediante **Spec-Driven Development (SDD)** y un **Arnés Determinista de Verificación Funcional y de Seguridad (DevSecOps)**.

## Arquitectura de Agentes y Roles del Arnés

1. **`spec-architect`**: Descompone `funcionalidades.md` en especificaciones modulares (`specs/00-overview/`, `specs/01-services/<svc>/`, `specs/02-qa/`) con contratos ejecutables **OpenAPI 3.1** y checklists trazables (`specs/03-tasks/*.tasks.md`).
2. **`service-builder`**: Construye cada microservicio backend (`auth-service`, `catalog-geo-service`, `sales-service`) siguiendo `services/_template/`, respetando su contrato `openapi.yaml` y su base de datos PostgreSQL aislada (*Database-per-Service*).
3. **`frontend-builder`**: Construye la SPA en `services/frontend/` (React 18 + Vite + Tailwind + **Leaflet / OpenStreetMap**) con explorador geográfico interactivo y matriz visual de departamentos por piso dentro de cada edificio.
4. **`qa-security-harness`**: Ejecuta `python harness/run_harness.py` validando contratos OpenAPI, aislamiento entre microservicios, ausencia de secretos expuestos, pruebas unitarias, flujo E2E en Docker, análisis estático SAST (`ruff --select S`) y cumplimiento de controles OWASP API Security Top 10.
5. **`cloud-deployer`**: Aprovisiona y despliega el ecosistema unificado en **AWS EC2 con HTTPS automático (`Terraform + Docker Compose + Caddy sslip.io`)**.

## Reglas Inquebrantables del Arnés (Gates)

- **Gate 1 — Spec-Driven First (`--mode specs`):** Ningún microservicio ni pantalla se construye sin contratos OpenAPI 3.1 válidos, trazabilidad completa de `RF-01..RF-18` y tableros de tareas en `specs/03-tasks/`.
- **Gate 2 — Conformidad Funcional y Aislamiento (`--mode full`):** Cero imports cruzados entre microservicios, 100% de rutas alineadas entre FastAPI y `openapi.yaml`, pruebas unitarias en verde y flujo E2E en Docker (`Login -> Mapa GPS -> Edificio -> Piso/Departamento -> Cotización y Reserva`) pasando al 100%.
- **Gate 3A — Evaluación y Evidencias de Seguridad (`--mode security-audit`, Pull Request #1):** Ejecución reproducible de pruebas de seguridad (SAST + verificación de controles OWASP API Top 10: BOLA/IDOR, BFLA, Mass Assignment, Rate Limiting, Validación/CSP y Security Headers/CORS) generando evidencias estructuradas en `security/evidence/pr1-assessment/` y `docs/REPORTE_SEGURIDAD_PR1.md`.
- **Gate 3B — Mitigación en Profundidad + WAF + AWS (`--mode security-gate`, Pull Request #2):** 100% de vulnerabilidades mitigadas en código (`0` hallazgos SAST, `100%` controles OWASP aprobados), defensa perimetral activa con **OWASP ModSecurity CRS (`owasp/modsecurity-crs:nginx`)** sin romper el flujo E2E, evidencias comparativas en `security/evidence/pr2-mitigated/` y despliegue HTTPS verificado en AWS EC2.
