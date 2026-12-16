"""Unit tests for DomusGeo auth-service (RF-01..RF-04)."""
from __future__ import annotations

import os
import uuid

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "unit-test-secret-key-domusgeo-0123456789"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def test_health_and_readiness_probes():
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200
        assert client.get("/api/auth/healthz").status_code == 200
        assert client.get("/api/auth/readyz").status_code == 200


def test_register_login_and_me_flow():
    email = f"buyer.{uuid.uuid4().hex[:6]}@domusgeo.pe"
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Lucía Mendoza",
                "email": email,
                "phone": "+51991234567",
                "document_id": "70998877",
                "password": "StrongPassword!2026",
            },
        )
        assert reg.status_code == 201
        assert reg.json()["email"] == email

        dup = client.post(
            "/api/auth/register",
            json={
                "full_name": "Lucía Duplicada",
                "email": email,
                "phone": "+51991234567",
                "document_id": "70998877",
                "password": "StrongPassword!2026",
            },
        )
        assert dup.status_code == 409

        bad_login = client.post("/api/auth/login", json={"email": email, "password": "WrongPassword"})
        assert bad_login.status_code == 401

        ok_login = client.post("/api/auth/login", json={"email": email, "password": "StrongPassword!2026"})
        assert ok_login.status_code == 200
        token = ok_login.json()["access_token"]

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["full_name"] == "Lucía Mendoza"


def test_seeded_admin_can_list_users():
    with TestClient(app) as client:
        login = client.post(
            "/api/auth/login",
            json={"email": "admin@domusgeo.pe", "password": "AdminDomus!2026"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        users = client.get("/api/auth/users", headers={"Authorization": f"Bearer {token}"})
        assert users.status_code == 200
        assert len(users.json()) >= 3


def test_sec03_mass_assignment_rejected_and_sec04_rate_limit():
    with TestClient(app) as client:
        # SEC-03: extra="forbid" rejects role elevation in public registration
        bad_reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Intento Rol",
                "email": f"sec03.{uuid.uuid4().hex[:6]}@domusgeo.pe",
                "phone": "+51991112223",
                "document_id": "70112233",
                "password": "StrongPassword!2026",
                "role": "admin",
            },
        )
        assert bad_reg.status_code == 422

        # SEC-06: Security headers present
        hz = client.get("/healthz")
        assert hz.headers.get("x-content-type-options") == "nosniff"
        assert hz.headers.get("x-frame-options") == "DENY"

        # SEC-04: Login rate limiter returns 429 + Retry-After after 5 failed attempts
        target_email = f"rl.{uuid.uuid4().hex[:6]}@domusgeo.pe"
        codes = [
            client.post("/api/auth/login", json={"email": target_email, "password": "BadPassword"}).status_code
            for _ in range(6)
        ]
        assert 429 in codes
