# Resultado de Despliegue en AWS EC2 con HTTPS + WAF (`deploy/DEPLOY_RESULT.md`)

- **Proyecto:** `DomusGeo` — Plataforma de Venta de Departamentos con Geolocalización y Matriz por Pisos
- **Estado de Verificación Remota:** **100% APROBADO (`16/16` pasos E2E + `6/6` controles OWASP + `0` SAST sobre HTTPS real)**

---

## 1. URLs Públicas Verificadas en AWS (`us-east-2`)

| Recurso | URL Pública HTTPS (Let's Encrypt TLS vía Caddy) | Estado |
| :--- | :--- | :---: |
| **Aplicación Web (Mapa GPS + Pisos & Departamentos)** | **https://18-216-95-189.sslip.io** | `200 OK` |
| **API Catálogo de Edificios Geolocalizados** | **https://18-216-95-189.sslip.io/api/catalog/buildings** | `200 OK` |
| **Readiness `auth-service`** | **https://18-216-95-189.sslip.io/api/auth/readyz** | `200 OK` |
| **Readiness `catalog-geo-service`** | **https://18-216-95-189.sslip.io/api/catalog/readyz** | `200 OK` |
| **Readiness `sales-service`** | **https://18-216-95-189.sslip.io/api/sales/readyz** | `200 OK` |

---

## 2. Infraestructura Aprovisionada con Terraform (`infra/terraform/`)

| Parámetro | Valor |
| :--- | :--- |
| **Región AWS / Perfil** | `us-east-2` (`eks-admin`) |
| **ID de Instancia EC2** | `i-031b0bb2151408cc2` (`t3.small`, Ubuntu 24.04 LTS Noble, IMDSv2 obligatorio, EBS GP3 cifrado) |
| **IP Pública / Dominio TLS** | `18.216.95.189` → `18-216-95-189.sslip.io` |
| **Cadena de Tráfico en Nube** | `Caddy TLS (443)` → `OWASP ModSecurity CRS WAF (:8080)` → `Nginx API Gateway (:80)` → `SPA + 3 Microservicios + PostgreSQL 16` |
| **Evidencia JSON Remota** | `security/evidence/pr2-mitigated/aws_https_security_gate.json` |

---

## 3. Runbook de Operación y Limpieza a Costo Cero

**Re-desplegar / Actualizar en AWS:**
```powershell
cd departamentos
powershell -ExecutionPolicy Bypass -File .\infra\up.ps1
```

**Destruir toda la infraestructura AWS al terminar la presentación (Costo `\$0.00`):**
```powershell
cd departamentos
powershell -ExecutionPolicy Bypass -File .\infra\destroy.ps1
```
