"""Master Deterministic Harness Runner for DomusGeo (`departamentos/`).

Modes:
    python harness/run_harness.py --mode preflight
    python harness/run_harness.py --mode specs
    python harness/run_harness.py --mode build
    python harness/run_harness.py --mode full [--skip-e2e]
    python harness/run_harness.py --mode security-audit [--json-out ...]
    python harness/run_harness.py --mode security-gate  [--json-out ...]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HARNESS_DIR = Path(__file__).resolve().parent
ROOT = HARNESS_DIR.parent
if str(HARNESS_DIR) not in sys.path:
    sys.path.insert(0, str(HARNESS_DIR))

import check_boundaries  # noqa: E402
import check_openapi  # noqa: E402
import check_secrets  # noqa: E402
import check_tasks  # noqa: E402
import security_compliance  # noqa: E402

RF_RE = re.compile(r"\bRF-\d{2}\b")


def check_preflight() -> dict:
    required_paths = [
        "funcionalidades.md",
        "AGENTS.md",
        "README.md",
        "services/_template/Dockerfile",
        "services/_template/requirements.txt",
        "services/_template/app/main.py",
    ]
    missing = [p for p in required_paths if not (ROOT / p).exists()]
    return {"check": "preflight", "passed": len(missing) == 0, "missing": missing}


def check_rf_traceability() -> dict:
    func_file = ROOT / "funcionalidades.md"
    domains_file = ROOT / "specs" / "00-overview" / "DOMAINS_AND_BOUNDARIES.md"
    test_plan_file = ROOT / "specs" / "02-qa" / "TEST_PLAN.md"

    errors: list[str] = []
    if not func_file.exists():
        return {"check": "rf_traceability", "passed": False, "errors": ["Falta funcionalidades.md"]}

    expected_rfs = sorted(set(RF_RE.findall(func_file.read_text(encoding="utf-8"))))
    for label, target in (("DOMAINS_AND_BOUNDARIES.md", domains_file), ("TEST_PLAN.md", test_plan_file)):
        if not target.exists():
            errors.append(f"Falta archivo obligatorio: {target.relative_to(ROOT).as_posix()}")
            continue
        found = set(RF_RE.findall(target.read_text(encoding="utf-8")))
        missing = [rf for rf in expected_rfs if rf not in found]
        if missing:
            errors.append(f"{label} omite {len(missing)} RFs: {', '.join(missing)}")

    return {"check": "rf_traceability", "passed": len(errors) == 0, "expected_rfs_count": len(expected_rfs), "errors": errors}


def run_unit_tests() -> dict:
    services_root = ROOT / "services"
    results: list[dict] = []
    all_passed = True

    service_dirs = sorted(
        d for d in services_root.iterdir()
        if d.is_dir() and d.name not in {"_template", "frontend", "__pycache__"} and not d.name.startswith(".")
    )
    for svc_dir in service_dirs:
        tests_dir = svc_dir / "tests"
        if not tests_dir.exists() or not list(tests_dir.glob("test_*.py")):
            all_passed = False
            results.append({"service": svc_dir.name, "passed": False, "error": "Sin archivos test_*.py"})
            continue

        py_exe = check_openapi._find_service_python(svc_dir)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(svc_dir)
        env["DATABASE_URL"] = "sqlite:///:memory:"
        env.setdefault("JWT_SECRET_KEY", "harness-unit-test-secret-0123456789abcdef")
        env.setdefault("INTERNAL_SERVICE_TOKEN", "harness-internal-token")

        proc = subprocess.run(
            [py_exe, "-m", "pytest", "tests", "-q"],
            cwd=str(svc_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        ok = proc.returncode == 0
        if not ok:
            all_passed = False
        summary_line = (proc.stdout.strip().splitlines() or [""])[-1]
        results.append({
            "service": svc_dir.name,
            "passed": ok,
            "summary": summary_line,
            "tail": (proc.stdout + "\n" + proc.stderr).strip()[-1200:] if not ok else "",
        })

    return {"check": "unit_tests", "passed": all_passed and len(results) > 0, "services": results}


def run_e2e_suite() -> dict:
    e2e_script = HARNESS_DIR / "e2e_smoke.py"
    py_exe = security_compliance._find_python()
    proc = subprocess.run(
        [py_exe, str(e2e_script)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=180,
    )
    return {"check": "e2e", "passed": proc.returncode == 0, "output": (proc.stdout + "\n" + proc.stderr).strip()[-2500:]}


def main() -> int:
    parser = argparse.ArgumentParser(description="DomusGeo Deterministic Harness Runner")
    parser.add_argument(
        "--mode",
        choices=["preflight", "specs", "build", "full", "security-audit", "security-gate"],
        required=True,
    )
    parser.add_argument("--skip-e2e", action="store_true")
    parser.add_argument("--require-tasks-complete", action="store_true")
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    checks: list[dict] = []
    checks.append(check_preflight())
    checks.append(check_secrets.run_check(ROOT))

    if args.mode in {"specs", "build", "full", "security-audit", "security-gate"}:
        checks.append(check_rf_traceability())
        checks.append(check_openapi.run_check(ROOT, compare_code=args.mode != "specs"))
        checks.append(check_tasks.run_check(ROOT, require_exists=True, require_complete=args.require_tasks_complete))

    if args.mode in {"build", "full", "security-audit", "security-gate"}:
        checks.append(check_boundaries.run_check(ROOT))
        checks.append(run_unit_tests())

    if args.mode in {"full", "security-audit", "security-gate"} and not args.skip_e2e:
        checks.append(run_e2e_suite())

    if args.mode in {"security-audit", "security-gate"}:
        require_sec = args.mode == "security-gate"
        sec_report = security_compliance.run_security_evaluation(
            root=ROOT,
            require_secure=require_sec,
            json_out=args.json_out,
        )
        checks.append({
            "check": "security_compliance",
            "passed": sec_report["gate_passed"],
            "summary": sec_report["summary"],
            "all_controls_mitigated": sec_report["all_controls_mitigated"],
        })

    overall_passed = all(c.get("passed", False) for c in checks)
    report = {"mode": args.mode, "passed": overall_passed, "checks": checks}

    if args.json_out and args.mode not in {"security-audit", "security-gate"}:
        out_path = ROOT / args.json_out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== DOMUSGEO HARNESS RUNNER (mode={args.mode}) ===")
    for c in checks:
        tag = "PASS" if c["passed"] else "FAIL"
        extra = ""
        if c["check"] == "security_compliance":
            s = c["summary"]
            extra = f" (controles={s['controls_passed']}/{s['controls_total']}, SAST={s['sast_findings']})"
        print(f"  [{tag}] {c['check']}{extra}")
        if not c["passed"]:
            for key in ("errors", "missing", "findings"):
                for item in (c.get(key) or [])[:10]:
                    print(f"        ! {item}")
            for svc in c.get("services") or []:
                if not svc.get("passed", True):
                    print(f"        ! {svc['service']}: {svc.get('summary') or svc.get('error') or svc.get('errors')}")
            if c.get("output"):
                print(f"        ! {c['output'][-600:]}")
    print(f"=== OVERALL: {'PASS' if overall_passed else 'FAIL'} ===")
    return 0 if overall_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
