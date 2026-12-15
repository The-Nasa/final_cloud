"""End-to-End Multi-Service Smoke & Functional Verification Suite for DomusGeo."""
from __future__ import annotations

import os
import sys
import uuid

import httpx

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080").rstrip("/")


def run_e2e(base_url: str = BASE_URL) -> dict:
    steps: list[dict] = []

    def record(name: str, ok: bool, detail: str = "") -> None:
        steps.append({"step": name, "passed": ok, "detail": detail})
        if not ok:
            raise AssertionError(f"[{name}] {detail}")

    with httpx.Client(base_url=base_url, timeout=20.0) as client:
        # 1. Health & Readiness probes across all 3 microservices + Frontend SPA
        for svc in ("auth", "catalog", "sales"):
            r = client.get(f"/api/{svc}/readyz")
            record(f"readyz_{svc}", r.status_code == 200, f"status={r.status_code}")

        r_ui = client.get("/")
        record("frontend_spa_served", r_ui.status_code == 200 and "<div id=\"root\">" in r_ui.text, f"status={r_ui.status_code}")

        # 2. Geospatial buildings catalog & Haversine radius search (Miraflores center)
        r_bld = client.get("/api/catalog/buildings")
        buildings = r_bld.json() if r_bld.status_code == 200 else []
        record("buildings_seeded_with_gps", r_bld.status_code == 200 and len(buildings) >= 4, f"count={len(buildings)}")
        sample_bld = buildings[0]
        has_coords = isinstance(sample_bld.get("latitude"), (int, float)) and isinstance(sample_bld.get("longitude"), (int, float))
        record("building_has_gps_coordinates", has_coords, f"lat={sample_bld.get('latitude')}, lng={sample_bld.get('longitude')}")

        r_geo = client.get("/api/catalog/buildings", params={"lat": -12.1211, "lng": -77.0297, "radius_km": 3.5})
        geo_list = r_geo.json() if r_geo.status_code == 200 else []
        record("haversine_radius_filter", r_geo.status_code == 200 and len(geo_list) >= 1 and "distance_km" in geo_list[0], f"matches={len(geo_list)}")

        # 3. Floor-by-floor apartment matrix inside a building
        r_floors = client.get(f"/api/catalog/buildings/{sample_bld['id']}/floors")
        floors_payload = r_floors.json() if r_floors.status_code == 200 else {}
        floors = floors_payload.get("floors") or []
        record("building_floor_matrix", r_floors.status_code == 200 and len(floors) >= 1, f"floors={len(floors)}")

        # 4. Find an AVAILABLE apartment for E2E quote, visit & reservation
        r_apts = client.get("/api/catalog/apartments", params={"status": "AVAILABLE"})
        apts = r_apts.json() if r_apts.status_code == 200 else []
        record("available_apartments_search", r_apts.status_code == 200 and len(apts) >= 2, f"available={len(apts)}")
        target_apt = apts[0]

        # 5. Mortgage quote simulator
        r_quote = client.post(
            "/api/sales/quote",
            json={
                "apartment_id": target_apt["id"],
                "down_payment_pct": 20.0,
                "annual_rate_pct": 8.5,
                "term_years": 20,
            },
        )
        quote = r_quote.json() if r_quote.status_code == 200 else {}
        record("mortgage_simulator_quote", r_quote.status_code == 200 and quote.get("monthly_total_usd", 0) > 0, f"monthly={quote.get('monthly_total_usd')}")

        # 6. Buyer registration & JWT authentication
        unique_email = f"e2e.buyer.{uuid.uuid4().hex[:8]}@domusgeo.pe"
        r_reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Valeria Compradora E2E",
                "email": unique_email,
                "phone": "+51999111222",
                "document_id": "72345678",
                "password": "SafeBuyerPass!2026",
            },
        )
        record("buyer_registration", r_reg.status_code == 201, f"status={r_reg.status_code}")

        r_login = client.post("/api/auth/login", json={"email": unique_email, "password": "SafeBuyerPass!2026"})
        token = r_login.json().get("access_token") if r_login.status_code == 200 else None
        record("buyer_jwt_login", r_login.status_code == 200 and bool(token), f"status={r_login.status_code}")
        headers = {"Authorization": f"Bearer {token}"}

        # 7. Schedule apartment visit
        r_visit = client.post(
            "/api/sales/visits",
            headers=headers,
            json={
                "apartment_id": target_apt["id"],
                "visit_mode": "IN_PERSON",
                "scheduled_date": "2026-12-20T10:30:00",
                "notes": "Interesada en conocer la vista al parque y cochera.",
            },
        )
        record("schedule_visit", r_visit.status_code == 201, f"status={r_visit.status_code}")

        # 8. Atomic apartment reservation + double-booking conflict prevention
        r_res = client.post(
            "/api/sales/reservations",
            headers=headers,
            json={
                "apartment_id": target_apt["id"],
                "reservation_fee_usd": 1500.0,
                "financing_years": 20,
                "down_payment_pct": 20.0,
                "notes": "Separación E2E verificada por arnés.",
            },
        )
        res_data = r_res.json() if r_res.status_code == 201 else {}
        record("create_reservation", r_res.status_code == 201 and bool(res_data.get("contract_code")), f"status={r_res.status_code}")

        # Verify unit is now RESERVED in catalog-geo-service
        r_apt_after = client.get(f"/api/catalog/apartments/{target_apt['id']}")
        record("apartment_locked_reserved", r_apt_after.status_code == 200 and r_apt_after.json().get("status") == "RESERVED", f"state={r_apt_after.json().get('status')}")

        # Second attempt on same reserved apartment must be rejected with 409 Conflict
        r_dup = client.post(
            "/api/sales/reservations",
            headers=headers,
            json={
                "apartment_id": target_apt["id"],
                "reservation_fee_usd": 1500.0,
                "financing_years": 20,
                "down_payment_pct": 20.0,
                "notes": "Intento duplicado.",
            },
        )
        record("anti_double_booking_409", r_dup.status_code == 409, f"status={r_dup.status_code}")

    return {"passed": True, "base_url": base_url, "steps_passed": len(steps), "steps": steps}


def main() -> int:
    try:
        res = run_e2e()
        print(f"[HARNESS:E2E] PASS — {res['steps_passed']} pasos verificados contra {res['base_url']}")
        for s in res["steps"]:
            print(f"  [OK] {s['step']} ({s['detail']})")
        return 0
    except Exception as exc:
        print(f"[HARNESS:E2E] FAIL — {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
