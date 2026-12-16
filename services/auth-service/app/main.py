"""DomusGeo Auth Microservice — Hardened Identity, JWT, RBAC & Rate Limiting (PR #2)."""
from __future__ import annotations

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import logging
import os
from threading import Lock
import time

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware
import uvicorn

from app.database import Base, SessionLocal, engine, get_db
from app.models import User
from app.security import create_access_token, get_current_claims, hash_password, verify_password

logger = logging.getLogger("domusgeo.auth")

CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:8080,http://localhost:5173").split(",")
    if o.strip() and o.strip() != "*"
]
RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
RATE_LIMIT_LOGIN_MAX = int(os.getenv("RATE_LIMIT_LOGIN_MAX", "5"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
TRUSTED_PROXY_HEADERS = os.getenv("TRUSTED_PROXY_HEADERS", "false").lower() == "true"


class LoginRateLimiter:
    """Sliding-window rate limiter protecting /api/auth/login against brute-force (SEC-04)."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check_and_record(self, key: str) -> bool:
        if not RATE_LIMIT_ENABLED:
            return True
        now = time.monotonic()
        cutoff = now - RATE_LIMIT_WINDOW_SECONDS
        with self._lock:
            bucket = self._attempts[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= RATE_LIMIT_LOGIN_MAX:
                return False
            bucket.append(now)
            return True


login_limiter = LoginRateLimiter()


def _resolve_client_ip(request: Request) -> str:
    if TRUSTED_PROXY_HEADERS:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            return xff.split(",")[0].strip()
    return (request.client.host if request.client else None) or "unknown"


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


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(..., min_length=2, max_length=140)
    email: str = Field(..., min_length=5, max_length=160)
    phone: str = Field(..., min_length=6, max_length=32)
    document_id: str = Field(..., min_length=6, max_length=24)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=3, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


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
    except Exception as exc:
        logger.warning("Aviso durante inicialización de usuarios semilla: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_demo_users()
    yield


app = FastAPI(title="DomusGeo Auth Service API", version="1.0.0", lifespan=lifespan)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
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

    user = User(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        phone=payload.phone.strip(),
        document_id=payload.document_id.strip(),
        password_hash=hash_password(payload.password),
        role="buyer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _to_user_response(user)


@app.post("/api/auth/login")
def login_user(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    rate_key = f"{_resolve_client_ip(request)}:{normalized_email}"
    if not login_limiter.check_and_record(rate_key):
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(RATE_LIMIT_WINDOW_SECONDS)},
            content={
                "type": "https://domusgeo.pe/errors/rate-limit-exceeded",
                "title": "Demasiados intentos de autenticación",
                "status": 429,
                "detail": "Se superó el límite de intentos permitidos. Intente nuevamente más tarde.",
            },
        )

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
    bind_host = os.getenv("UVICORN_HOST", "127.0.0.1")
    bind_port = int(os.getenv("UVICORN_PORT", "8000"))
    uvicorn.run(app, host=bind_host, port=bind_port)
