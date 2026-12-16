"""Unit tests for DomusGeo sales-service (RF-14..RF-17)."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "unit-test-secret-key-domusgeo-0123456789"

from fastapi import HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from jose import jwt  # noqa: E402
from app import catalog_client  # noqa: E402
from app.main import app  # noqa: E402


def _make_token(sub: str = "buyer-1", role: str = "buyer") -> str:
    return jwt.encode(
        {
            "sub": sub,
            "email": f"{sub}@domusgeo.pe",
            "full_name": "Comprador Test",
            "phone": "+51999888777",
            "document_id": "70112233",
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        "unit-test-secret-key-domusgeo-0123456789",
        algorithm="HS256",
    )


def test_mortgage_quote_visits_and_reservation_lifecycle(monkeypatch):
    fake_state = {"status": "AVAILABLE"}

    def fake_fetch(apartment_id: str) -> dict:
        return {
            "id": apartment_id,
            "building_id": "bld-miraflores-1",
            "unit_number": "802",
            "floor": 8,
            "tower": "Torre Mar",
            "price_usd": 200000.0,
            "maintenance_fee_usd": 180.0,
            "status": fake_state["status"],
            "building": {"name": "Torre Malecón Reserva"},
        }

    def fake_transition(apartment_id: str, target_status: str, expected_current_status: str | None = None) -> dict:
        if expected_current_status and fake_state["status"] != expected_current_status:
            raise HTTPException(status_code=409, detail="Conflicto")
        fake_state["status"] = target_status
        return {"id": apartment_id, "status": target_status}

    monkeypatch.setattr(catalog_client, "fetch_apartment_detail", fake_fetch)
    monkeypatch.setattr(catalog_client, "transition_apartment_status", fake_transition)

    buyer_token = _make_token("buyer-1", "buyer")
    admin_token = _make_token("admin-1", "admin")

    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200

        # 1. Quote calculation
        q = client.post(
            "/api/sales/quote",
            json={"apartment_id": "apt-802", "down_payment_pct": 20.0, "annual_rate_pct": 8.0, "term_years": 20},
        )
        assert q.status_code == 200
        assert q.json()["down_payment_usd"] == 40000.0
        assert q.json()["principal_financed_usd"] == 160000.0
        assert q.json()["monthly_total_usd"] > 180.0

        # 2. Schedule visit
        v = client.post(
            "/api/sales/visits",
            headers={"Authorization": f"Bearer {buyer_token}"},
            json={"apartment_id": "apt-802", "visit_mode": "VIRTUAL", "scheduled_date": "2026-12-22T16:00"},
        )
        assert v.status_code == 201

        # 3. Reserve apartment
        r = client.post(
            "/api/sales/reservations",
            headers={"Authorization": f"Bearer {buyer_token}"},
            json={"apartment_id": "apt-802", "reservation_fee_usd": 1500.0},
        )
        assert r.status_code == 201
        res_id = r.json()["id"]
        assert fake_state["status"] == "RESERVED"

        # 4. Duplicate reservation fails with 409
        dup = client.post(
            "/api/sales/reservations",
            headers={"Authorization": f"Bearer {buyer_token}"},
            json={"apartment_id": "apt-802", "reservation_fee_usd": 1500.0},
        )
        assert dup.status_code == 409

        # 5. Admin confirms final sale -> SOLD
        conf = client.patch(
            f"/api/sales/reservations/{res_id}/status",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"status": "CONFIRMED"},
        )
        assert conf.status_code == 200
        assert conf.json()["status"] == "CONFIRMED"
        assert fake_state["status"] == "SOLD"

        # SEC-01: Another buyer cannot read buyer-1's private reservation contract (403 Forbidden)
        other_buyer_token = _make_token("buyer-2", "buyer")
        bola = client.get(
            f"/api/sales/reservations/{res_id}",
            headers={"Authorization": f"Bearer {other_buyer_token}"},
        )
        assert bola.status_code == 403

        # SEC-03: Client-supplied agreed_price_usd override rejected by extra="forbid" (422)
        price_override = client.post(
            "/api/sales/reservations",
            headers={"Authorization": f"Bearer {buyer_token}"},
            json={"apartment_id": "apt-802", "reservation_fee_usd": 1500.0, "agreed_price_usd": 100.0},
        )
        assert price_override.status_code == 422
