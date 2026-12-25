"""Main FastAPI application for Farmer Helpline (Stage 1: Core Demo)."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db
from app.routers import brain_api, crop_guides_api, dial_ivr, whatsapp_bot
from app.services.crop_guide_service import sync_crop_guides_to_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    sync_crop_guides_to_db()
    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Two Doors, One Brain: Tamil-first Dial IVR + WhatsApp Bot for Farmers.",
    lifespan=lifespan,
)

app.include_router(brain_api.router)
app.include_router(crop_guides_api.router)
app.include_router(dial_ivr.router)
app.include_router(whatsapp_bot.router)

STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "stage": "Stage 1: Core Demo",
        "weather_mode": "Open-Meteo Live (All TN & India)",
        "market_mode": "Agmarknet + Live TN Market Feeds",
        "ai_mode": "Gemini Live" if settings.gemini_api_key else "Hybrid Agri Knowledge (Add GEMINI_API_KEY for Gemini Live)",
    }


@app.get("/", include_in_schema=False)
def serve_frontend():
    return FileResponse(STATIC_DIR / "index.html")
