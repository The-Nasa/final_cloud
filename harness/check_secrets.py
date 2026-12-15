"""Harness Check: Secret & Credential Scanner."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", ".terraform", "__pycache__", ".pytest_cache", "dist", "build", "htmlcov"}
SKIP_FILES = {"harness/check_secrets.py", "package-lock.json"}
TEXT_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".conf", ".tf", ".tfvars", ".sh", ".ps1",
    ".md", ".txt", ".env", ".html", ".css", ".sql",
}

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AWS_ACCESS_KEY_ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("PRIVATE_KEY_BLOCK", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("AWS_SECRET_ASSIGNMENT", re.compile(r"(?i)aws_secret_access_key\s*[:=]\s*['\"]?[A-Za-z0-9/+=]{30,}['\"]?")),
    (
        "HARDCODED_JWT_SECRET",
        re.compile(r"(?i)jwt_secret_key\s*[:=]\s*['\"](?!change[-_]?me|dev[-_]?secret|test[-_]?secret|harness|example|<|\$)[A-Za-z0-9_\-!@#$%^&*]{16,}['\"]"),
    ),
]
FORBIDDEN_UNTRACKED_GLOBS = ("*.pem", "*.key", "*.tfstate", "*.tfstate.*")


def _is_example_file(rel: str) -> bool:
    name = Path(rel).name.lower()
    return name.endswith(".example") or name.endswith(".sample") or ".example." in name


def run_check(root: Path = ROOT) -> dict:
    findings: list[dict] = []
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts) or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel in SKIP_FILES or _is_example_file(rel):
            continue
        if any(path.match(pat) for pat in FORBIDDEN_UNTRACKED_GLOBS):
            findings.append({"file": rel, "line": 0, "rule": "FORBIDDEN_SECRET_FILE", "message": f"Archivo sensible detectado: {rel}"})
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS and path.name != "Dockerfile":
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for line_no, line in enumerate(content.splitlines(), start=1):
            for rule_name, regex in PATTERNS:
                if regex.search(line):
                    findings.append({"file": rel, "line": line_no, "rule": rule_name, "message": f"Posible secreto ({rule_name})"})

    return {"check": "secrets", "passed": len(findings) == 0, "findings_count": len(findings), "findings": findings}


if __name__ == "__main__":
    res = run_check()
    print(json.dumps(res, ensure_ascii=False, indent=2) if "--json" in sys.argv else f"[HARNESS:SECRETS] {'PASS' if res['passed'] else 'FAIL'}")
    raise SystemExit(0 if res["passed"] else 1)
