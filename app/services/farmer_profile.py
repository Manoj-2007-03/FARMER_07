"""Optional Farmer Profile persistence and natural-language profile extraction."""

import re
from typing import Any

from app.database import get_db, now_iso

_SOIL_PATTERNS = {
    "black soil": ["black soil", "black cotton", "karisal", "கரிசல்"],
    "red soil": ["red soil", "red loam", "semman", "செம்மண்"],
    "alluvial soil": ["alluvial", "vandal", "வண்டல்"],
    "sandy soil": ["sandy soil", "sandy loam", "manal", "மணல்"],
    "clay soil": ["clay soil", "kaliman", "களிமண்"],
    "laterite soil": ["laterite", "செம்புறை"],
    "loamy soil": ["loamy", "loam", "வளமான மண்"],
    "saline soil": ["saline", "உவர் மண்"],
    "alkaline soil": ["alkaline", "kalari", "களர் மண்"],
}

_IRRIGATION_PATTERNS = {
    "drip irrigation": ["drip", "சொட்டு நீர்"],
    "sprinkler irrigation": ["sprinkler", "தெளிப்பு நீர்"],
    "borewell": ["borewell", "bore well", "போர்வெல்", "ஆழ்துளை"],
    "canal / river": ["canal", "river", "வாய்க்கால்", "ஆற்றுப் பாசனம்"],
    "rainfed": ["rainfed", "maanavari", "மானாவாரி"],
}


_STAGE_PATTERNS = {
    "harvest": ["harvest", "harvesting", "ripe", "அறுவடை"],
    "fruiting / pod / grain filling": ["fruiting", "fruit stage", "pod stage", "grain filling", "panicle", "காய் பிடிக்கும்", "பழம்", "கதிர்", "மணி பிடிக்கும்"],
    "flowering": ["flowering", "flower stage", "bloom", "பூக்கும்", "பூ பருவம்", "poo"],
    "nursery / seedling": ["nursery", "seedling", "sprout", "நாற்றங்கால்", "முளை", "நாற்று"],
    "vegetative": ["vegetative", "leaf stage", "வளர்ச்சிப் பருவம்", "தழைப் பருவம்"],
}

_CROP_HINTS = {
    "Tomato": ["tomato", "tomoto", "thakkali", "தக்காளி"],
    "Paddy": ["paddy", "rice", "nel", "nellu", "நெல்"],
    "Banana": ["banana", "vazhai", "வாழை"],
    "Onion": ["onion", "vengayam", "வெங்காயம்"],
    "Chilli": ["chilli", "milagai", "மிளகாய்"],
    "Brinjal": ["brinjal", "eggplant", "kathirikkai", "கத்திரிக்காய்"],
    "Coconut": ["coconut", "thennai", "தென்னை"],
    "Sugarcane": ["sugarcane", "karumbu", "கரும்பு"],
    "Groundnut": ["groundnut", "peanut", "kadalai", "நிலக்கடலை"],
    "Cotton": ["cotton", "paruthi", "பருத்தி"],
    "Maize": ["maize", "corn", "makkacholam", "மக்காச்சோளம்"],
    "Turmeric": ["turmeric", "manjal", "மஞ்சள்"],
    "Pulses": ["blackgram", "greengram", "ulundu", "உளுந்து", "பாசிப்பயறு"],
    "Millets": ["ragi", "kambu", "cholam", "millet", "ராகி", "கம்பு"],
}


def get_farmer_profile(farmer_phone: str) -> dict[str, Any]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT farmer_phone, state, district, village, preferred_language, land_area, "
            "irrigation_type, soil_type, current_crops, cultivation_stage, previous_issues, "
            "previous_recommendations, updated_at "
            "FROM farmer_profiles WHERE farmer_phone = ?",
            (farmer_phone,),
        ).fetchone()
    if not row:
        return {"farmer_phone": farmer_phone}
    return {k: v for k, v in dict(row).items() if v is not None}


def delete_farmer_profile(farmer_phone: str) -> bool:
    """Allow farmers to delete their stored profile information."""
    with get_db() as conn:
        cur = conn.execute("DELETE FROM farmer_profiles WHERE farmer_phone = ?", (farmer_phone,))
        return cur.rowcount > 0


def upsert_farmer_profile(farmer_phone: str, **fields: str | None) -> dict[str, Any]:
    existing = get_farmer_profile(farmer_phone)
    merged = {
        "state": fields.get("state") or existing.get("state"),
        "district": fields.get("district") or existing.get("district"),
        "village": fields.get("village") or existing.get("village"),
        "preferred_language": fields.get("preferred_language") or existing.get("preferred_language") or "ta",
        "land_area": fields.get("land_area") or existing.get("land_area"),
        "irrigation_type": fields.get("irrigation_type") or existing.get("irrigation_type"),
        "soil_type": fields.get("soil_type") or existing.get("soil_type"),
        "current_crops": fields.get("current_crops") or existing.get("current_crops"),
        "cultivation_stage": fields.get("cultivation_stage") or existing.get("cultivation_stage"),
        "previous_issues": fields.get("previous_issues") or existing.get("previous_issues"),
        "previous_recommendations": fields.get("previous_recommendations") or existing.get("previous_recommendations"),
    }
    ts = now_iso()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO farmer_profiles (
                farmer_phone, state, district, village, preferred_language,
                land_area, irrigation_type, soil_type, current_crops,
                cultivation_stage, previous_issues, previous_recommendations, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(farmer_phone) DO UPDATE SET
                state = excluded.state,
                district = excluded.district,
                village = excluded.village,
                preferred_language = excluded.preferred_language,
                land_area = excluded.land_area,
                irrigation_type = excluded.irrigation_type,
                soil_type = excluded.soil_type,
                current_crops = excluded.current_crops,
                cultivation_stage = excluded.cultivation_stage,
                previous_issues = excluded.previous_issues,
                previous_recommendations = excluded.previous_recommendations,
                updated_at = excluded.updated_at
            """,
            (
                farmer_phone,
                merged["state"],
                merged["district"],
                merged["village"],
                merged["preferred_language"],
                merged["land_area"],
                merged["irrigation_type"],
                merged["soil_type"],
                merged["current_crops"],
                merged["cultivation_stage"],
                merged["previous_issues"],
                merged["previous_recommendations"],
                ts,
            ),
        )
    return get_farmer_profile(farmer_phone)


def record_farmer_issue(farmer_phone: str, issue_summary: str, recommendation_summary: str = "") -> None:
    """Append a concise issue/recommendation note to the farmer's profile memory."""
    if not farmer_phone or not issue_summary.strip():
        return
    existing = get_farmer_profile(farmer_phone)
    prev_issues = [p.strip() for p in (existing.get("previous_issues") or "").split(";") if p.strip()]
    clean_issue = issue_summary.strip()[:120]
    if clean_issue not in prev_issues:
        prev_issues.append(clean_issue)
    updates: dict[str, str | None] = {"previous_issues": "; ".join(prev_issues[-5:])}
    if recommendation_summary.strip():
        updates["previous_recommendations"] = recommendation_summary.strip()[:220]
    upsert_farmer_profile(farmer_phone, **updates)


def format_profile_context(profile: dict[str, Any]) -> str:
    """Build a compact profile context string for LLM reasoning (skips empty fields)."""
    parts: list[str] = []
    for key, label in (
        ("district", "District"),
        ("village", "Village"),
        ("current_crops", "Crop"),
        ("cultivation_stage", "Stage"),
        ("soil_type", "Soil"),
        ("irrigation_type", "Irrigation"),
        ("land_area", "Land"),
        ("previous_issues", "Recent issues"),
    ):
        val = profile.get(key)
        if val:
            parts.append(f"{label}: {val}")
    return " | ".join(parts)


def extract_and_save_profile_hints(farmer_phone: str, text: str, detected_location: str | None = None) -> dict[str, Any]:
    """Capture optional soil, irrigation, land area, crop, and growth stage naturally without nagging."""
    lowered = text.lower()
    updates: dict[str, str | None] = {}

    for soil_name, kws in _SOIL_PATTERNS.items():
        if any(k in lowered for k in kws):
            updates["soil_type"] = soil_name
            break

    for irr_name, kws in _IRRIGATION_PATTERNS.items():
        if any(k in lowered for k in kws):
            updates["irrigation_type"] = irr_name
            break

    for stage_name, kws in _STAGE_PATTERNS.items():
        if any(k in lowered for k in kws):
            updates["cultivation_stage"] = stage_name
            break

    for crop_label, kws in _CROP_HINTS.items():
        if any((re.search(rf"\b{re.escape(k)}\b", lowered) if k.isascii() else k in lowered) for k in kws):
            updates["current_crops"] = crop_label
            break

    area_m = re.search(r"(\d+(?:\.\d+)?)\s*(acres?|hectares?|ha|cents?|ஏக்கர்)", lowered)
    if area_m:
        updates["land_area"] = f"{area_m.group(1)} {area_m.group(2)}"

    if detected_location and detected_location not in {"madurai", ""}:
        updates["district"] = detected_location

    if updates:
        return upsert_farmer_profile(farmer_phone, **updates)
    return get_farmer_profile(farmer_phone)
