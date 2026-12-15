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
