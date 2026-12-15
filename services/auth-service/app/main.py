"""DomusGeo Auth Microservice — Identity, JWT & User Directory."""
from __future__ import annotations

from contextlib import asynccontextmanager
import os

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
import uvicorn

from app.database import Base, SessionLocal, engine, get_db
from app.models import User
from app.security import create_access_token, get_current_claims, hash_password, verify_password


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=140)
    email: str = Field(..., min_length=5, max_length=160)
    phone: str = Field(..., min_length=6, max_length=32)
    document_id: str = Field(..., min_length=6, max_length=24)
    password: str = Field(..., min_length=8, max_length=128)
    # Baseline PR #1: role accepted from client payload without extra="forbid" (SEC-03)
    role: str = "buyer"


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    full_name: str
    email: str
    phone: str
    document_id: str
    role: str
    is_active: bool


def seed_demo_users() -> None:
    db = SessionLocal()
    try:
        demo_accounts = [
            (
                "Administrador DomusGeo",
                "admin@domusgeo.pe",
                "+51990000111",
                "40112233",
                os.getenv("DEMO_ADMIN_PASSWORD", "AdminDomus!2026"),
                "admin",
            ),
            (
                "Camila Salazar (Asesora Senior)",
                "asesor@domusgeo.pe",
                "+51990000222",
                "42334455",
                os.getenv("DEMO_AGENT_PASSWORD", "AsesorDomus!2026"),
                "agent",
            ),
            (
                "Mateo Quispe (Comprador)",
                "comprador@domusgeo.pe",
                "+51990000333",
                "71445566",
                os.getenv("DEMO_BUYER_PASSWORD", "CompradorDomus!2026"),
                "buyer",
            ),
        ]
        for full_name, email, phone, doc_id, raw_pw, role in demo_accounts:
            exists = db.query(User).filter(User.email == email).first()
            if not exists:
                db.add(
                    User(
                        full_name=full_name,
                        email=email,
                        phone=phone,
                        document_id=doc_id,
                        password_hash=hash_password(raw_pw),
                        role=role,
                    )
                )
        db.commit()
    except Exception:
        pass
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_demo_users()
    yield


app = FastAPI(title="DomusGeo Auth Service API", version="1.0.0", lifespan=lifespan)

# Baseline PR #1: permissive wildcard CORS without SecurityHeadersMiddleware (SEC-06)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        document_id=user.document_id,
        role=user.role,
        is_active=user.is_active,
    )


@app.get("/healthz")
@app.get("/api/auth/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "auth-service"}


@app.get("/readyz")
@app.get("/api/auth/readyz")
def readyz(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ready", "service": "auth-service"}


@app.post("/api/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserResponse:
    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Correo electrónico inválido")

    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El correo ya se encuentra registrado")

    assigned_role = payload.role if payload.role in {"buyer", "agent", "admin"} else "buyer"
    user = User(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        phone=payload.phone.strip(),
        document_id=payload.document_id.strip(),
        password_hash=hash_password(payload.password),
        role=assigned_role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _to_user_response(user)


@app.post("/api/auth/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)) -> dict:
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas")

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
        full_name=user.full_name,
        phone=user.phone,
        document_id=user.document_id,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _to_user_response(user).model_dump(),
    }


@app.get("/api/auth/me", response_model=UserResponse)
def get_me(claims: dict = Depends(get_current_claims), db: Session = Depends(get_db)) -> UserResponse:
    user = db.query(User).filter(User.id == claims.get("sub")).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    return _to_user_response(user)


@app.get("/api/auth/users", response_model=list[UserResponse])
def list_users(claims: dict = Depends(get_current_claims), db: Session = Depends(get_db)) -> list[UserResponse]:
    if claims.get("role") not in {"admin", "agent"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Rol insuficiente para listar usuarios")
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [_to_user_response(u) for u in users]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
