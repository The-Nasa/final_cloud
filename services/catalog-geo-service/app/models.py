"""SQLAlchemy models for Buildings (GPS), Apartments (internal layout) & Inquiries."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    developer_name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    address: Mapped[str] = mapped_column(String(220), nullable=False)
    district: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False, default="Lima")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    total_floors: Mapped[int] = mapped_column(Integer, nullable=False)
    construction_stage: Mapped[str] = mapped_column(String(30), nullable=False)
    delivery_year: Mapped[int] = mapped_column(Integer, nullable=False)
    amenities_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    image_url: Mapped[str] = mapped_column(String(400), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    apartments: Mapped[list["Apartment"]] = relationship(
        "Apartment", back_populates="building", cascade="all, delete-orphan"
    )
    inquiries: Mapped[list["BuildingInquiry"]] = relationship(
        "BuildingInquiry", back_populates="building", cascade="all, delete-orphan"
    )


class Apartment(Base):
    __tablename__ = "apartments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    building_id: Mapped[str] = mapped_column(String(36), ForeignKey("buildings.id"), index=True, nullable=False)
    unit_number: Mapped[str] = mapped_column(String(24), nullable=False)
    floor: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    tower: Mapped[str] = mapped_column(String(40), nullable=False, default="Torre Única")
    orientation: Mapped[str] = mapped_column(String(30), nullable=False)
    typology: Mapped[str] = mapped_column(String(24), nullable=False)
    total_area_m2: Mapped[float] = mapped_column(Float, nullable=False)
    covered_area_m2: Mapped[float] = mapped_column(Float, nullable=False)
    terrace_area_m2: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    bedrooms: Mapped[int] = mapped_column(Integer, nullable=False)
    bathrooms: Mapped[int] = mapped_column(Integer, nullable=False)
    parking_spots: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    has_storage: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    price_usd: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    maintenance_fee_usd: Mapped[float] = mapped_column(Float, nullable=False)
    layout_highlights: Mapped[str] = mapped_column(String(280), nullable=False)
    status: Mapped[str] = mapped_column(String(20), index=True, nullable=False, default="AVAILABLE")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    building: Mapped["Building"] = relationship("Building", back_populates="apartments")


class BuildingInquiry(Base):
    __tablename__ = "building_inquiries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    building_id: Mapped[str] = mapped_column(String(36), ForeignKey("buildings.id"), index=True, nullable=False)
    author_name: Mapped[str] = mapped_column(String(120), nullable=False)
    author_email: Mapped[str] = mapped_column(String(160), nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    building: Mapped["Building"] = relationship("Building", back_populates="inquiries")
