"""Harness Check: Microservice Boundary & Database-per-Service Guard."""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IGNORED_SERVICE_DIRS = {"_template", "frontend", "__pycache__"}

DB_OWNERSHIP: dict[str, str] = {
    "auth-service": "auth_db",
    "catalog-geo-service": "catalog_geo_db",
    "sales-service": "sales_db",
}


def run_check(root: Path = ROOT) -> dict:
    services_root = root / "services"
    if not services_root.exists():
        return {"check": "boundaries", "passed": False, "errors": ["Falta directorio services/"], "services": []}

    service_dirs = sorted(
        d for d in services_root.iterdir()
        if d.is_dir() and d.name not in IGNORED_SERVICE_DIRS and not d.name.startswith(".")
    )
    if not service_dirs:
        return {"check": "boundaries", "passed": False, "errors": ["No hay microservicios en services/"], "services": []}

    sibling_tokens = {d.name: {d.name, d.name.replace("-", "_")} for d in service_dirs}
    errors: list[str] = []
    checked: list[dict] = []

    for svc_dir in service_dirs:
        svc_name = svc_dir.name
        svc_errors: list[str] = []

        for required_rel in ("Dockerfile", "requirements.txt", "app/main.py", "tests"):
            if not (svc_dir / required_rel).exists():
                svc_errors.append(f"Falta archivo/carpeta obligatoria: {required_rel}")

        dockerfile = svc_dir / "Dockerfile"
        if dockerfile.exists():
            df_text = dockerfile.read_text(encoding="utf-8", errors="ignore")
            if not re.search(r"^\s*USER\s+(?!root\b)\S+", df_text, re.MULTILINE):
                svc_errors.append("Dockerfile debe ejecutar con usuario no-root (USER)")

        other_import_tokens = set()
        for other_name, tokens in sibling_tokens.items():
            if other_name != svc_name:
                other_import_tokens.update(tokens)

        other_dbs = {db_name for owner, db_name in DB_OWNERSHIP.items() if owner != svc_name}

        for py_file in (svc_dir / "app").rglob("*.py") if (svc_dir / "app").exists() else []:
            rel = py_file.relative_to(root).as_posix()
            text = py_file.read_text(encoding="utf-8", errors="ignore")
            try:
                tree = ast.parse(text, filename=rel)
            except SyntaxError as exc:
                svc_errors.append(f"Error de sintaxis en {rel}: {exc}")
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if any(tok in alias.name for tok in other_import_tokens):
                            svc_errors.append(f"Import cruzado prohibido en {rel}: {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    if any(tok in node.module for tok in other_import_tokens):
                        svc_errors.append(f"Import cruzado prohibido en {rel}: from {node.module}")

            for foreign_db in other_dbs:
                if re.search(rf"\b{re.escape(foreign_db)}\b", text):
                    svc_errors.append(f"Acceso prohibido a BD ajena '{foreign_db}' en {rel}")

        checked.append({"service": svc_name, "passed": len(svc_errors) == 0, "errors": svc_errors})
        errors.extend([f"[{svc_name}] {e}" for e in svc_errors])

    return {"check": "boundaries", "passed": len(errors) == 0, "services": checked, "errors": errors}


if __name__ == "__main__":
    res = run_check()
    print(json.dumps(res, ensure_ascii=False, indent=2) if "--json" in sys.argv else f"[HARNESS:BOUNDARIES] {'PASS' if res['passed'] else 'FAIL'}")
    raise SystemExit(0 if res["passed"] else 1)
