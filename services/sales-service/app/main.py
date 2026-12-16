"""DomusGeo Sales & Reservations Microservice — Hardened Ownership, Strict DTOs & Headers (PR #2)."""
from __future__ import annotations

from contextlib import asynccontextmanager
import os
from typing import Literal
import uuid

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware

from app import catalog_client
from app.database import Base, engine, get_db
from app.models import Reservation, Visit

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-change-me-in-production-0123456789")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:8080,http://localhost:5173").split(",")
    if o.strip() and o.strip() != "*"
]

bearer_scheme = HTTPBearer(auto_error=False)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(self), microphone=(), camera=()"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline' https://unpkg.com; script-src 'self'; connect-src 'self'"
        )
        return response


def get_current_claims(creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)) -> dict:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token Bearer requerido")
    try:
        return jwt.decode(creds.credentials, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido o expirado") from exc


class QuoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    apartment_id: str
    down_payment_pct: float = Field(default=20.0, ge=5.0, le=90.0)
    annual_rate_pct: float = Field(default=8.5, ge=1.0, le=30.0)
    term_years: int = Field(default=20, ge=5, le=30)


class VisitCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    apartment_id: str
    visit_mode: Literal["IN_PERSON", "VIRTUAL"] = "IN_PERSON"
    scheduled_date: str = Field(..., min_length=8, max_length=32)
    notes: str = Field(default="", max_length=400)


class ReservationCreateRequest(BaseModel):
    # Mitigación SEC-03 (PR #2): extra="forbid" y precio calculado exclusivamente en servidor
    model_config = ConfigDict(extra="forbid")

    apartment_id: str
    reservation_fee_usd: float = Field(default=1500.0, ge=500.0, le=50000.0)
    financing_years: int = Field(default=20, ge=5, le=30)
    down_payment_pct: float = Field(default=20.0, ge=5.0, le=90.0)
    notes: str = Field(default="", max_length=400)


class ReservationStatusPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["CONFIRMED", "CANCELLED"]


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="DomusGeo Sales & Reservations Service API", version="1.0.0", lifespan=lifespan)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
)


def _serialize_reservation(r: Reservation) -> dict:
    return {
        "id": r.id,
        "contract_code": r.contract_code,
        "apartment_id": r.apartment_id,
        "building_id": r.building_id,
        "building_name": r.building_name,
        "unit_label": r.unit_label,
        "buyer_id": r.buyer_id,
        "buyer_name": r.buyer_name,
        "buyer_email": r.buyer_email,
        "buyer_document": r.buyer_document,
        "buyer_phone": r.buyer_phone,
        "listed_price_usd": r.listed_price_usd,
        "agreed_price_usd": r.agreed_price_usd,
        "reservation_fee_usd": r.reservation_fee_usd,
        "financing_years": r.financing_years,
        "down_payment_pct": r.down_payment_pct,
        "notes": r.notes,
        "status": r.status,
        "created_at": r.created_at.isoformat(),
    }


@app.get("/healthz")
@app.get("/api/sales/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "sales-service"}


@app.get("/readyz")
@app.get("/api/sales/readyz")
def readyz(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ready", "service": "sales-service"}


@app.post("/api/sales/quote")
def calculate_mortgage_quote(payload: QuoteRequest) -> dict:
    apt = catalog_client.fetch_apartment_detail(payload.apartment_id)
    price = float(apt["price_usd"])
    maint = float(apt.get("maintenance_fee_usd", 0.0))

    down_payment = round(price * (payload.down_payment_pct / 100.0), 2)
    principal = round(price - down_payment, 2)
    months = payload.term_years * 12
    monthly_rate = (payload.annual_rate_pct / 100.0) / 12.0

    if monthly_rate > 0:
        factor = (1 + monthly_rate) ** months
        monthly_mortgage = round(principal * (monthly_rate * factor) / (factor - 1), 2)
    else:
        monthly_mortgage = round(principal / months, 2)

    return {
        "apartment_id": apt["id"],
        "unit_number": apt["unit_number"],
        "floor": apt["floor"],
        "building_name": (apt.get("building") or {}).get("name", ""),
        "price_usd": price,
        "down_payment_pct": payload.down_payment_pct,
        "down_payment_usd": down_payment,
        "principal_financed_usd": principal,
        "annual_rate_pct": payload.annual_rate_pct,
        "term_years": payload.term_years,
        "monthly_mortgage_usd": monthly_mortgage,
        "maintenance_fee_usd": maint,
        "monthly_total_usd": round(monthly_mortgage + maint, 2),
    }


@app.post("/api/sales/visits", status_code=status.HTTP_201_CREATED)
def schedule_visit(
    payload: VisitCreateRequest,
    claims: dict = Depends(get_current_claims),
    db: Session = Depends(get_db),
) -> dict:
    apt = catalog_client.fetch_apartment_detail(payload.apartment_id)
    visit = Visit(
        apartment_id=apt["id"],
        building_id=apt["building_id"],
        buyer_id=str(claims.get("sub")),
        buyer_name=str(claims.get("full_name") or claims.get("email")),
        buyer_email=str(claims.get("email")),
        visit_mode=payload.visit_mode,
        scheduled_date=payload.scheduled_date,
        notes=payload.notes.strip(),
        status="SCHEDULED",
    )
    db.add(visit)
    db.commit()
    db.refresh(visit)
    return {
        "id": visit.id,
        "apartment_id": visit.apartment_id,
        "building_id": visit.building_id,
        "buyer_id": visit.buyer_id,
        "buyer_name": visit.buyer_name,
        "buyer_email": visit.buyer_email,
        "visit_mode": visit.visit_mode,
        "scheduled_date": visit.scheduled_date,
        "notes": visit.notes,
        "status": visit.status,
        "created_at": visit.created_at.isoformat(),
    }


@app.get("/api/sales/visits")
def list_visits(claims: dict = Depends(get_current_claims), db: Session = Depends(get_db)) -> list[dict]:
    q = db.query(Visit)
    if claims.get("role") not in {"admin", "agent"}:
        q = q.filter(Visit.buyer_id == claims.get("sub"))
    items = q.order_by(Visit.created_at.desc()).all()
    return [
        {
            "id": v.id,
            "apartment_id": v.apartment_id,
            "building_id": v.building_id,
            "buyer_id": v.buyer_id,
            "buyer_name": v.buyer_name,
            "buyer_email": v.buyer_email,
            "visit_mode": v.visit_mode,
            "scheduled_date": v.scheduled_date,
            "notes": v.notes,
            "status": v.status,
            "created_at": v.created_at.isoformat(),
        }
        for v in items
    ]


@app.post("/api/sales/reservations", status_code=status.HTTP_201_CREATED)
def create_reservation(
    payload: ReservationCreateRequest,
    claims: dict = Depends(get_current_claims),
    db: Session = Depends(get_db),
) -> dict:
    apt = catalog_client.fetch_apartment_detail(payload.apartment_id)
    if apt.get("status") != "AVAILABLE":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El departamento no está disponible")

    catalog_client.transition_apartment_status(
        apartment_id=payload.apartment_id,
        target_status="RESERVED",
        expected_current_status="AVAILABLE",
    )

    listed_price = float(apt["price_usd"])
    bld_name = (apt.get("building") or {}).get("name", "Edificio DomusGeo")
    unit_label = f"{apt['tower']} · Piso {apt['floor']} · Dpto {apt['unit_number']}"
    contract_code = f"DMG-2026-{uuid.uuid4().hex[:6].upper()}"

    reservation = Reservation(
        contract_code=contract_code,
        apartment_id=apt["id"],
        building_id=apt["building_id"],
        building_name=bld_name,
        unit_label=unit_label,
        buyer_id=str(claims.get("sub")),
        buyer_name=str(claims.get("full_name") or claims.get("email")),
        buyer_email=str(claims.get("email")),
        buyer_document=str(claims.get("document_id") or "00000000"),
        buyer_phone=str(claims.get("phone") or "+51900000000"),
        listed_price_usd=listed_price,
        agreed_price_usd=listed_price,
        reservation_fee_usd=payload.reservation_fee_usd,
        financing_years=payload.financing_years,
        down_payment_pct=payload.down_payment_pct,
        notes=payload.notes.strip(),
        status="ACTIVE",
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return _serialize_reservation(reservation)


@app.get("/api/sales/reservations")
def list_reservations(claims: dict = Depends(get_current_claims), db: Session = Depends(get_db)) -> list[dict]:
    q = db.query(Reservation)
    if claims.get("role") not in {"admin", "agent"}:
        q = q.filter(Reservation.buyer_id == claims.get("sub"))
    return [_serialize_reservation(r) for r in q.order_by(Reservation.created_at.desc()).all()]


@app.get("/api/sales/reservations/{reservation_id}")
def get_reservation_detail(
    reservation_id: str,
    claims: dict = Depends(get_current_claims),
    db: Session = Depends(get_db),
) -> dict:
    res = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contrato de reserva no encontrado")
    # Mitigación SEC-01 (PR #2): Verificación estricta de ownership anti-BOLA/IDOR
    if claims.get("role") not in {"admin", "agent"} and res.buyer_id != str(claims.get("sub")):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: no eres el propietario de este contrato de reserva",
        )
    return _serialize_reservation(res)


@app.patch("/api/sales/reservations/{reservation_id}/status")
def update_reservation_status(
    reservation_id: str,
    payload: ReservationStatusPatch,
    claims: dict = Depends(get_current_claims),
    db: Session = Depends(get_db),
) -> dict:
    if claims.get("role") not in {"admin", "agent"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo asesores o administradores pueden confirmar o cancelar ventas",
        )
    res = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reserva no encontrada")
    if res.status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"La reserva ya está en estado {res.status}")

    target_apt_state = "SOLD" if payload.status == "CONFIRMED" else "AVAILABLE"
    catalog_client.transition_apartment_status(apartment_id=res.apartment_id, target_status=target_apt_state)
    res.status = payload.status
    db.commit()
    db.refresh(res)
    return _serialize_reservation(res)
