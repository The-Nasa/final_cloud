"""HTTP REST client from sales-service to catalog-geo-service."""
from __future__ import annotations

import os
from fastapi import HTTPException, status
import httpx

CATALOG_GEO_SERVICE_URL = os.getenv("CATALOG_GEO_SERVICE_URL", "http://catalog-geo-service:8000").rstrip("/")
INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "domusgeo-internal-svc-token-dev")


def fetch_apartment_detail(apartment_id: str) -> dict:
    url = f"{CATALOG_GEO_SERVICE_URL}/api/catalog/apartments/{apartment_id}"
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio de catálogo inmobiliario temporalmente no disponible",
        ) from exc

    if resp.status_code == 404:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Departamento no existe en catálogo")
    if resp.status_code >= 400:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Error consultando catálogo inmobiliario")
    return resp.json()


def transition_apartment_status(
    apartment_id: str,
    target_status: str,
    expected_current_status: str | None = None,
) -> dict:
    url = f"{CATALOG_GEO_SERVICE_URL}/api/catalog/internal/apartments/{apartment_id}/transition"
    body: dict = {"target_status": target_status}
    if expected_current_status:
        body["expected_current_status"] = expected_current_status

    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(url, json=body, headers={"X-Internal-Token": INTERNAL_SERVICE_TOKEN})
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo sincronizar estado del departamento",
        ) from exc

    if resp.status_code == 409:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El departamento ya no se encuentra disponible para reserva",
        )
    if resp.status_code == 404:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Departamento no encontrado")
    if resp.status_code >= 400:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Fallo interno al actualizar inventario")
    return resp.json()
