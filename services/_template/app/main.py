"""DomusGeo Golden Microservice Template."""
from fastapi import FastAPI

app = FastAPI(title="DomusGeo Service Template", version="1.0.0")


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict:
    return {"status": "ready"}
