"""Harness Check: OpenAPI 3.1 Spec Validator & Live FastAPI Contract Conformance."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}
PARAM_RE = re.compile(r"\{[^}]+\}")


def _normalize_path(path: str) -> str:
    normalized = PARAM_RE.sub("{}", path.strip())
    if normalized != "/" and normalized.endswith("/"):
        normalized = normalized[:-1]
    return normalized


def _extract_operations(spec_dict: dict) -> set[tuple[str, str]]:
    ops: set[tuple[str, str]] = set()
    for path, methods in (spec_dict.get("paths") or {}).items():
        if not isinstance(methods, dict):
            continue
        for method in methods:
            m = method.lower()
            if m in HTTP_METHODS:
                ops.add((m.upper(), _normalize_path(path)))
    return ops


def _find_service_python(service_dir: Path) -> str:
    candidates = [
        service_dir / ".venv" / "Scripts" / "python.exe",
        service_dir / ".venv" / "bin" / "python",
        ROOT / ".venv" / "Scripts" / "python.exe",
        ROOT / ".venv" / "bin" / "python",
        ROOT.parent / "challenge" / ".venv" / "Scripts" / "python.exe",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return sys.executable


def _extract_live_openapi(service_dir: Path) -> tuple[dict | None, str | None]:
    python_exe = _find_service_python(service_dir)
    code = (
        "import json, os; "
        "os.environ.setdefault('DATABASE_URL', 'sqlite:///:memory:'); "
        "os.environ.setdefault('JWT_SECRET_KEY', 'harness-contract-check-secret-0123456789'); "
        "os.environ.setdefault('INTERNAL_SERVICE_TOKEN', 'harness-internal-token'); "
        "from app.main import app; "
        "print(json.dumps(app.openapi()))"
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(service_dir)
    proc = subprocess.run(
        [python_exe, "-c", code],
        cwd=str(service_dir),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        return None, (proc.stderr or proc.stdout).strip()[-1000:]
    try:
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        return json.loads(lines[-1]), None
    except Exception as exc:
        return None, f"No se pudo parsear app.openapi(): {exc}"


def run_check(root: Path = ROOT, compare_code: bool = False) -> dict:
    services_spec_root = root / "specs" / "01-services"
    if not services_spec_root.exists():
        return {"check": "openapi", "passed": False, "errors": ["Falta directorio specs/01-services/"], "services": []}

    spec_files = sorted(services_spec_root.glob("*/openapi.yaml"))
    if not spec_files:
        return {"check": "openapi", "passed": False, "errors": ["No se encontraron openapi.yaml"], "services": []}

    service_results: list[dict] = []
    all_errors: list[str] = []

    for spec_path in spec_files:
        svc_name = spec_path.parent.name
        svc_errors: list[str] = []
        try:
            spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        except Exception as exc:
            svc_errors.append(f"YAML inválido: {exc}")
            service_results.append({"service": svc_name, "passed": False, "errors": svc_errors})
            all_errors.extend(svc_errors)
            continue

        if not isinstance(spec, dict):
            svc_errors.append("Documento OpenAPI debe ser objeto YAML")
        else:
            version = str(spec.get("openapi", ""))
            if not (version.startswith("3.1") or version.startswith("3.0")):
                svc_errors.append(f"Versión OpenAPI inválida: '{version}'")
            info = spec.get("info") or {}
            if not info.get("title") or not info.get("version"):
                svc_errors.append("Falta info.title o info.version")
            spec_ops = _extract_operations(spec)
            if not spec_ops:
                svc_errors.append("Sin endpoints en paths")
            for required_probe in (("GET", "/healthz"), ("GET", "/readyz")):
                if required_probe not in spec_ops:
                    svc_errors.append(f"Falta sonda {required_probe[0]} {required_probe[1]}")
            for companion in ("SPEC.md", "DATA_MODEL.md"):
                if not (spec_path.parent / companion).exists():
                    svc_errors.append(f"Falta specs/01-services/{svc_name}/{companion}")

            if compare_code and not svc_errors:
                svc_dir = root / "services" / svc_name
                if not (svc_dir / "app" / "main.py").exists():
                    svc_errors.append(f"No existe services/{svc_name}/app/main.py")
                else:
                    live_spec, err = _extract_live_openapi(svc_dir)
                    if err or live_spec is None:
                        svc_errors.append(f"Error cargando FastAPI de {svc_name}: {err}")
                    else:
                        live_ops = _extract_operations(live_spec)
                        missing = [f"{op[0]} {op[1]}" for op in sorted(spec_ops - live_ops)]
                        if missing:
                            svc_errors.append(f"Faltan endpoints en código: {', '.join(missing[:8])}")

        passed = len(svc_errors) == 0
        service_results.append({
            "service": svc_name,
            "passed": passed,
            "operations_count": len(_extract_operations(spec)) if isinstance(spec, dict) else 0,
            "errors": svc_errors,
        })
        all_errors.extend([f"[{svc_name}] {e}" for e in svc_errors])

    return {"check": "openapi", "compare_code": compare_code, "passed": len(all_errors) == 0, "services": service_results, "errors": all_errors}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare-code", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = run_check(compare_code=args.compare_code)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"[HARNESS:OPENAPI] {'PASS' if result['passed'] else 'FAIL'}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
