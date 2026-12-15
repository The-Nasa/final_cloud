"""SQLAlchemy models for Visits & Apartment Sales/Reservations."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    apartment_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    building_id: Mapped[str] = mapped_column(String(36), nullable=False)
    buyer_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    buyer_name: Mapped[str] = mapped_column(String(140), nullable=False)
    buyer_email: Mapped[str] = mapped_column(String(160), nullable=False)
    visit_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    scheduled_date: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str] = mapped_column(String(400), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="SCHEDULED")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    contract_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    apartment_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    building_id: Mapped[str] = mapped_column(String(36), nullable=False)
    building_name: Mapped[str] = mapped_column(String(160), nullable=False)
    unit_label: Mapped[str] = mapped_column(String(80), nullable=False)
    buyer_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    buyer_name: Mapped[str] = mapped_column(String(140), nullable=False)
    buyer_email: Mapped[str] = mapped_column(String(160), nullable=False)
    buyer_document: Mapped[str] = mapped_column(String(24), nullable=False)
    buyer_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    listed_price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    reservation_fee_usd: Mapped[float] = mapped_column(Float, nullable=False)
    financing_years: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    down_payment_pct: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    notes: Mapped[str] = mapped_column(String(400), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
