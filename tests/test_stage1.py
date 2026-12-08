import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import get_settings
from app.main import app


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_farmer.db"
    monkeypatch.setenv("DATABASE_URL", str(db_file))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_health_and_frontend():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"

        home = client.get("/")
        assert home.status_code == 200
        assert "Farmer Helpline" in home.text


def test_dial_ivr_digits_and_tamil_speech():
    with TestClient(app) as client:
        # Welcome
        w = client.post("/api/dial/simulate", json={"district": "madurai"}).json()
        assert w["intent"] == "ivr_welcome"

        # Digit 1: Weather
        d1 = client.post("/api/dial/simulate", json={"digit": "1", "district": "madurai"}).json()
        assert d1["intent"] == "weather"
        assert "Madurai" in d1["reply_en"]

        # Digit 2: Market price
        d2 = client.post("/api/dial/simulate", json={"digit": "2"}).json()
        assert d2["intent"] == "market_price"
        assert "Tomato" in d2["reply_en"]

        # Digit 3: Scheme
        d3 = client.post("/api/dial/simulate", json={"digit": "3"}).json()
        assert d3["intent"] == "scheme"
        assert "PM-KISAN" in d3["reply_en"]

        # Digit 4: Complaint registration
        d4 = client.post("/api/dial/simulate", json={"digit": "4", "district": "madurai"}).json()
        assert d4["intent"] == "complaint_register"
        assert d4["tracking_id"].startswith("FH-2026-")

        # Natural Tamil/Tanglish voice query
        sp = client.post(
            "/api/dial/simulate",
            json={"speech_text": "Tomorrow mazhai varuma?", "district": "madurai"},
        ).json()
        assert sp["intent"] == "weather"


def test_twilio_twiml_webhooks():
    with TestClient(app) as client:
        voice = client.post("/api/webhooks/twilio/voice")
        assert voice.status_code == 200
        assert "<Gather" in voice.text
        assert 'language="ta-IN"' in voice.text

        gather = client.post("/api/webhooks/twilio/gather", data={"Digits": "1", "From": "+919876543210"})
        assert gather.status_code == 200
        assert "<Say" in gather.text


def test_whatsapp_bot_and_price_alerts():
    with TestClient(app) as client:
        # Subscribe to tomato price alert
        sub = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Alert me when tomato price crosses 35", "district": "madurai"},
        ).json()
        assert sub["intent"] == "price_alert_subscribe"

        # Trigger proactive alerts
        trig = client.post("/api/brain/price-alerts/trigger").json()
        assert trig["triggered_count"] >= 1
        assert trig["notifications"][0]["current_price"] >= 35

        # Meta webhook verification
        verify = client.get(
            "/api/webhooks/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "farmer-helpline-verify-2026",
                "hub.challenge": "12345",
            },
        )
        assert verify.status_code == 200
        assert verify.text == "12345"


def test_plant_photo_diagnosis_and_dashboard():
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(140, 105, 45)).save(buf, format="JPEG")
    buf.seek(0)

    with TestClient(app) as client:
        diag = client.post(
            "/api/brain/plant-diagnosis",
            files={"file": ("tomato_leaf_spot.jpg", buf, "image/jpeg")},
            data={"note": "brown spots on tomato leaf", "channel": "whatsapp"},
        )
        assert diag.status_code == 200
        body = diag.json()
        assert "Early Blight" in body["disease_name"]
        assert body["follow_up_status"] == "Scheduled (3 days)"

        dash = client.get("/api/brain/dashboard").json()
        assert len(dash["diagnoses"]) == 1


def test_whatsapp_incoming_webhook_and_logs(monkeypatch):
    sent_messages = []

    async def fake_send_whatsapp_text(to_phone: str, body: str) -> dict:
        sent_messages.append({"to": to_phone, "body": body})
        return {"sent": True, "status_code": 200, "message_id": "wamid.test1"}

    async def fake_send_language_list(to_phone: str, prompt_text: str = "") -> dict:
        return {"sent": True, "status_code": 200, "message_id": "wamid.list1"}

    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_text", fake_send_whatsapp_text)
    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_language_list", fake_send_language_list)

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "919876543210",
                                    "type": "text",
                                    "text": {"body": "Tomato prize today"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    with TestClient(app) as client:
        res = client.post("/api/webhooks/whatsapp", json=payload)
        assert res.status_code == 200
        body = res.json()
        assert body["processed"] == 1
        assert body["responses"][0]["reply"]["intent"] == "market_price"
        assert body["responses"][0]["delivery"]["sent"] is True
        assert len(sent_messages) == 1
        assert "தக்காளி" in sent_messages[0]["body"]
        assert body["responses"][0]["language_list_delivery"]["sent"] is True

        logs = client.get("/api/brain/logs?limit=5").json()
        assert logs["count"] >= 1
        assert logs["logs"][0]["intent"] == "market_price"


def test_advanced_agri_assistant_intent_memory_and_safety():
    with TestClient(app) as client:
        # 1. Symptom/growth questions must NOT misfire into market_price
        growth = client.post(
            "/api/whatsapp/simulate",
            json={"text": "My tomato plants are not growing properly", "farmer_phone": "+919000000001"},
        ).json()
        assert growth["intent"] == "ai_advisor"
        assert "Tomato" in growth["reply_en"]

        # 2. Per-farmer context memory: follow-up inherits Tomato for farmer 1
        follow_up = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Leaves are turning yellow", "farmer_phone": "+919000000001"},
        ).json()
        assert follow_up["intent"] == "ai_advisor"
        assert "Tomato" in follow_up["reply_en"] or "yellow" in follow_up["reply_en"].lower()

        # 3. Context isolation: another farmer asking "Leaves are turning yellow" does NOT inherit farmer 1's crop
        other_farmer = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Leaves are turning yellow", "farmer_phone": "+919000000002"},
        ).json()
        assert other_farmer["intent"] == "ai_advisor"
        assert "Which crop" in other_farmer["reply_en"]

        # 4. Tanglish fertilizer question -> safe soil test & biofertilizer guidance
        tanglish = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Nelluku enna fertilizer podanum?", "farmer_phone": "+919000000003"},
        ).json()
        assert tanglish["intent"] == "ai_advisor"
        assert "Soil Health Card" in tanglish["reply_en"]

        # 5. Crop selection asks missing district/soil/water/season details
        land = client.post(
            "/api/whatsapp/simulate",
            json={"text": "I have 2 acres of land. What crop should I cultivate?", "farmer_phone": "+919000000004"},
        ).json()
        assert land["intent"] == "ai_advisor"
        assert "Soil type" in land["reply_en"]

        # 6. Livestock illness recommends qualified veterinarian
        vet = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Dairy cow has fever and not eating", "farmer_phone": "+919000000005"},
        ).json()
        assert vet["intent"] == "ai_advisor"
        assert "Veterinarian" in vet["reply_en"]

        # 7. Honest Koyambedu scope & KCC scheme support
        koy = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Koyambedu market prize", "farmer_phone": "+919000000006"},
        ).json()
        assert koy["intent"] == "market_price"
        assert "Koyambedu" in koy["reply_en"]

        kcc = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Kisan Credit Card scheme", "farmer_phone": "+919000000007"},
        ).json()
        assert kcc["intent"] == "scheme"
        assert kcc["scheme_id"] == "kcc"


def test_live_location_weather_thenkasi_and_live_koyambedu_prices(monkeypatch):
    with TestClient(app) as client:
        # 1. Tenkasi / Thenkasi must return Tenkasi weather, NEVER silently fall back to Madurai
        tk = client.post(
            "/api/whatsapp/simulate",
            json={"text": "weather in thenkasi", "farmer_phone": "+919000000008"},
        ).json()
        assert tk["intent"] == "weather"
        assert "Tenkasi" in tk["reply_en"]
        assert "Madurai" not in tk["reply_en"]

        # 2. Koyambedu Market price (spelled "price", not just "prize") & Tomato price return REAL live rates
        koy_live = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Koyambedu Market price", "farmer_phone": "+919000000008"},
        ).json()
        assert koy_live["intent"] == "market_price"
        assert koy_live["live"] is True
        assert "Koyambedu" in koy_live["reply_en"]
        assert "Wholesale" in koy_live["reply_en"]
        assert 1 <= len(koy_live["data"]["items"]) <= 18
        assert len(koy_live["data"]["items"]) == 18

        # 3. For grains without Agmarknet API key (e.g. Paddy), zero-fabrication guard must NOT invent rates
        monkeypatch.setenv("DATA_GOV_API_KEY", "")
        get_settings.cache_clear()
        paddy = client.post(
            "/api/whatsapp/simulate",
            json={"text": "Paddy price today", "farmer_phone": "+919000000008"},
        ).json()
        assert paddy["intent"] == "market_price"
        assert paddy["live"] is False
        assert "No estimated prices are generated" in paddy["reply_en"]
        assert "மன்னிக்கவும்." in paddy["reply_ta"]


def test_whatsapp_presentation_formatting_rules(monkeypatch):
    sent_bodies = []
    sent_lists = []

    async def fake_send(to_phone: str, body: str) -> dict:
        sent_bodies.append(body)
        return {"sent": True, "status_code": 200, "message_id": f"wamid.{len(sent_bodies)}"}

    async def fake_send_list(to_phone: str, prompt_text: str = "") -> dict:
        sent_lists.append(to_phone)
        return {"sent": True, "status_code": 200, "message_id": f"wamid.list.{len(sent_lists)}"}

    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_text", fake_send)
    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_language_list", fake_send_list)

    queries = [
        "Koyambedu Market prize",
        "weather in thenkasi",
        "PM-KISAN scheme details",
        "Nelluku enna fertilizer podanum?",
    ]
    with TestClient(app) as client:
        for q in queries:
            payload = {
                "entry": [
                    {
                        "changes": [
                            {
                                "value": {
                                    "messages": [
                                        {"from": "919999999999", "type": "text", "text": {"body": q}}
                                    ]
                                }
                            }
                        ]
                    }
                ]
            }
            res = client.post("/api/webhooks/whatsapp", json=payload)
            assert res.status_code == 200

    assert len(sent_bodies) == 4
    assert len(sent_lists) == 4  # Actual clickable interactive list sent after every message
    for body in sent_bodies:
        assert "**" not in body  # Must use WhatsApp single-asterisk bold only
        assert "<" not in body  # No HTML tags
        assert "\n#" not in body  # No Markdown # headings
        assert "1️⃣ English" not in body  # Text options removed in favor of interactive list

    # Default language must be Tamil
    assert "இன்றைய காய்கறி சந்தை விலைகள்" in sent_bodies[0]
    assert "உள்ளூர் வானிலை தகவல்" in sent_bodies[1]
    assert "அரசு வேளாண் திட்டம்" in sent_bodies[2]
    assert "உரம் மற்றும் மண் மேலாண்மை ஆலோசனை" in sent_bodies[3]


def test_clickable_interactive_language_list_and_isolation(monkeypatch):
    from app.services.whatsapp_client import LANGUAGE_LIST_ROWS

    sent_messages = []
    sent_lists = []

    async def fake_send(to_phone: str, body: str) -> dict:
        sent_messages.append({"to": to_phone, "body": body})
        return {"sent": True, "status_code": 200, "message_id": f"wamid.bot.{len(sent_messages)}"}

    async def fake_send_list(to_phone: str, prompt_text: str = "") -> dict:
        sent_lists.append({"to": to_phone, "rows": LANGUAGE_LIST_ROWS})
        return {"sent": True, "status_code": 200, "message_id": f"wamid.list.{len(sent_lists)}"}

    async def fake_translate(english_card: str, target_lang: str) -> str:
        return f"[{target_lang.upper()} TRANSLATED]\n{english_card}"

    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_text", fake_send)
    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_language_list", fake_send_list)
    monkeypatch.setattr("app.services.whatsapp_formatter.translate_formatted_message", fake_translate)

    def _text_msg(phone: str, text: str) -> dict:
        return {
            "entry": [{"changes": [{"value": {"messages": [{"from": phone, "type": "text", "text": {"body": text}}]}}]}]
        }

    def _interactive_msg(phone: str, row_id: str, title: str) -> dict:
        return {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": phone,
                                        "type": "interactive",
                                        "interactive": {
                                            "type": "list_reply",
                                            "list_reply": {"id": row_id, "title": title},
                                        },
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }

    assert [r["id"] for r in LANGUAGE_LIST_ROWS] == [
        "translate_english",
        "translate_telugu",
        "translate_kannada",
        "translate_malayalam",
        "translate_hindi",
        "translate_marathi",
        "translate_bengali",
        "translate_gujarati",
        "translate_punjabi",
        "translate_odia",
    ]
    assert len(LANGUAGE_LIST_ROWS) == 10  # WhatsApp Cloud API max 10 selectable rows
    assert all(len(r["title"]) <= 24 for r in LANGUAGE_LIST_ROWS)  # Meta row title limit

    with TestClient(app) as client:
        # 1. Farmer A asks in English -> default Tamil response + clickable interactive language list
        r1 = client.post("/api/webhooks/whatsapp", json=_text_msg("911111111111", "What is PM-KISAN?"))
        assert r1.status_code == 200
        assert "அரசு வேளாண் திட்டம்" in sent_messages[-1]["body"]
        assert "PM-KISAN" in sent_messages[-1]["body"]
        assert len(sent_lists) == 1

        # 2. Farmer A taps "translate_english" -> immediate English translation (no typing!)
        r_en = client.post("/api/webhooks/whatsapp", json=_interactive_msg("911111111111", "translate_english", "English"))
        assert r_en.status_code == 200
        assert r_en.json()["responses"][0]["selected_row_id"] == "translate_english"
        assert "AGRICULTURAL GOVERNMENT SCHEME" in sent_messages[-1]["body"]
        assert "₹6,000" in sent_messages[-1]["body"]

        # 3. Farmer A taps all remaining 9 Indian languages repeatedly (always from exact original response)
        for row_id, title, code in [
            ("translate_telugu", "తెలుగు (Telugu)", "TE"),
            ("translate_kannada", "ಕನ್ನಡ (Kannada)", "KN"),
            ("translate_malayalam", "മലയാളം (Malayalam)", "ML"),
            ("translate_hindi", "हिन्दी (Hindi)", "HI"),
            ("translate_marathi", "मराठी (Marathi)", "MR"),
            ("translate_bengali", "বাংলা (Bengali)", "BN"),
            ("translate_gujarati", "ગુજરાતી (Gujarati)", "GU"),
            ("translate_punjabi", "ਪੰਜਾਬੀ (Punjabi)", "PA"),
            ("translate_odia", "ଓଡ଼ିଆ (Odia)", "OR"),
        ]:
            res = client.post("/api/webhooks/whatsapp", json=_interactive_msg("911111111111", row_id, title))
            assert res.status_code == 200
            assert res.json()["responses"][0]["target_lang"] == code.lower()
            assert f"[{code} TRANSLATED]" in sent_messages[-1]["body"]
            assert "AGRICULTURAL GOVERNMENT SCHEME" in sent_messages[-1]["body"]
            assert "₹6,000" in sent_messages[-1]["body"]

        # 4. Farmer B (no prior message) taps translate_telugu -> polite prompt, zero leak from Farmer A
        r_b = client.post("/api/webhooks/whatsapp", json=_interactive_msg("912222222222", "translate_telugu", "తెలుగు (Telugu)"))
        assert r_b.status_code == 200
        assert "முந்தைய பதில் எதுவும் இல்லை" in sent_messages[-1]["body"]
        assert "PM-KISAN" not in sent_messages[-1]["body"]


def test_webhook_dedup_async_fast_ack_simple_route_and_metrics(monkeypatch):
    sent = []

    async def fake_send(to_phone: str, body: str) -> dict:
        sent.append({"to": to_phone, "body": body})
        return {"sent": True, "status_code": 200, "message_id": f"wamid.{len(sent)}"}

    async def fake_list(to_phone: str, prompt_text: str = "") -> dict:
        return {"sent": True, "status_code": 200, "message_id": "wamid.list"}

    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_text", fake_send)
    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_language_list", fake_list)

    with TestClient(app) as client:
        # 1. Duplicate wamid must only execute once
        dup_payload = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {"id": "wamid.dup.001", "from": "913333333333", "type": "text", "text": {"body": "What is vermicompost?"}}
                                ]
                            }
                        }
                    ]
                }
            ]
        }
        first = client.post("/api/webhooks/whatsapp", json=dup_payload).json()
        assert first["processed"] == 1
        assert first["deduplicated"] == 0
        assert "மண்புழு உரம்" in sent[0]["body"]

        second = client.post("/api/webhooks/whatsapp", json=dup_payload).json()
        assert second["processed"] == 0
        assert second["deduplicated"] == 1
        assert len(sent) == 1

        # 2. Live Meta async webhook ("object": "whatsapp_business_account") acks immediately (<500ms)
        live_meta_payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {"id": "wamid.live.002", "from": "914444444444", "type": "text", "text": {"body": "Vanakkam"}}
                                ]
                            }
                        }
                    ]
                }
            ],
        }
        ack = client.post("/api/webhooks/whatsapp", json=live_meta_payload).json()
        assert ack["status"] == "accepted"
        assert ack["queued"] == 1
        assert ack["ack_ms"] < 500

        # 3. Performance metrics endpoint reports real p50/p95 & counters
        metrics = client.get("/api/brain/metrics").json()
        assert metrics["counters"]["dedup_skipped"] >= 1
        assert metrics["counters"]["simple_fast_hits"] >= 1
        assert metrics["latencies"]["webhook_ack_ms"]["count"] >= 2


def test_tamil_voice_weather_v_trigger_and_ogg_opus(monkeypatch):
    import asyncio
    from app.services.voice_tts import build_spoken_tamil_weather, parse_voice_weather_trigger, synthesize_tamil_voice_note

    # 1. Trigger parsing checks
    assert parse_voice_weather_trigger("V Weather in Chennai")["is_voice_weather"] is True
    assert parse_voice_weather_trigger("V Weather in Coimbatore")["is_voice_weather"] is True
    assert parse_voice_weather_trigger("V நாளைய வானிலை சென்னை")["is_voice_weather"] is True
    assert parse_voice_weather_trigger("Weather in Chennai")["is_voice_weather"] is False
    assert parse_voice_weather_trigger("v Weather in Chennai")["is_voice_weather"] is False
    assert parse_voice_weather_trigger("What is vermicompost?")["is_voice_weather"] is False
    assert parse_voice_weather_trigger("V Vegetable price in Chennai")["is_voice_weather"] is False

    # 2. Real edge-tts + ffmpeg OGG Opus synthesis test
    spoken = build_spoken_tamil_weather("🌤️ *சென்னை*\n🌡️ *வெப்பநிலை:* *30°C*\n💧 *ஈரப்பதம்:* 75%")
    assert "°C" not in spoken and "*" not in spoken and "டிகிரி செல்சியஸ்" in spoken
    audio_bundle = asyncio.run(synthesize_tamil_voice_note(spoken))
    assert audio_bundle is not None
    audio_bytes, mime_type, filename = audio_bundle
    assert len(audio_bytes) > 1000
    assert mime_type == "audio/ogg"
    assert audio_bytes[:4] == b"OggS"  # True OGG container, not renamed MP3

    # 3. End-to-end webhook checks: text delivered FIRST, voice SECOND, non-V / non-weather send no voice
    events = []

    async def fake_send_text(to_phone: str, body: str) -> dict:
        events.append(("text", to_phone, body))
        return {"sent": True, "status_code": 200, "message_id": f"wamid.t.{len(events)}"}

    async def fake_upload(file_bytes: bytes, mime_type: str, filename: str) -> dict:
        events.append(("upload", mime_type, len(file_bytes)))
        return {"uploaded": True, "status_code": 200, "media_id": "media.voice.1"}

    async def fake_send_audio(to_phone: str, media_id: str, is_voice_note: bool = True) -> dict:
        events.append(("audio", to_phone, media_id, is_voice_note))
        return {"sent": True, "status_code": 200, "message_id": "wamid.a.1"}

    async def fake_list(to_phone: str, prompt_text: str = "") -> dict:
        events.append(("list", to_phone))
        return {"sent": True, "status_code": 200, "message_id": "wamid.l.1"}

    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_text", fake_send_text)
    monkeypatch.setattr("app.routers.whatsapp_bot.upload_whatsapp_media", fake_upload)
    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_audio", fake_send_audio)
    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_language_list", fake_list)

    def _msg(body_text: str) -> dict:
        return {"entry": [{"changes": [{"value": {"messages": [{"from": "915555555555", "type": "text", "text": {"body": body_text}}]}}]}]}

    with TestClient(app) as client:
        # V Weather in Chennai -> text first, then upload + audio voice note
        events.clear()
        res = client.post("/api/webhooks/whatsapp", json=_msg("V Weather in Chennai")).json()
        assert res["responses"][0]["voice_delivery"]["sent"] is True
        kinds = [e[0] for e in events]
        assert kinds[:3] == ["text", "upload", "audio"]
        assert events[2][3] is True  # is_voice_note=True

        # Weather in Chennai (no V) -> text only, NO audio
        events.clear()
        client.post("/api/webhooks/whatsapp", json=_msg("Weather in Chennai"))
        assert "audio" not in [e[0] for e in events]

        # V Vegetable price in Chennai -> market prices, NO audio
        events.clear()
        res_veg = client.post("/api/webhooks/whatsapp", json=_msg("V Vegetable price in Chennai")).json()
        assert res_veg["responses"][0]["reply"]["intent"] == "market_price"
        assert "audio" not in [e[0] for e in events]

        # Invalid location with V -> clarification text only, NO audio
        events.clear()
        res_inv = client.post("/api/webhooks/whatsapp", json=_msg("V Weather in ZzzInvalidPlaceXyz999")).json()
        assert res_inv["responses"][0]["reply"]["live"] is False
        assert "audio" not in [e[0] for e in events]


def test_all_india_weather_manuals_soil_and_farmer_profile():
    with TestClient(app) as client:
        # 1. All-India multi-state weather + 5-day forecast metadata
        pune = client.post(
            "/api/brain/query",
            json={"text": "weather in Pune, Maharashtra", "farmer_phone": "+917777777771"},
        ).json()
        assert pune["intent"] == "weather"
        assert pune["live"] is True
        assert "Pune" in pune["district"]
        assert len(pune["data"]["forecast_5day"]) == 5

        guntur = client.post(
            "/api/brain/query",
            json={"text": "weather in Guntur", "farmer_phone": "+917777777771"},
        ).json()
        assert guntur["intent"] == "weather"
        assert "Guntur" in guntur["district"]

        # 2. Optional farmer profile saved naturally & via API
        prof_res = client.post(
            "/api/brain/profile/+917777777772",
            json={"state": "Tamil Nadu", "district": "madurai", "soil_type": "red soil", "irrigation_type": "drip irrigation"},
        )
        assert prof_res.status_code == 200
        assert prof_res.json()["soil_type"] == "red soil"

        # 3. Crop cultivation manuals (Paddy, Groundnut, Tomato) + regional adaptation from profile
        for crop in ["paddy", "groundnut", "tomato"]:
            man = client.get(f"/api/brain/crop-manual/{crop}").json()
            assert man["found"] is True
            assert "Seed Rate" in man["reply_en"]

        tom_chat = client.post(
            "/api/brain/query",
            json={"text": "Give complete tomato cultivation manual", "farmer_phone": "+917777777772"},
        ).json()
        assert "red soil" in tom_chat["reply_en"]
        assert "drip irrigation" in tom_chat["reply_en"]

        # 4. Soil intelligence (Tomato pH, Black soil, Low nitrogen)
        ph = client.post(
            "/api/brain/query",
            json={"text": "What is the ideal pH for tomato cultivation?", "farmer_phone": "+917777777773"},
        ).json()
        assert "6.0 to 7.0" in ph["reply_en"]

        blk = client.post(
            "/api/brain/query",
            json={"text": "Which crops are suitable for black soil?", "farmer_phone": "+917777777773"},
        ).json()
        assert "Cotton" in blk["reply_en"]

        low_n = client.post(
            "/api/brain/query",
            json={"text": "My soil has low nitrogen. What should I do?", "farmer_phone": "+917777777773"},
        ).json()
        assert "Soil Health Card" in low_n["reply_en"]


def test_india_wide_mandi_price_intelligence_15_cases(monkeypatch):
    """Verify all 15 Section-18 India-Wide Mandi Price Intelligence scenarios."""
    from app.services import mandi_intel, market_live
    from app.services.whatsapp_formatter import format_whatsapp_reply

    monkeypatch.setenv("DATA_GOV_API_KEY", "")
    get_settings.cache_clear()

    with TestClient(app) as client:
        # Directory endpoint check
        mdir = client.get("/api/brain/mandis?q=Koyambedu").json()
        assert mdir["stats"]["total_mandis"] >= 20
        assert any("Koyambedu" in r["official_name"] for r in mdir["results"])

        # 1. Tomato price in Koyambedu (Live)
        r1 = client.post("/api/brain/query", json={"text": "Today's tomato price in Koyambedu", "farmer_phone": "+919111111101"}).json()
        assert r1["intent"] == "market_price"
        assert r1["live"] is True
        assert "Koyambedu" in r1["reply_en"]
        fmt1 = format_whatsapp_reply(r1, lang="en")
        assert "AGRICULTURAL MARKET PRICE REPORT" in fmt1
        assert "Arrival Date:" in fmt1

        # 2. Onion price in Coimbatore (Live)
        r2 = client.post("/api/brain/query", json={"text": "Onion price in Coimbatore mandi", "farmer_phone": "+919111111102"}).json()
        assert r2["intent"] == "market_price"
        assert r2["live"] is True
        assert "Coimbatore" in r2["reply_en"]

        # 3. Paddy price in Thanjavur (no API key -> exact unavailable Tamil msg, zero fabrication)
        r3 = client.post("/api/brain/query", json={"text": "What is the current paddy price in Thanjavur?", "farmer_phone": "+919111111103"}).json()
        assert r3["intent"] == "market_price"
        assert r3["live"] is False
        assert mandi_intel.UNAVAILABLE_TAMIL_MSG in r3["reply_ta"]

        # 4. Potato price in Delhi (Live All-India)
        r4 = client.post("/api/brain/query", json={"text": "Show today's potato wholesale price in Delhi", "farmer_phone": "+919111111104"}).json()
        assert r4["intent"] == "market_price"
        assert r4["live"] is True
        assert "Delhi" in r4["reply_en"]

        # 5. Soybean price in Indore (mocked AGMARKNET response -> ₹/quintal + calculated ₹/kg)
        async def fake_agm_soy(*args, **kwargs):
            return {
                "live": True,
                "reason": "ok",
                "crop_ta": "சோயாபீன்",
                "crop_en": "Soybean",
                "records": [{
                    "market": "Indore (Laxmibai Nagar)",
                    "district": "Indore",
                    "state": "Madhya Pradesh",
                    "commodity": "Soyabean",
                    "variety": "Yellow",
                    "grade": "FAQ",
                    "arrival_date": "2026-12-03",
                    "arrival_qty": 450,
                    "arrival_unit": "Tonnes",
                    "min_per_kg": 42.0,
                    "max_per_kg": 46.5,
                    "modal_per_kg": 44.5,
                    "min_per_quintal": 4200,
                    "max_per_quintal": 4650,
                    "modal_per_quintal": 4450,
                    "unit": "quintal",
                    "source": "AGMARKNET (data.gov.in)",
                }],
            }

        monkeypatch.setattr(mandi_intel, "fetch_live_agmarknet_prices", fake_agm_soy)
        r5 = client.post("/api/brain/query", json={"text": "Soybean price in Indore", "farmer_phone": "+919111111105"}).json()
        assert r5["live"] is True
        assert "4450/quintal" in r5["reply_en"]
        assert "Calculated: ₹44.5/kg" in r5["reply_en"]

        # Restore real fetch_live_agmarknet_prices for remaining checks
        monkeypatch.setattr(mandi_intel, "fetch_live_agmarknet_prices", market_live.fetch_live_agmarknet_prices)

        # 6. Multi-market tomato comparison
        r6 = client.post("/api/brain/query", json={"text": "Compare tomato prices in Chennai, Coimbatore and Madurai", "farmer_phone": "+919111111106"}).json()
        assert r6["live"] is True
        assert r6["data"]["mode"] == "compare"
        fmt6 = format_whatsapp_reply(r6, lang="en")
        assert "MARKET PRICE COMPARISON" in fmt6
        assert "| Market | Minimum | Maximum | Modal |" in fmt6

        # 7. Highest reported onion price in Tamil Nadu
        r7 = client.post("/api/brain/query", json={"text": "Which mandi offers the highest reported price for onion in Tamil Nadu?", "farmer_phone": "+919111111107"}).json()
        assert r7["live"] is True
        assert "Highest reported price among the verified records checked" in r7["reply_en"]

        # 8. Historical market-price lookup (reads verified history recorded by r1 above)
        r8 = client.post("/api/brain/query", json={"text": "Yesterday's tomato price in Koyambedu", "farmer_phone": "+919111111108"}).json()
        assert r8["intent"] == "market_price"
        assert r8["live"] is True
        assert r8["data"]["mode"] == "historical"

        # 9. Commodity-name search in Tamil
        r9 = client.post("/api/brain/query", json={"text": "சென்னையில் இன்று தக்காளி விலை என்ன?", "farmer_phone": "+919111111109"}).json()
        assert r9["intent"] == "market_price"
        assert r9["live"] is True

        # 10. Market-name spelling variations ("koyambed")
        r10 = client.post("/api/brain/query", json={"text": "tomato price in koyambed", "farmer_phone": "+919111111110"}).json()
        assert r10["live"] is True
        assert "Koyambedu" in r10["reply_en"]

        # 11. Market with no recent records (unknown market)
        r11 = client.post("/api/brain/query", json={"text": "Tomato price in Atlantis Mandi", "farmer_phone": "+919111111111"}).json()
        assert r11["live"] is False
        assert mandi_intel.UNAVAILABLE_TAMIL_MSG in r11["reply_ta"]

        # 12. Conflicting source records shown separately
        monkeypatch.setattr(mandi_intel, "fetch_live_agmarknet_prices", fake_agm_soy)
        async def fake_city_conflict(*args, **kwargs):
            return [{
                "market": "Indore",
                "market_ta": "இந்தூர்",
                "slug": "indore",
                "district": "Indore",
                "state": "Madhya Pradesh",
                "commodity": "Soybean",
                "item_name": "Soybean",
                "variety": "FAQ",
                "arrival_date": "2026-12-03",
                "wholesale_per_kg": 70.0,
                "wholesale_per_quintal_calc": 7000,
                "retail_range": "₹75",
                "unit": "1kg",
                "source": "Live Feed",
            }]
        monkeypatch.setattr(mandi_intel, "fetch_live_city_commodity_records", fake_city_conflict)
        r12 = client.post("/api/brain/query", json={"text": "Soybean price in Indore", "farmer_phone": "+919111111112"}).json()
        assert r12["data"]["mode"] == "conflict_sources"
        assert "shown separately" in r12["reply_en"]

        # 13. API failure handled gracefully without crash or fabrication
        monkeypatch.setattr(mandi_intel, "fetch_live_agmarknet_prices", market_live.fetch_live_agmarknet_prices)
        async def fake_city_empty(*args, **kwargs):
            return []
        monkeypatch.setattr(mandi_intel, "fetch_live_city_commodity_records", fake_city_empty)
        r13 = client.post("/api/brain/query", json={"text": "Tomato price in Koyambedu", "farmer_phone": "+919111111113"}).json()
        assert r13["live"] is False
        assert mandi_intel.UNAVAILABLE_TAMIL_MSG in r13["reply_ta"]

        # Restore live city feed
        monkeypatch.setattr(mandi_intel, "fetch_live_city_commodity_records", market_live.fetch_live_city_commodity_records)

        # 14. Ambiguous crop asks clarification
        r14 = client.post("/api/brain/query", json={"text": "dal price in Delhi", "farmer_phone": "+919111111114"}).json()
        assert r14["live"] is False
        assert r14["data"]["mode"] == "clarification"

        # 15. Follow-up market queries ("Tomato price in Koyambedu?" -> "What about onion?" -> "Compare it with Coimbatore.")
        phone15 = "+919111111115"
        f1 = client.post("/api/brain/query", json={"text": "Tomato price in Koyambedu?", "farmer_phone": phone15}).json()
        assert f1["live"] is True
        f2 = client.post("/api/brain/query", json={"text": "What about onion?", "farmer_phone": phone15}).json()
        assert f2["intent"] == "market_price"
        assert f2["live"] is True
        assert "Koyambedu" in f2["reply_en"] and "Onion" in f2["reply_en"]
        f3 = client.post("/api/brain/query", json={"text": "Compare it with Coimbatore.", "farmer_phone": phone15}).json()
        assert f3["intent"] == "market_price"
        assert f3["live"] is True
        assert f3["data"]["mode"] == "compare"
