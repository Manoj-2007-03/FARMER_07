"""Unified Brain REST endpoints & live dashboard data."""

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel

from app.data.crop_manuals import find_crop_manual, format_crop_manual_reply
from app.data.sample_data import MARKET_PRICES
from app.database import get_db
from app.services.farmer_profile import delete_farmer_profile, get_farmer_profile, upsert_farmer_profile
from app.services.brain import (
    get_complaint_status,
    get_market_price_response,
    get_scheme_response,
    get_weather_response,
    handle_query,
    register_complaint,
    subscribe_price_alert,
)
from app.services.vision import diagnose_plant_photo
from app.services.perf import get_metrics_snapshot

router = APIRouter(prefix="/api/brain", tags=["Brain"])


class QueryRequest(BaseModel):
    text: str
    channel: str = "whatsapp"
    farmer_phone: str = "+91-9876543210"
    district: str = "madurai"


class ComplaintRequest(BaseModel):
    channel: str = "whatsapp"
    farmer_phone: str = "+91-9876543210"
    district: str = "Madurai"
    category: str = "Fake Seed / Fertilizer"
    description: str


class PriceAlertRequest(BaseModel):
    farmer_phone: str = "+91-9876543210"
    district: str = "madurai"
    crop: str = "tomato"
    target_price_per_kg: float = 35.0
    channel: str = "whatsapp"


class FarmerProfileRequest(BaseModel):
    state: str | None = None
    district: str | None = None
    village: str | None = None
    preferred_language: str | None = None
    land_area: str | None = None
    irrigation_type: str | None = None
    soil_type: str | None = None
    current_crops: str | None = None


@router.post("/query")
async def query_brain(req: QueryRequest):
    return await handle_query(
        text=req.text,
        channel=req.channel,
        farmer_phone=req.farmer_phone,
        district=req.district,
    )


@router.get("/weather/{district}")
async def weather_lookup(district: str):
    return await get_weather_response(district)


@router.get("/prices/{crop}")
async def price_lookup(crop: str):
    return await get_market_price_response(crop)


@router.get("/scheme")
def scheme_lookup(q: str = "pm-kisan"):
    return get_scheme_response(q)


@router.post("/complaints")
def create_complaint(req: ComplaintRequest):
    return register_complaint(
        channel=req.channel,
        farmer_phone=req.farmer_phone,
        district=req.district,
        category=req.category,
        description=req.description,
    )


@router.get("/complaints/{tracking_id}")
def track_complaint(tracking_id: str):
    return get_complaint_status(tracking_id)


@router.post("/plant-diagnosis")
async def plant_diagnosis(
    file: UploadFile = File(...),
    note: str = Form(""),
    farmer_phone: str = Form("+91-9876543210"),
    channel: str = Form("whatsapp"),
):
    content = await file.read()
    return await diagnose_plant_photo(
        image_bytes=content,
        filename=file.filename or "plant.jpg",
        mime_type=file.content_type or "image/jpeg",
        note=note,
        farmer_phone=farmer_phone,
        channel=channel,
    )


@router.post("/price-alerts")
def create_price_alert(req: PriceAlertRequest):
    return subscribe_price_alert(
        farmer_phone=req.farmer_phone,
        district=req.district,
        crop=req.crop,
        target_price_per_kg=req.target_price_per_kg,
        channel=req.channel,
    )


@router.post("/price-alerts/trigger")
def trigger_price_alerts():
    """Evaluate active subscriptions against today's best market prices."""
    with get_db() as conn:
        subs = conn.execute(
            "SELECT farmer_phone, district, crop, target_price_per_kg, channel FROM price_alert_subscriptions WHERE active = 1"
        ).fetchall()

    notifications = []
    for sub in subs:
        crop_lower = sub["crop"].lower()
        matched_key = next(
            (k for k, v in MARKET_PRICES.items() if v["crop_en"].lower() == crop_lower or k in crop_lower),
            "tomato",
        )
        item = MARKET_PRICES[matched_key]
        best = max(item["markets"], key=lambda m: m["price"])
        if best["price"] >= sub["target_price_per_kg"]:
            notifications.append(
                {
                    "farmer_phone": sub["farmer_phone"],
                    "channel": sub["channel"],
                    "crop": item["crop_en"],
                    "best_market": best["market_en"],
                    "current_price": best["price"],
                    "target_price": sub["target_price_per_kg"],
                    "message_ta": (
                        f"விலை எச்சரிக்கை! {item['crop_ta']} விலை {best['market_ta']}-ல் "
                        f"₹{best['price']}/கிலோ ஆக உயர்ந்துள்ளது (உங்கள் இலக்கு ₹{sub['target_price_per_kg']:.0f})."
                    ),
                    "message_en": (
                        f"Price Alert! {item['crop_en']} is now ₹{best['price']}/kg at {best['market_en']} "
                        f"(above your target ₹{sub['target_price_per_kg']:.0f})."
                    ),
                }
            )
    return {"triggered_count": len(notifications), "notifications": notifications}


@router.get("/metrics")
def get_performance_metrics():
    """Return observed p50/p95 stage latencies and throughput counters."""
    return get_metrics_snapshot()


@router.get("/crop-manual/{crop}")
def lookup_crop_manual(crop: str, detailed: bool = True):
    """Retrieve a verified ICAR/TNAU/KVK cultivation manual for any supported Indian crop."""
    manual = find_crop_manual(crop)
    if not manual:
        return {"found": False, "crop": crop, "message": "Crop manual not found. Contact your nearest KVK or call 1800-180-1551."}
    rendered = format_crop_manual_reply(manual, detailed=detailed)
    return {"found": True, "crop": manual["name_en"], "manual": manual, **rendered}


@router.get("/profile/{farmer_phone}")
def read_farmer_profile(farmer_phone: str):
    return get_farmer_profile(farmer_phone)


@router.post("/profile/{farmer_phone}")
def save_farmer_profile(farmer_phone: str, req: FarmerProfileRequest):
    return upsert_farmer_profile(farmer_phone, **req.model_dump())


@router.delete("/profile/{farmer_phone}")
def remove_farmer_profile(farmer_phone: str):
    deleted = delete_farmer_profile(farmer_phone)
    return {"farmer_phone": farmer_phone, "deleted": deleted}


@router.get("/logs")
def get_recent_logs(limit: int = 50):
    """Return recent cross-channel farmer interaction logs."""
    safe_limit = max(1, min(limit, 200))
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, channel, farmer_phone, intent, user_input, reply_ta, reply_en, created_at "
            "FROM interaction_logs ORDER BY id DESC LIMIT ?",
            (safe_limit,),
        ).fetchall()
    return {"count": len(rows), "logs": [dict(r) for r in rows]}


@router.get("/dashboard")
def get_dashboard_state():
    with get_db() as conn:
        complaints = [
            dict(r)
            for r in conn.execute(
                "SELECT tracking_id, channel, farmer_phone, district, category, description, status, created_at "
                "FROM complaints ORDER BY id DESC LIMIT 15"
            ).fetchall()
        ]
        diagnoses = [
            dict(r)
            for r in conn.execute(
                "SELECT farmer_phone, channel, filename, crop_name, disease_name, confidence, follow_up_status, created_at "
                "FROM plant_diagnoses ORDER BY id DESC LIMIT 10"
            ).fetchall()
        ]
        alerts = [
            dict(r)
            for r in conn.execute(
                "SELECT farmer_phone, district, crop, target_price_per_kg, channel, created_at "
                "FROM price_alert_subscriptions WHERE active = 1 ORDER BY id DESC LIMIT 15"
            ).fetchall()
        ]
        logs = [
            dict(r)
            for r in conn.execute(
                "SELECT channel, farmer_phone, intent, user_input, reply_ta, reply_en, created_at "
                "FROM interaction_logs ORDER BY id DESC LIMIT 20"
            ).fetchall()
        ]
    return {
        "complaints": complaints,
        "diagnoses": diagnoses,
        "price_alerts": alerts,
        "logs": logs,
    }


@router.get("/mandis")
async def search_mandis(q: str = "", state: str | None = None, sync: bool = False):
    """Search the verified National Mandi Reference Directory (AGMARKNET / e-NAM / State Boards)."""
    from app.data.mandi_directory import (
        get_directory_stats,
        search_verified_mandis,
        sync_agmarknet_mandis_if_needed,
    )

    synced = await sync_agmarknet_mandis_if_needed(force=sync) if sync else 0
    results = search_verified_mandis(q, state_filter=state, limit=25) if q else []
    return {
        "stats": get_directory_stats(),
        "synced_new": synced,
        "results": results,
    }
