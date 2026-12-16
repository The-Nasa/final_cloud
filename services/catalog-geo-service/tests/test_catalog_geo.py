"""Unit tests for DomusGeo catalog-geo-service (RF-05..RF-13)."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "unit-test-secret-key-domusgeo-0123456789"
os.environ["INTERNAL_SERVICE_TOKEN"] = "unit-test-internal-token"

from fastapi.testclient import TestClient  # noqa: E402
from jose import jwt  # noqa: E402
from app.main import app  # noqa: E402


def _make_token(role: str = "admin") -> str:
    return jwt.encode(
        {
            "sub": "user-test-1",
            "email": "admin@domusgeo.pe",
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        "unit-test-secret-key-domusgeo-0123456789",
        algorithm="HS256",
    )


def test_seeded_buildings_and_haversine_radius_search():
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200

        res = client.get("/api/catalog/buildings")
        assert res.status_code == 200
        buildings = res.json()
        assert len(buildings) >= 5
        assert all("latitude" in b and "longitude" in b for b in buildings)

        # Radius search centered on Miraflores Malecón (2.5 km) should include Miraflores, exclude Surco Golf (~9 km away)
        geo = client.get("/api/catalog/buildings", params={"lat": -12.1319, "lng": -77.0305, "radius_km": 2.5})
        assert geo.status_code == 200
        nearby = geo.json()
        assert len(nearby) >= 1
        districts = {b["district"] for b in nearby}
        assert "Miraflores" in districts
        assert "Santiago de Surco" not in districts


def test_floor_matrix_and_apartment_floor_validation():
    token = _make_token("admin")
    with TestClient(app) as client:
        bld = client.get("/api/catalog/buildings").json()[0]
        floors_res = client.get(f"/api/catalog/buildings/{bld['id']}/floors")
        assert floors_res.status_code == 200
        floors = floors_res.json()["floors"]
        assert len(floors) >= 2
        # Ordered descending from highest floor to lower floors
        assert floors[0]["floor"] >= floors[-1]["floor"]

        # Reject apartment placed above building.total_floors
        bad_apt = client.post(
            "/api/catalog/apartments",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "building_id": bld["id"],
                "unit_number": "9901",
                "floor": bld["total_floors"] + 5,
                "tower": "Torre Test",
                "orientation": "PANORAMIC",
                "typology": "PENTHOUSE",
                "total_area_m2": 180.0,
                "covered_area_m2": 140.0,
                "terrace_area_m2": 40.0,
                "bedrooms": 3,
                "bathrooms": 3,
                "parking_spots": 2,
                "has_storage": True,
                "price_usd": 410000.0,
                "maintenance_fee_usd": 280.0,
                "layout_highlights": "Piso inválido por encima de la azotea",
            },
        )
        assert bad_apt.status_code == 422


def test_internal_atomic_transition_prevents_double_reservation():
    with TestClient(app) as client:
        avail = client.get("/api/catalog/apartments", params={"status": "AVAILABLE"}).json()[0]
        ok = client.post(
            f"/api/catalog/internal/apartments/{avail['id']}/transition",
            headers={"X-Internal-Token": "unit-test-internal-token"},
            json={"expected_current_status": "AVAILABLE", "target_status": "RESERVED"},
        )
        assert ok.status_code == 200
        assert ok.json()["status"] == "RESERVED"

        conflict = client.post(
            f"/api/catalog/internal/apartments/{avail['id']}/transition",
            headers={"X-Internal-Token": "unit-test-internal-token"},
            json={"expected_current_status": "AVAILABLE", "target_status": "RESERVED"},
        )
        assert conflict.status_code == 409


def test_sec02_bfla_and_sec05_whitelist_and_plain_text():
    buyer_token = _make_token("buyer")
    with TestClient(app) as client:
        apt = client.get("/api/catalog/apartments").json()[0]
        # SEC-02: Buyer cannot mutate apartment inventory status
        forbidden = client.patch(
            f"/api/catalog/apartments/{apt['id']}/status",
            headers={"Authorization": f"Bearer {buyer_token}"},
            json={"status": "SOLD"},
        )
        assert forbidden.status_code == 403

        # SEC-05: Unlisted sort_by rejected with 422
        bad_sort = client.get("/api/catalog/apartments", params={"sort_by": "unknown_column"})
        assert bad_sort.status_code == 422

        # SEC-05: HTML markup rejected in building inquiry
        bld = client.get("/api/catalog/buildings").json()[0]
        bad_inq = client.post(
            f"/api/catalog/buildings/{bld['id']}/inquiries",
            json={
                "author_name": "Visitante",
                "author_email": "visitante@domusgeo.pe",
                "comment": "Texto con <tag> no permitido",
            },
        )
        assert bad_inq.status_code == 422
