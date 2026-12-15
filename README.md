# DomusGeo — Venta de Departamentos con Geolocalización, Arnés SDD y DevSecOps

Aplicación Cloud-Native en microservicios para la venta de departamentos con **mapa geográfico interactivo de edificios** y **exploración interna de departamentos por piso, torre, orientación y metraje**, desarrollada mediante **Spec-Driven Development (SDD) + Harness Engineering**, auditada con **pruebas de seguridad automatizadas (PR #1)** y blindada con **mitigación en profundidad + WAF OWASP ModSecurity CRS + despliegue en AWS EC2 HTTPS (PR #2)**.

## Arquitectura General

- **`services/auth-service`**: Autenticación JWT, gestión de usuarios y RBAC (`buyer`, `agent`, `admin`).
- **`services/catalog-geo-service`**: Edificios geolocalizados (`latitude`, `longitude`, filtro Haversine por radio km y bounding box) + inventario interno de departamentos por piso, torre, orientación, tipología y áreas ($m^2$).
- **`services/sales-service`**: Simulador hipotecario, agendamiento de visitas, reservas/separaciones y confirmación de ventas coordinadas vía REST.
- **`services/frontend`**: SPA en React 18 + Vite + Tailwind CSS + **Leaflet (OpenStreetMap)** con vista de mapa interactivo y matriz arquitectónica piso por piso.
- **`harness/`**: Arnés determinista para validación de specs OpenAPI 3.1, aislamiento entre servicios, pruebas unitarias, E2E en Docker y verificación de seguridad OWASP / SAST.
- **`security/`**: Configuración del WAF `owasp/modsecurity-crs:nginx` y evidencias comparativas (`pr1-assessment/` vs `pr2-mitigated/`).
- **`infra/`**: IaC con Terraform + Docker Compose + Caddy HTTPS (`sslip.io`) para despliegue en AWS EC2.

## Vistas de la Aplicación (Mapa Geográfico + Departamentos por Piso)

| Mapa Interactivo GPS (Leaflet + Haversine) | Radiografía Interna por Pisos y Cotizador |
| :---: | :---: |
| ![Mapa GPS](security/evidence/pr1-assessment/01_mapa_geolocalizado.png) | ![Pisos y Departamentos](security/evidence/pr1-assessment/02_pisos_y_departamentos.png) |

## Flujo de Entrega en Dos Pull Requests

1. **Pull Request #1 (`feat/app-and-security-evidence` → `main`):** Construcción completa guiada por specs + arnés funcional al 100% + ejecución y evidencias de las pruebas de seguridad sobre la línea base inicial (`docs/REPORTE_SEGURIDAD_PR1.md`).
2. **Pull Request #2 (`fix/security-mitigations` → `main`):** Mitigación integral de las vulnerabilidades en código + activación del WAF OWASP CRS + retest al 100% en el Security Gate (`docs/REPORTE_MITIGACION_PR2.md`) + despliegue verificado en AWS EC2 HTTPS.
