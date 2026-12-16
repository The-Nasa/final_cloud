"""DomusGeo Catalog & Geospatial Microservice — Hardened RBAC, Whitelists & Headers (PR #2)."""
from __future__ import annotations

from contextlib import asynccontextmanager
import json
import math
import os
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware

from app.database import Base, SessionLocal, engine, get_db
from app.models import Apartment, Building, BuildingInquiry
from app.seed import seed_catalog_data

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-change-me-in-production-0123456789")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "domusgeo-internal-svc-token-dev")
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


def require_staff_role(claims: dict = Depends(get_current_claims)) -> dict:
    if claims.get("role") not in {"admin", "agent"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: se requiere rol 'agent' o 'admin'",
        )
    return claims


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    earth_r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lng / 2) ** 2
    )
    return round(earth_r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


class BuildingCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=3, max_length=160)
    developer_name: str = Field(..., min_length=2, max_length=140)
    description: str = Field(..., min_length=10, max_length=1200)
    address: str = Field(..., min_length=5, max_length=220)
    district: str = Field(..., min_length=2, max_length=80)
    city: str = Field(default="Lima", max_length=80)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    total_floors: int = Field(..., ge=1, le=80)
    construction_stage: Literal["PLANS", "IN_CONSTRUCTION", "IMMEDIATE"]
    delivery_year: int = Field(..., ge=2025, le=2035)
    amenities: list[str] = Field(default_factory=list)
    image_url: str = Field(
        default="https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?auto=format&fit=crop&w=1000&q=80"
    )


class ApartmentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    building_id: str
    unit_number: str = Field(..., min_length=1, max_length=24)
    floor: int = Field(..., ge=1, le=80)
    tower: str = Field(default="Torre Única", max_length=40)
    orientation: Literal["EXTERIOR_STREET", "PARK_VIEW", "INTERIOR", "PANORAMIC"]
    typology: Literal["STUDIO", "FLAT", "DUPLEX", "PENTHOUSE"]
    total_area_m2: float = Field(..., gt=15.0, le=1000.0)
    covered_area_m2: float = Field(..., gt=15.0, le=1000.0)
    terrace_area_m2: float = Field(default=0.0, ge=0.0, le=500.0)
    bedrooms: int = Field(..., ge=0, le=10)
    bathrooms: int = Field(..., ge=1, le=10)
    parking_spots: int = Field(default=0, ge=0, le=6)
    has_storage: bool = False
    price_usd: float = Field(..., gt=10000.0)
    maintenance_fee_usd: float = Field(..., ge=0.0)
    layout_highlights: str = Field(..., min_length=5, max_length=280)
    status: Literal["AVAILABLE", "RESERVED", "SOLD"] = "AVAILABLE"


class ApartmentStatusPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["AVAILABLE", "RESERVED", "SOLD"]


class InternalTransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_current_status: Literal["AVAILABLE", "RESERVED"] | None = None
    target_status: Literal["AVAILABLE", "RESERVED", "SOLD"]


class BuildingInquiryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    author_name: str = Field(..., min_length=2, max_length=120)
    author_email: str = Field(..., min_length=5, max_length=160)
    comment: str = Field(..., min_length=3, max_length=600)

    @field_validator("author_name", "comment")
    @classmethod
    def reject_html_markup(cls, value: str) -> str:
        cleaned = value.strip()
        if "<" in cleaned or ">" in cleaned:
            raise ValueError("No se permiten etiquetas HTML ni caracteres '<' o '>' en texto plano")
        return cleaned


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_catalog_data(db)
    finally:
        db.close()
    yield


app = FastAPI(title="DomusGeo Catalog & Geospatial Service API", version="1.0.0", lifespan=lifespan)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
)


def _serialize_building(bld: Building, distance_km: float | None = None) -> dict:
    apts = bld.apartments or []
    avail = [a for a in apts if a.status == "AVAILABLE"]
    reserved = [a for a in apts if a.status == "RESERVED"]
    sold = [a for a in apts if a.status == "SOLD"]
    prices = [a.price_usd for a in apts] if apts else [0.0]
    payload = {
        "id": bld.id,
        "name": bld.name,
        "developer_name": bld.developer_name,
        "description": bld.description,
        "address": bld.address,
        "district": bld.district,
        "city": bld.city,
        "latitude": bld.latitude,
        "longitude": bld.longitude,
        "total_floors": bld.total_floors,
        "construction_stage": bld.construction_stage,
        "delivery_year": bld.delivery_year,
        "amenities": json.loads(bld.amenities_json or "[]"),
        "image_url": bld.image_url,
        "total_units": len(apts),
        "available_units": len(avail),
        "reserved_units": len(reserved),
        "sold_units": len(sold),
        "min_price_usd": min(prices),
        "max_price_usd": max(prices),
    }
    if distance_km is not None:
        payload["distance_km"] = distance_km
    return payload


def _serialize_apartment(apt: Apartment, include_building: bool = True) -> dict:
    data = {
        "id": apt.id,
        "building_id": apt.building_id,
        "unit_number": apt.unit_number,
        "floor": apt.floor,
        "tower": apt.tower,
        "orientation": apt.orientation,
        "typology": apt.typology,
        "total_area_m2": apt.total_area_m2,
        "covered_area_m2": apt.covered_area_m2,
        "terrace_area_m2": apt.terrace_area_m2,
        "bedrooms": apt.bedrooms,
        "bathrooms": apt.bathrooms,
        "parking_spots": apt.parking_spots,
        "has_storage": apt.has_storage,
        "price_usd": apt.price_usd,
        "maintenance_fee_usd": apt.maintenance_fee_usd,
        "price_per_m2_usd": round(apt.price_usd / apt.total_area_m2, 2),
        "layout_highlights": apt.layout_highlights,
        "status": apt.status,
    }
    if include_building and apt.building:
        data["building"] = {
            "id": apt.building.id,
            "name": apt.building.name,
            "address": apt.building.address,
            "district": apt.building.district,
            "city": apt.building.city,
            "latitude": apt.building.latitude,
            "longitude": apt.building.longitude,
            "total_floors": apt.building.total_floors,
            "construction_stage": apt.building.construction_stage,
            "delivery_year": apt.building.delivery_year,
        }
    return data


@app.get("/healthz")
@app.get("/api/catalog/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "catalog-geo-service"}


@app.get("/readyz")
@app.get("/api/catalog/readyz")
def readyz(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ready", "service": "catalog-geo-service"}


@app.get("/api/catalog/buildings")
def list_buildings(
    district: str | None = None,
    construction_stage: str | None = None,
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lng: float | None = Query(default=None, ge=-180.0, le=180.0),
    radius_km: float | None = Query(default=None, gt=0.0, le=100.0),
    min_lat: float | None = None,
    max_lat: float | None = None,
    min_lng: float | None = None,
    max_lng: float | None = None,
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(Building)
    if district:
        query = query.filter(Building.district.ilike(f"%{district.strip()}%"))
    if construction_stage:
        query = query.filter(Building.construction_stage == construction_stage)
    if min_lat is not None and max_lat is not None:
        query = query.filter(Building.latitude >= min_lat, Building.latitude <= max_lat)
    if min_lng is not None and max_lng is not None:
        query = query.filter(Building.longitude >= min_lng, Building.longitude <= max_lng)

    buildings = query.order_by(Building.name.asc()).all()
    results: list[dict] = []
    for bld in buildings:
        dist: float | None = None
        if lat is not None and lng is not None:
            dist = haversine_km(lat, lng, bld.latitude, bld.longitude)
            if radius_km is not None and dist > radius_km:
                continue
        results.append(_serialize_building(bld, distance_km=dist))

    if lat is not None and lng is not None:
        results.sort(key=lambda x: x.get("distance_km", 9999.0))
    return results


@app.post("/api/catalog/buildings", status_code=status.HTTP_201_CREATED)
def create_building(
    payload: BuildingCreateRequest,
    _claims: dict = Depends(require_staff_role),
    db: Session = Depends(get_db),
) -> dict:
    bld = Building(
        name=payload.name.strip(),
        developer_name=payload.developer_name.strip(),
        description=payload.description.strip(),
        address=payload.address.strip(),
        district=payload.district.strip(),
        city=payload.city.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        total_floors=payload.total_floors,
        construction_stage=payload.construction_stage,
        delivery_year=payload.delivery_year,
        amenities_json=json.dumps(payload.amenities),
        image_url=payload.image_url,
    )
    db.add(bld)
    db.commit()
    db.refresh(bld)
    return _serialize_building(bld)


@app.get("/api/catalog/buildings/{building_id}")
def get_building(building_id: str, db: Session = Depends(get_db)) -> dict:
    bld = db.query(Building).filter(Building.id == building_id).first()
    if not bld:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Edificio no encontrado")
    data = _serialize_building(bld)
    data["apartments"] = [
        _serialize_apartment(a, include_building=False)
        for a in sorted(bld.apartments, key=lambda x: (-x.floor, x.unit_number))
    ]
    return data


@app.get("/api/catalog/buildings/{building_id}/floors")
def get_building_floors_matrix(building_id: str, db: Session = Depends(get_db)) -> dict:
    bld = db.query(Building).filter(Building.id == building_id).first()
    if not bld:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Edificio no encontrado")

    by_floor: dict[int, list[dict]] = {}
    for apt in sorted(bld.apartments, key=lambda a: (a.tower, a.unit_number)):
        by_floor.setdefault(apt.floor, []).append(_serialize_apartment(apt, include_building=False))

    floors_list: list[dict] = []
    for fl in sorted(by_floor.keys(), reverse=True):
        units = by_floor[fl]
        floors_list.append({
            "floor": fl,
            "total_units": len(units),
            "available_units": sum(1 for u in units if u["status"] == "AVAILABLE"),
            "reserved_units": sum(1 for u in units if u["status"] == "RESERVED"),
            "sold_units": sum(1 for u in units if u["status"] == "SOLD"),
            "apartments": units,
        })

    return {"building": _serialize_building(bld), "floors": floors_list}


@app.get("/api/catalog/buildings/{building_id}/inquiries")
def list_building_inquiries(building_id: str, db: Session = Depends(get_db)) -> list[dict]:
    bld = db.query(Building).filter(Building.id == building_id).first()
    if not bld:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Edificio no encontrado")
    items = (
        db.query(BuildingInquiry)
        .filter(BuildingInquiry.building_id == building_id)
        .order_by(BuildingInquiry.created_at.desc())
        .all()
    )
    return [
        {
            "id": i.id,
            "building_id": i.building_id,
            "author_name": i.author_name,
            "author_email": i.author_email,
            "comment": i.comment,
            "created_at": i.created_at.isoformat(),
        }
        for i in items
    ]


@app.post("/api/catalog/buildings/{building_id}/inquiries", status_code=status.HTTP_201_CREATED)
def create_building_inquiry(
    building_id: str,
    payload: BuildingInquiryCreate,
    db: Session = Depends(get_db),
) -> dict:
    bld = db.query(Building).filter(Building.id == building_id).first()
    if not bld:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Edificio no encontrado")
    inq = BuildingInquiry(
        building_id=building_id,
        author_name=payload.author_name,
        author_email=payload.author_email.strip().lower(),
        comment=payload.comment,
    )
    db.add(inq)
    db.commit()
    db.refresh(inq)
    return {
        "id": inq.id,
        "building_id": inq.building_id,
        "author_name": inq.author_name,
        "author_email": inq.author_email,
        "comment": inq.comment,
        "created_at": inq.created_at.isoformat(),
    }


@app.get("/api/catalog/apartments")
def search_apartments(
    building_id: str | None = None,
    district: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    min_bedrooms: int | None = None,
    min_floor: int | None = None,
    max_floor: int | None = None,
    min_area: float | None = None,
    typology: Literal["STUDIO", "FLAT", "DUPLEX", "PENTHOUSE"] | None = None,
    orientation: Literal["EXTERIOR_STREET", "PARK_VIEW", "INTERIOR", "PANORAMIC"] | None = None,
    status: Literal["AVAILABLE", "RESERVED", "SOLD"] | None = None,
    # Mitigación SEC-05 (PR #2): whitelist estricta tipada; valores arbitrarios reciben 422
    sort_by: Literal["price_asc", "price_desc", "floor_desc", "floor_asc", "area_desc"] = "price_asc",
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(Apartment).join(Building)
    if building_id:
        query = query.filter(Apartment.building_id == building_id)
    if district:
        query = query.filter(Building.district.ilike(f"%{district.strip()}%"))
    if min_price is not None:
        query = query.filter(Apartment.price_usd >= min_price)
    if max_price is not None:
        query = query.filter(Apartment.price_usd <= max_price)
    if min_bedrooms is not None:
        query = query.filter(Apartment.bedrooms >= min_bedrooms)
    if min_floor is not None:
        query = query.filter(Apartment.floor >= min_floor)
    if max_floor is not None:
        query = query.filter(Apartment.floor <= max_floor)
    if min_area is not None:
        query = query.filter(Apartment.total_area_m2 >= min_area)
    if typology:
        query = query.filter(Apartment.typology == typology)
    if orientation:
        query = query.filter(Apartment.orientation == orientation)
    if status:
        query = query.filter(Apartment.status == status)

    sort_map = {
        "price_asc": Apartment.price_usd.asc(),
        "price_desc": Apartment.price_usd.desc(),
        "floor_desc": Apartment.floor.desc(),
        "floor_asc": Apartment.floor.asc(),
        "area_desc": Apartment.total_area_m2.desc(),
    }
    query = query.order_by(sort_map[sort_by])
    return [_serialize_apartment(a, include_building=True) for a in query.all()]


@app.post("/api/catalog/apartments", status_code=status.HTTP_201_CREATED)
def create_apartment(
    payload: ApartmentCreateRequest,
    _claims: dict = Depends(require_staff_role),
    db: Session = Depends(get_db),
) -> dict:
    bld = db.query(Building).filter(Building.id == payload.building_id).first()
    if not bld:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Edificio destino no existe")
    if payload.floor > bld.total_floors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"El piso {payload.floor} supera el total de pisos del edificio ({bld.total_floors})",
        )
    duplicate = (
        db.query(Apartment)
        .filter(
            Apartment.building_id == payload.building_id,
            Apartment.tower == payload.tower.strip(),
            Apartment.unit_number == payload.unit_number.strip(),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe esa unidad en la torre del edificio")

    apt = Apartment(
        building_id=payload.building_id,
        unit_number=payload.unit_number.strip(),
        floor=payload.floor,
        tower=payload.tower.strip(),
        orientation=payload.orientation,
        typology=payload.typology,
        total_area_m2=payload.total_area_m2,
        covered_area_m2=payload.covered_area_m2,
        terrace_area_m2=payload.terrace_area_m2,
        bedrooms=payload.bedrooms,
        bathrooms=payload.bathrooms,
        parking_spots=payload.parking_spots,
        has_storage=payload.has_storage,
        price_usd=payload.price_usd,
        maintenance_fee_usd=payload.maintenance_fee_usd,
        layout_highlights=payload.layout_highlights.strip(),
        status=payload.status,
    )
    db.add(apt)
    db.commit()
    db.refresh(apt)
    return _serialize_apartment(apt)


@app.get("/api/catalog/apartments/{apartment_id}")
def get_apartment(apartment_id: str, db: Session = Depends(get_db)) -> dict:
    apt = db.query(Apartment).filter(Apartment.id == apartment_id).first()
    if not apt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Departamento no encontrado")
    return _serialize_apartment(apt, include_building=True)


@app.patch("/api/catalog/apartments/{apartment_id}/status")
def update_apartment_status(
    apartment_id: str,
    payload: ApartmentStatusPatch,
    # Mitigación SEC-02 (PR #2): RBAC estricto exigiendo rol 'admin' o 'agent'
    _claims: dict = Depends(require_staff_role),
    db: Session = Depends(get_db),
) -> dict:
    apt = db.query(Apartment).filter(Apartment.id == apartment_id).first()
    if not apt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Departamento no encontrado")
    apt.status = payload.status
    db.commit()
    db.refresh(apt)
    return _serialize_apartment(apt)


@app.post("/api/catalog/internal/apartments/{apartment_id}/transition")
def internal_transition_apartment(
    apartment_id: str,
    payload: InternalTransitionRequest,
    x_internal_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    if x_internal_token != INTERNAL_SERVICE_TOKEN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Token interno de servicio inválido")
    apt = db.query(Apartment).filter(Apartment.id == apartment_id).first()
    if not apt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Departamento no encontrado")
    if payload.expected_current_status and apt.status != payload.expected_current_status:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"El departamento se encuentra en estado {apt.status}, se requería {payload.expected_current_status}",
        )
    apt.status = payload.target_status
    db.commit()
    db.refresh(apt)
    return _serialize_apartment(apt)
