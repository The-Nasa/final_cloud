"""Defensive OWASP API Security Top 10 Compliance & SAST Auditor for DomusGeo.

Evaluates defensive security controls (SEC-01..SEC-06) using benign test accounts
and static code analysis (`ruff --select S`), generating structured evidence for:
  - Pull Request #1 (`--expect-baseline`): records baseline control gaps & SAST findings.
  - Pull Request #2 (`--require-secure`): enforces 100% control compliance & 0 SAST alerts.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080").rstrip("/")


def _find_python() -> str:
    for candidate in (
        ROOT / ".venv" / "Scripts" / "python.exe",
        ROOT / ".venv" / "bin" / "python",
        ROOT.parent / "challenge" / ".venv" / "Scripts" / "python.exe",
    ):
        if candidate.exists():
            return str(candidate)
    return sys.executable


def run_sast_scan(root: Path = ROOT) -> dict:
    py_exe = _find_python()
    proc = subprocess.run(
        [
            py_exe,
            "-m",
            "ruff",
            "check",
            "services",
            "--select",
            "S",
            "--exclude",
            "**/tests/**,services/_template/**,**/node_modules/**",
            "--output-format",
            "json",
        ],
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=60,
    )
    findings: list[dict] = []
    raw_stdout = proc.stdout.strip()
    if raw_stdout.startswith("["):
        try:
            parsed = json.loads(raw_stdout)
            for item in parsed:
                rel_file = Path(item.get("filename", "")).resolve().relative_to(root.resolve()).as_posix()
                findings.append({
                    "code": item.get("code"),
                    "message": item.get("message"),
                    "file": rel_file,
                    "line": (item.get("location") or {}).get("row", 0),
                })
        except Exception:
            pass
    return {
        "tool": "ruff --select S (Bandit SAST rules)",
        "passed": proc.returncode == 0 and len(findings) == 0,
        "findings_count": len(findings),
        "findings": findings,
    }


def _register_and_login(client: httpx.Client, label: str) -> tuple[dict, str]:
    email = f"sec.{label}.{uuid.uuid4().hex[:7]}@domusgeo.pe"
    password = "AuditUserPass!2026"
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": f"Auditor {label.upper()}",
            "email": email,
            "phone": "+51988777666",
            "document_id": "45678912",
            "password": password,
        },
    )
    reg.raise_for_status()
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    login.raise_for_status()
    return reg.json(), login.json()["access_token"]


def run_dynamic_compliance(base_url: str = BASE_URL, root: Path = ROOT) -> list[dict]:
    controls: list[dict] = []

    with httpx.Client(base_url=base_url, timeout=20.0) as client:
        user_a, token_a = _register_and_login(client, "buyer_a")
        _, token_b = _register_and_login(client, "buyer_b")
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        apts = client.get("/api/catalog/apartments", params={"status": "AVAILABLE"}).json()
        if not apts:
            raise RuntimeError("No hay departamentos AVAILABLE para ejecutar verificación de seguridad.")
        apt_for_bola = apts[0]

        # Create legitimate reservation owned by Buyer A
        res_a_resp = client.post(
            "/api/sales/reservations",
            headers=headers_a,
            json={
                "apartment_id": apt_for_bola["id"],
                "reservation_fee_usd": 1200.0,
                "financing_years": 20,
                "down_payment_pct": 20.0,
                "notes": "Reserva legítima del Comprador A para control de ownership.",
            },
        )
        res_a_resp.raise_for_status()
        res_a = res_a_resp.json()

        # SEC-01: OWASP API1:2023 — BOLA / IDOR ownership check
        bola_resp = client.get(f"/api/sales/reservations/{res_a['id']}", headers=headers_b)
        bola_body = bola_resp.json() if "application/json" in bola_resp.headers.get("content-type", "") else {}
        pii_leaked = bola_resp.status_code == 200 and bool(bola_body.get("buyer_document"))
        controls.append({
            "id": "SEC-01",
            "owasp": "API1:2023 - Broken Object Level Authorization (BOLA/IDOR)",
            "cvss_v31": 8.1,
            "severity": "HIGH",
            "endpoint": f"GET /api/sales/reservations/{res_a['id']}",
            "expected_status": 403,
            "actual_status": bola_resp.status_code,
            "pii_exposed_to_other_buyer": pii_leaked,
            "passed": bola_resp.status_code == 403 and not pii_leaked,
            "evidence": (
                "Control ownership activo: acceso cruzado bloqueado con 403 Forbidden."
                if bola_resp.status_code == 403
                else f"BRECHA DETECTADA: Comprador B accedió al contrato privado de Comprador A (HTTP {bola_resp.status_code}, PII expuesta={pii_leaked})."
            ),
        })

        # SEC-02: OWASP API5:2023 — BFLA role enforcement on apartment status mutation
        bfla_resp = client.patch(
            f"/api/catalog/apartments/{apt_for_bola['id']}/status",
            headers=headers_b,
            json={"status": "RESERVED"},
        )
        controls.append({
            "id": "SEC-02",
            "owasp": "API5:2023 - Broken Function Level Authorization (BFLA)",
            "cvss_v31": 7.5,
            "severity": "HIGH",
            "endpoint": f"PATCH /api/catalog/apartments/{apt_for_bola['id']}/status",
            "expected_status": 403,
            "actual_status": bfla_resp.status_code,
            "passed": bfla_resp.status_code == 403,
            "evidence": (
                "RBAC activo: rol 'buyer' rechazado con 403 Forbidden en mutación de inventario."
                if bfla_resp.status_code == 403
                else f"BRECHA DETECTADA: Usuario con rol 'buyer' modificó estado de inventario administrativo (HTTP {bfla_resp.status_code})."
            ),
        })

        # SEC-03: OWASP API3:2023 — Mass Assignment & Schema Strictness (extra="forbid" + server-side pricing)
        mass_email = f"sec.mass.{uuid.uuid4().hex[:7]}@domusgeo.pe"
        mass_resp = client.post(
            "/api/auth/register",
            json={
                "full_name": "Verificación Esquema",
                "email": mass_email,
                "phone": "+51977666555",
                "document_id": "41223344",
                "password": "AuditUserPass!2026",
                "role": "admin",
                "unexpected_attribute": "schema_strictness_check",
            },
        )
        role_elevated = mass_resp.status_code == 201 and mass_resp.json().get("role") == "admin"
        controls.append({
            "id": "SEC-03",
            "owasp": "API3:2023 - Broken Object Property Level Authorization (Mass Assignment)",
            "cvss_v31": 8.8,
            "severity": "HIGH",
            "endpoint": "POST /api/auth/register",
            "expected_status": 422,
            "actual_status": mass_resp.status_code,
            "privileged_role_accepted": role_elevated,
            "passed": mass_resp.status_code == 422 and not role_elevated,
            "evidence": (
                "DTO estricto (extra='forbid'): propiedades privilegiadas/no declaradas rechazadas con 422."
                if mass_resp.status_code == 422
                else f"BRECHA DETECTADA: Endpoint aceptó atributos privilegiados/extra sin rechazar (HTTP {mass_resp.status_code}, rol_admin={role_elevated})."
            ),
        })

        # SEC-04: OWASP API2/API4:2023 — Authentication Rate Limiting (429 + Retry-After)
        rl_statuses: list[int] = []
        has_retry_after = False
        rl_target = f"ratelimit.{uuid.uuid4().hex[:6]}@domusgeo.pe"
        for _ in range(7):
            r_rl = client.post("/api/auth/login", json={"email": rl_target, "password": "IncorrectPassword123"})
            rl_statuses.append(r_rl.status_code)
            if r_rl.status_code == 429 and r_rl.headers.get("retry-after"):
                has_retry_after = True
                break
        rl_passed = (429 in rl_statuses) and has_retry_after
        controls.append({
            "id": "SEC-04",
            "owasp": "API2/API4:2023 - Unrestricted Login Attempts / Missing Rate Limiting",
            "cvss_v31": 6.5,
            "severity": "MEDIUM",
            "endpoint": "POST /api/auth/login",
            "expected_status": 429,
            "observed_statuses": rl_statuses,
            "retry_after_header": has_retry_after,
            "passed": rl_passed,
            "evidence": (
                f"Rate limiting activo: bloqueo 429 Too Many Requests con cabecera Retry-After (secuencia={rl_statuses})."
                if rl_passed
                else f"BRECHA DETECTADA: 7 intentos fallidos consecutivos sin control de tasa 429 (secuencia={rl_statuses})."
            ),
        })

        # SEC-05: OWASP A03:2021 — Whitelisted Sort Parameters & Plain-Text Inquiry Validation + CSP
        sort_resp = client.get("/api/catalog/apartments", params={"sort_by": "unlisted_sort_expression"})
        csp_header = sort_resp.headers.get("content-security-policy", "")
        buildings = client.get("/api/catalog/buildings").json()
        inq_resp = client.post(
            f"/api/catalog/buildings/{buildings[0]['id']}/inquiries",
            json={
                "author_name": "Auditor Formato",
                "author_email": "auditor@domusgeo.pe",
                "comment": "Consulta con etiqueta <markup-tag> no permitida en texto plano",
            },
        )
        raw_markup_stored = inq_resp.status_code == 201 and "<markup-tag>" in (inq_resp.json().get("comment") or "")
        sec05_passed = (sort_resp.status_code == 422) and bool(csp_header) and not raw_markup_stored
        controls.append({
            "id": "SEC-05",
            "owasp": "A03:2021 - Unvalidated Dynamic Filter & Unsanitized Markup / Missing CSP",
            "cvss_v31": 7.3,
            "severity": "HIGH",
            "endpoint": "GET /api/catalog/apartments?sort_by=... & POST /api/catalog/buildings/{id}/inquiries",
            "sort_whitelist_status": sort_resp.status_code,
            "csp_present": bool(csp_header),
            "raw_markup_stored": raw_markup_stored,
            "passed": sec05_passed,
            "evidence": (
                "Whitelist tipada activa (422), etiquetas HTML neutralizadas/rechazadas y Content-Security-Policy presente."
                if sec05_passed
                else f"BRECHA DETECTADA: sort_by no restringido (HTTP {sort_resp.status_code}), CSP presente={bool(csp_header)}, markup sin sanitizar={raw_markup_stored}."
            ),
        })

        # SEC-06: OWASP API8:2023 — Security Headers, Restrictive CORS & WAF Configuration
        hdr_resp = client.get("/api/catalog/healthz", headers={"Origin": "https://untrusted-origin.example"})
        xcto = hdr_resp.headers.get("x-content-type-options", "")
        xfo = hdr_resp.headers.get("x-frame-options", "")
        refp = hdr_resp.headers.get("referrer-policy", "")
        acao = hdr_resp.headers.get("access-control-allow-origin", "")
        waf_configured = (root / "docker-compose.security.yml").exists() and (root / "security" / "waf" / "default.conf.template").exists()
        headers_ok = (xcto.lower() == "nosniff") and (xfo.upper() in {"DENY", "SAMEORIGIN"}) and bool(refp)
        cors_ok = acao not in {"*", "https://untrusted-origin.example"}
        sec06_passed = headers_ok and cors_ok and waf_configured
        controls.append({
            "id": "SEC-06",
            "owasp": "API8:2023 - Security Misconfiguration (Headers, Wildcard CORS & Perimeter WAF)",
            "cvss_v31": 6.1,
            "severity": "MEDIUM",
            "endpoint": "GET /api/catalog/healthz",
            "headers_observed": {
                "x-content-type-options": xcto,
                "x-frame-options": xfo,
                "referrer-policy": refp,
                "access-control-allow-origin": acao,
            },
            "waf_overlay_present": waf_configured,
            "passed": sec06_passed,
            "evidence": (
                "Hardening HTTP completo (nosniff, DENY, Referrer-Policy), CORS restringido y WAF ModSecurity configurado."
                if sec06_passed
                else f"BRECHA DETECTADA: Headers OK={headers_ok}, CORS seguro={cors_ok} (ACAO='{acao}'), WAF configurado={waf_configured}."
            ),
        })

    return controls


def run_security_evaluation(
    root: Path = ROOT,
    base_url: str = BASE_URL,
    require_secure: bool = False,
    json_out: str | None = None,
) -> dict:
    sast = run_sast_scan(root)
    controls = run_dynamic_compliance(base_url=base_url, root=root)
    passed_controls = sum(1 for c in controls if c["passed"])
    failed_controls = len(controls) - passed_controls

    all_secure = sast["passed"] and failed_controls == 0
    gate_passed = all_secure if require_secure else True

    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "mode": "security-gate (PR #2)" if require_secure else "security-audit (PR #1)",
        "all_controls_mitigated": all_secure,
        "gate_passed": gate_passed,
        "summary": {
            "controls_total": len(controls),
            "controls_passed": passed_controls,
            "controls_failed": failed_controls,
            "sast_findings": sast["findings_count"],
        },
        "sast": sast,
        "controls": controls,
    }

    if json_out:
        out_file = root / json_out
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditor OWASP API Top 10 & SAST para DomusGeo")
    parser.add_argument("--require-secure", action="store_true", help="Exige 0 hallazgos para aprobar Gate 3B (PR #2)")
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    report = run_security_evaluation(require_secure=args.require_secure, json_out=args.json_out)
    s = report["summary"]
    print(
        f"[HARNESS:SECURITY] ({report['mode']}) — Controles aprobados: {s['controls_passed']}/{s['controls_total']} | "
        f"Alertas SAST: {s['sast_findings']}"
    )
    for c in report["controls"]:
        tag = "PASS" if c["passed"] else "VULNERABLE"
        print(f"  [{tag}] {c['id']} ({c['owasp']}): {c['evidence']}")
    return 0 if report["gate_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
