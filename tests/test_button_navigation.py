"""Tests for Stateful Button- & List-Driven WhatsApp Farmer Assistance Platform."""

import uuid
from fastapi.testclient import TestClient

from app.main import app


def _text_msg(sender: str, body: str, mid: str) -> dict:
    return {
        "entry": [{"changes": [{"value": {"messages": [{"from": sender, "id": mid, "type": "text", "text": {"body": body}}]}}]}]
    }


def _button_msg(sender: str, btn_id: str, mid: str) -> dict:
    return {
        "entry": [{"changes": [{"value": {"messages": [{"from": sender, "id": mid, "type": "interactive", "interactive": {"type": "button_reply", "button_reply": {"id": btn_id, "title": btn_id}}}]}}]}]
    }


def _list_msg(sender: str, row_id: str, mid: str) -> dict:
    return {
        "entry": [{"changes": [{"value": {"messages": [{"from": sender, "id": mid, "type": "interactive", "interactive": {"type": "list_reply", "list_reply": {"id": row_id, "title": row_id}}}]}}]}]
    }


def test_universal_2_page_38_districts_and_structured_responses(monkeypatch):
    """Verify strict 8+2 Interactive List pagination (38 districts -> 5 pages) & complete Tamil localization."""
    sent_payloads: list[dict] = []

    async def fake_post(payload: dict) -> dict:
        sent_payloads.append(payload)
        return {"sent": True, "status_code": 200, "message_id": f"wamid.{len(sent_payloads)}"}

    monkeypatch.setattr("app.services.whatsapp_client._post_whatsapp_message", fake_post)
    uid = uuid.uuid4().hex[:6]
    farmer = f"9198111{uid}"

    with TestClient(app) as client:
        client.post("/api/webhooks/whatsapp", json=_text_msg(farmer, "Hi", f"u1.{uid}"))
        # Select Tamil!
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer, "menu_lang_ta", f"u2.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer, "nav_complain", f"u3.{uid}"))

        # Select Irrigation category -> District Interactive List Page 1 of 5 (8 districts + Next = 9 rows, single message!)
        r_cat = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "cat_irrigation", f"u4.{uid}")).json()
        assert r_cat["responses"][0]["type"] == "district_list"
        assert r_cat["responses"][0]["total_pages"] == 5
        list_p1 = sent_payloads[-1]["interactive"]
        assert list_p1["type"] == "list"
        rows_p1 = list_p1["action"]["sections"][0]["rows"]
        assert len(rows_p1) == 9  # 8 actual districts + 1 Next Page
        assert rows_p1[0]["title"] == "அரியலூர்"
        assert rows_p1[-1]["title"] == "➡️ அடுத்த பக்கம்"
        assert "பக்கம் 1 / 5" in list_p1["body"]["text"]

        # Page 2 of 5 -> 8 districts + Next + Previous = 10 rows
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "page_next_1", f"u5a.{uid}"))
        rows_p2 = sent_payloads[-1]["interactive"]["action"]["sections"][0]["rows"]
        assert len(rows_p2) == 10
        assert rows_p2[-2]["title"] == "➡️ அடுத்த பக்கம்"
        assert rows_p2[-1]["title"] == "⬅️ முந்தைய பக்கம்"

        # Jump to Page 5 of 5 -> 6 remaining districts + Previous = 7 rows (no Next Page!)
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "page_next_2", f"u5b.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "page_next_3", f"u5c.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "page_next_4", f"u5d.{uid}"))
        rows_p5 = sent_payloads[-1]["interactive"]["action"]["sections"][0]["rows"]
        assert len(rows_p5) == 7  # 6 districts + 1 Previous Page
        assert rows_p5[-1]["title"] == "⬅️ முந்தைய பக்கம்"

        # Tap Madurai -> Village Interactive List MUST be in Tamil (no English village names!)
        r_dist = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "dist_madurai", f"u7.{uid}")).json()
        assert r_dist["responses"][0]["type"] == "village_list"
        vil_rows = sent_payloads[-1]["interactive"]["action"]["sections"][0]["rows"]
        vil_titles = [r["title"] for r in vil_rows]
        assert "கீழவளவு" in vil_titles and "மேலூர்" in vil_titles
        assert "Keelavalavu" not in vil_titles

        # Structured Government Scheme response (PM-KISAN in Tamil)
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer, "nav_features", f"u8.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "feat_6", f"u9.{uid}"))
        r_sch = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer, "f6_pm_kisan", f"u10.{uid}")).json()
        assert r_sch["responses"][0]["type"] == "feat_6_result"
        sch_body = sent_payloads[-1]["interactive"]["body"]["text"]
        assert "✅" in sch_body
        assert "விளக்கம்" in sch_body
        assert "நிலை:" in sch_body
        assert "அடுத்த கட்டம்" in sch_body
        assert "https://pmkisan.gov.in/" in sch_body


def test_full_complain_and_8_features_button_workflows(monkeypatch):
    sent_payloads: list[dict] = []

    async def fake_post(payload: dict) -> dict:
        sent_payloads.append(payload)
        return {"sent": True, "status_code": 200, "message_id": f"wamid.{len(sent_payloads)}"}

    monkeypatch.setattr("app.services.whatsapp_client._post_whatsapp_message", fake_post)

    uid = uuid.uuid4().hex[:6]
    farmer_a = f"9198000{uid}1"
    farmer_b = f"9198000{uid}2"

    with TestClient(app) as client:
        # 1. Greeting ("Hi") -> Language Buttons -> English -> Main Menu (COMPLAIN / FEATURES)
        r = client.post("/api/webhooks/whatsapp", json=_text_msg(farmer_a, "Hi", f"m1.{uid}")).json()
        assert r["responses"][0]["type"] == "menu_lang_select"
        assert len(sent_payloads[-1]["interactive"]["action"]["buttons"]) == 2

        r = client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_a, "menu_lang_en", f"m2.{uid}")).json()
        assert r["responses"][0]["type"] == "main_menu"
        btns = [b["reply"]["id"] for b in sent_payloads[-1]["interactive"]["action"]["buttons"]]
        assert "nav_complain" in btns and "nav_features" in btns

        # 2. COMPLAIN 8-Step Flow -> Category -> District (with Next Page) -> Village -> Details -> Confirm -> FAS2026XXXX
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_a, "nav_complain", f"m3.{uid}"))
        assert len(sent_payloads[-1]["interactive"]["action"]["sections"][0]["rows"]) <= 10

        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_a, "cat_irrigation", f"m4.{uid}"))
        # Pagination test: Next Page -> Previous Page -> Select Madurai
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_a, "page_next_1", f"m5.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_a, "page_prev_0", f"m6.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_a, "dist_madurai", f"m7.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_a, "vil_Keelavalavu", f"m8.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_a, "det_canal", f"m9.{uid}"))
        res_cmp = client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_a, "cmp_confirm", f"m10.{uid}")).json()
        assert res_cmp["responses"][0]["type"] == "complaint_registered"
        assert res_cmp["responses"][0]["complaint_id"].startswith("FAS2026")

        # 3. Concurrent second farmer (farmer_b) in Tamil uses FEATURES menu independently
        client.post("/api/webhooks/whatsapp", json=_text_msg(farmer_b, "Start", f"b1.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "menu_lang_ta", f"b2.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "nav_features", f"b3.{uid}"))
        feat_rows = sent_payloads[-1]["interactive"]["action"]["sections"][0]["rows"]
        assert len(feat_rows) <= 10
        assert any(row["id"] == "feat_3" for row in feat_rows)

        # Feature 3: Market Price (Crop -> District -> Market -> Today's Price)
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "feat_3", f"b4.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "f3crop_tomato", f"b5.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "dist_chennai", f"b6.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "f3mkt_koyambedu", f"b7.{uid}"))
        res_mkt = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "f3info_today", f"b8.{uid}")).json()
        assert res_mkt["responses"][0]["type"] == "feat_3_result"

        # Back & Main Menu navigation
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "nav_main", f"b9.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "nav_features", f"b10.{uid}"))

        # Feature 2: Crop Encyclopedia (Category -> Crop -> Topic)
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "feat_2", f"b11.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "f2cat_Cereals", f"b12.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "f2crop_paddy", f"b13.{uid}"))
        res_f2 = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "f2topic_fertilizer", f"b14.{uid}")).json()
        assert res_f2["responses"][0]["type"] == "feat_2_result"

        # Feature 4: Weather Forecast
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "nav_features", f"b15.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "feat_4", f"b16.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "f4_dist", f"b17.{uid}"))
        res_f4 = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "dist_madurai", f"b18.{uid}")).json()
        assert res_f4["responses"][0]["type"] == "feat_4_result"

        # Feature 1, 5, 6, 7, 8 quick workflow checks
        for feat_id, sub_id, expected_type in [
            ("feat_1", "f1_prev", "feat_1_prev"),
            ("feat_5", "f5_discuss", "feat_5_list"),
            ("feat_6", "f6_pmkisan", "feat_6_result"),
            ("feat_7", "f7_sensor", "feat_7_result"),
        ]:
            client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "nav_features", f"fx0.{feat_id}.{uid}"))
            client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, feat_id, f"fx1.{feat_id}.{uid}"))
            r_fx = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, sub_id, f"fx2.{feat_id}.{uid}")).json()
            assert r_fx["responses"][0]["type"] == expected_type

        # Feature 8: Fuel Price Info
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "nav_features", f"fx0.f8.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "feat_8", f"fx1.f8.{uid}"))
        client.post("/api/webhooks/whatsapp", json=_button_msg(farmer_b, "f8_diesel", f"fx2.f8.{uid}"))
        r_f8 = client.post("/api/webhooks/whatsapp", json=_list_msg(farmer_b, "dist_salem", f"fx3.f8.{uid}")).json()
        assert r_f8["responses"][0]["type"] == "feat_8_result"
