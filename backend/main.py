"""Backend FastAPI untuk aplikasi cek kualitas (grade) mangga Harumanis."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.inference import (
    DEFAULT_MODEL_PATH,
    muat_paket_model,
    prediksi_grade,
    ringkasan_model,
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

state: dict[str, Any] = {"paket": None}


def get_paket() -> dict[str, Any]:
    """Pastikan model dimuat baik saat startup lokal maupun cold-start serverless."""
    if state["paket"] is None:
        state["paket"] = muat_paket_model(DEFAULT_MODEL_PATH)
    return state["paket"]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_paket()
    yield
    state["paket"] = None


app = FastAPI(
    title="API Grading Mangga Harumanis",
    description=(
        "Layanan prediksi kualitas (Grade A / B / C) mangga Harumanis "
        "berdasarkan berat (gram), panjang (cm), dan lingkar (cm)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


class PrediksiRequest(BaseModel):
    berat: Any = Field(..., description="Berat buah mangga dalam gram (50–1500 g)", examples=[486.5])
    panjang: Any = Field(..., description="Panjang buah mangga dalam cm (3–30 cm)", examples=[14.0])
    lingkar: Any = Field(..., description="Lingkar tengah buah dalam cm (5–60 cm)", examples=[27.0])


@app.get("/api/health", tags=["Sistem"])
def health_check() -> dict[str, Any]:
    paket = get_paket()
    return {
        "status": "ok",
        "model_loaded": paket is not None,
    }


@app.get("/api/model-info", tags=["Model"])
def get_model_info() -> dict[str, Any]:
    return ringkasan_model(get_paket())


@app.post("/api/predict", tags=["Prediksi"])
def predict(payload: PrediksiRequest) -> dict[str, Any]:
    return prediksi_grade(
        get_paket(),
        berat=payload.berat,
        panjang=payload.panjang,
        lingkar=payload.lingkar,
    )


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")
