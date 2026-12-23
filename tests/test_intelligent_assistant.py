"""Comprehensive validation tests for the upgraded Intelligent Farmer AI Assistant."""

import io

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app
from app.services.agri_rag import format_rag_prompt_block, retrieve_agri_context
from app.services.disease_risk import assess_weather_disease_risk
from app.services.farmer_profile import (
    delete_farmer_profile,
    extract_and_save_profile_hints,
    format_profile_context,
    get_farmer_profile,
    record_farmer_issue,
)
from app.services.vision import assess_image_quality, diagnose_plant_photo


def _make_png(color: tuple[int, int, int], size: tuple[int, int] = (200, 200), draw_lines: bool = False) -> bytes:
    img = Image.new("RGB", size, color)
    if draw_lines:
        d = ImageDraw.Draw(img)
        for i in range(0, size[0], 14):
            d.line([(i, 0), (size[0] - i, size[1])], fill=(25, 60, 20), width=3)
            d.ellipse([(i, i % size[1]), (i + 18, (i % size[1]) + 18)], fill=(120, 95, 30))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_image_quality_and_no_fabricated_disease():
    # 1. Blurry/flat image must be rejected BEFORE guessing a disease
    flat_img = _make_png((90, 140, 80), draw_lines=False)
    q_flat = assess_image_quality(flat_img)
    assert q_flat["ok"] is False and q_flat["reason"] == "blurry"

    # 2. Very dark image must be rejected
    dark_img = _make_png((8, 8, 8), draw_lines=True)
    assert assess_image_quality(dark_img)["reason"] == "too_dark"

    # 3. Tiny image must be rejected
    tiny_img = _make_png((90, 140, 80), size=(40, 40), draw_lines=True)
    assert assess_image_quality(tiny_img)["reason"] == "too_small"

    # 4. Textured blue (non-plant) image must NOT be diagnosed as Tomato Early Blight
    import asyncio
    blue_textured = _make_png((40, 80, 200), draw_lines=True)
    # Remove green line contrast by making pure blue/white pattern
    img_b = Image.new("RGB", (200, 200), (30, 60, 210))
    d = ImageDraw.Draw(img_b)
    for i in range(0, 200, 15):
        d.rectangle([(i, 0), (i + 6, 200)], fill=(200, 210, 240))
    buf = io.BytesIO()
    img_b.save(buf, format="PNG")
    res_np = asyncio.run(diagnose_plant_photo(buf.getvalue(), note="", farmer_phone="+910000009991"))
    assert res_np["is_plant_image"] is False
    assert "blight" not in res_np["disease_name"].lower()
    assert res_np["needs_better_photo"] is True


def test_weather_disease_risk_engine():
    # Unavailable weather must NEVER invent a risk alert
    assert assess_weather_disease_risk({"live": False, "humidity": 95, "rain_prob": 90}, crop="Tomato") is None

    # High humidity + rain on Tomato -> fungal/blight risk (NOT confirmed disease)
    risk = assess_weather_disease_risk(
        {"live": True, "temp_c": 26, "temp_max_c": 30, "humidity": 86, "rain_prob": 75, "rain_mm": 14, "wind_kmh": 12},
        crop="Tomato",
        growth_stage="flowering",
    )
    assert risk is not None
    assert risk["confirmed_disease"] is False
    assert risk["risk_level"] == "HIGH"
    assert "tomato" in risk["message_en"].lower()
    assert "தக்காளி" in risk["message_ta"]

    # High humidity on Paddy -> blast risk
    paddy_risk = assess_weather_disease_risk(
        {"live": True, "temp_c": 25, "temp_max_c": 29, "humidity": 84, "rain_prob": 60, "rain_mm": 8, "wind_kmh": 10},
        crop="Paddy",
    )
    assert paddy_risk is not None and "blast" in paddy_risk["message_en"].lower()

    # Extreme heat -> heat/moisture stress alert
    heat_risk = assess_weather_disease_risk(
        {"live": True, "temp_c": 39, "temp_max_c": 41, "humidity": 30, "rain_prob": 0, "rain_mm": 0, "wind_kmh": 8},
        crop="Banana",
    )
    assert heat_risk is not None and "heat" in heat_risk["message_en"].lower()


def test_multilingual_rag_retriever():
    en_hits = retrieve_agri_context("tomato yellow leaf spacing", active_crop="tomato", top_k=2)
    assert en_hits and "source" in en_hits[0]
    block = format_rag_prompt_block(en_hits)
    assert "VERIFIED LOCAL KNOWLEDGE" in block

    ta_hits = retrieve_agri_context("தக்காளி சாகுபடி", top_k=2)
    assert ta_hits

    scheme_hits = retrieve_agri_context("PM-KISAN eligibility", top_k=2)
    assert scheme_hits and any("kisan" in h["title"].lower() for h in scheme_hits)


def test_farmer_profile_memory_update_and_delete():
    phone = "+919876500077"
    delete_farmer_profile(phone)

    prof = extract_and_save_profile_hints(phone, "I have 2 acres of red soil with drip irrigation, growing tomato in flowering stage", "thanjavur")
    assert prof["district"] == "thanjavur"
    assert prof["soil_type"] == "red soil"
    assert prof["irrigation_type"] == "drip irrigation"
    assert prof["current_crops"] == "Tomato"
    assert prof["cultivation_stage"] == "flowering"
    assert "2 acres" in prof["land_area"]

    record_farmer_issue(phone, "Yellow leaves on tomato", "Check soil moisture and whiteflies")
    prof2 = get_farmer_profile(phone)
    assert "Yellow leaves on tomato" in (prof2.get("previous_issues") or "")
    ctx = format_profile_context(prof2)
    assert "Tomato" in ctx and "flowering" in ctx and "red soil" in ctx

    with TestClient(app) as client:
        r_del = client.delete(f"/api/brain/profile/{phone}")
        assert r_del.status_code == 200 and r_del.json()["deleted"] is True
        assert get_farmer_profile(phone).get("current_crops") is None


def test_multiturn_tanglish_and_misspelled_queries():
    phone = "+919876500088"
    delete_farmer_profile(phone)
    with TestClient(app) as client:
        # Misspelled Tanglish tomato symptom query
        r1 = client.post("/api/whatsapp/simulate", json={"text": "En tomoto plant leaves yellow ah maarudhu", "farmer_phone": phone})
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["intent"] == "ai_advisor"
        assert "tomato" in d1["reply_en"].lower()

        # Follow-up question without repeating crop name
        r2 = client.post("/api/whatsapp/simulate", json={"text": "What should I do now?", "farmer_phone": phone})
        assert r2.status_code == 200
        assert r2.json()["reply_en"]
    delete_farmer_profile(phone)
