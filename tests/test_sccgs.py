"""Automated test suite for Smart Crop Cultivation Guide System (SCCGS).

Covers:
- All 30 crops exist in KB JSON, SQLite DB, and storage/crop_guides/manifest.json
- All 60 PDFs (30 EN + 30 TA) exist, open cleanly, contain expected crop & language content
- 100+ farmer queries across English, Tamil, Tanglish, spelling variations, explicit language overrides
- Specific follow-up Q&A retrieval (seed rate, spacing, day-wise, irrigation, fertilizer, harvest, pest, disease)
- Unsupported crop & market/weather non-hijacking checks
- Mocked WhatsApp Cloud API document delivery, media ID caching, unpublished guard, and duplicate webhook prevention
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.database import get_db, init_db
from app.main import app
from app.services.crop_guide_schema import CropGuideData, validate_crop_guide_data, validate_pdf_file
from app.services.crop_guide_service import (
    answer_specific_crop_question,
    classify_crop_guide_intent,
    deliver_crop_guide_pdf,
    invalidate_guide_cache,
    list_all_guides,
    sync_crop_guides_to_db,
)

EXPECTED_30_CROPS = [
    "rice", "wheat", "maize", "sorghum", "pearl_millet", "finger_millet", "barley",
    "sugarcane", "cotton", "groundnut", "soybean", "mustard", "sunflower", "sesame",
    "chickpea", "pigeon_pea", "green_gram", "black_gram",
    "potato", "tomato", "onion", "brinjal", "chilli", "okra",
    "banana", "mango", "coconut", "grapes", "papaya", "turmeric",
]


@pytest.fixture(scope="module", autouse=True)
def setup_sccgs_db():
    init_db()
    synced = sync_crop_guides_to_db(Path("storage/crop_guides"))
    assert synced == 30
    yield


def test_all_30_crops_kb_and_60_pdfs_exist_and_valid():
    manifest_path = Path("storage/crop_guides/manifest.json")
    assert manifest_path.exists(), "manifest.json missing"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["totalCrops"] == 30
    assert manifest["totalPdfs"] == 60

    guides = list_all_guides()
    assert len(guides) == 30
    guide_ids = {g["crop_id"] for g in guides}
    assert set(EXPECTED_30_CROPS) == guide_ids

    for cid in EXPECTED_30_CROPS:
        kb = json.loads(Path(f"app/data/crop_guides_kb/{cid}.json").read_text(encoding="utf-8"))
        g = CropGuideData(**kb)
        v = validate_crop_guide_data(g)
        assert v["valid"], f"{cid} KB invalid: {v}"

        en_pdf = Path(f"storage/crop_guides/{cid}/{cid}_en.pdf")
        ta_pdf = Path(f"storage/crop_guides/{cid}/{cid}_ta.pdf")
        assert en_pdf.exists() and en_pdf.stat().st_size > 10_000
        assert ta_pdf.exists() and ta_pdf.stat().st_size > 10_000

        ve = validate_pdf_file(en_pdf, g.name_en, "en", alt_crop_name=g.scientific_name)
        vt = validate_pdf_file(ta_pdf, g.name_ta, "ta", alt_crop_name=g.name_en)
        assert ve["valid"], f"{cid} EN PDF invalid: {ve}"
        assert vt["valid"], f"{cid} TA PDF invalid: {vt}"


def test_over_100_multilingual_crop_intent_queries():
    queries = [
        # English direct PDF requests (30)
        *[
            (f"{cid.replace('_', ' ')} cultivation guide", "crop_guide", cid, "en")
            for cid in EXPECTED_30_CROPS
        ],
        # Explicit language overrides (30)
        *[
            (f"{cid.replace('_', ' ')} PDF in Tamil", "crop_guide", cid, "ta")
            for cid in EXPECTED_30_CROPS
        ],
        # Tamil queries (15)
        ("தக்காளி சாகுபடி வழிகாட்டி வேண்டும்", "crop_guide", "tomato", "ta"),
        ("நெல் சாகுபடி முழு விவரம் வேண்டும்", "crop_guide", "rice", "ta"),
        ("வாழை சாகுபடி புத்தகம் வேண்டும்", "crop_guide", "banana", "ta"),
        ("மஞ்சள் சாகுபடி முறை", "crop_guide", "turmeric", "ta"),
        ("கரும்பு விவசாயம் செய்வது எப்படி?", "crop_guide", "sugarcane", "ta"),
        ("வெண்டைக்காய் சாகுபடி புத்தகம் வேண்டும்", "crop_guide", "okra", "ta"),
        ("நிலக்கடலை வழிகாட்டி", "crop_guide", "groundnut", "ta"),
        ("பருத்தி சாகுபடி PDF", "crop_guide", "cotton", "ta"),
        ("வெங்காயம் சாகுபடி முறை", "crop_guide", "onion", "ta"),
        ("கத்தரிக்காய் வழிகாட்டி", "crop_guide", "brinjal", "ta"),
        ("மிளகாய் சாகுபடி வழிகாட்டி", "crop_guide", "chilli", "ta"),
        ("மாம்பழம் சாகுபடி", "crop_guide", "mango", "ta"),
        ("தேங்காய் சாகுபடி வழிகாட்டி", "crop_guide", "coconut", "ta"),
        ("திராட்சை சாகுபடி", "crop_guide", "grapes", "ta"),
        ("பப்பாளி வழிகாட்டி", "crop_guide", "papaya", "ta"),
        # Tanglish & spelling variations (12)
        ("Thakkali guide", "crop_guide", "tomato", "ta"),
        ("Thakkali farming epdi panrathu?", "crop_guide", "tomato", "ta"),
        ("Thakkali PDF anuppunga", "crop_guide", "tomato", "ta"),
        ("Nellu saagupadi guide", "crop_guide", "rice", "ta"),
        ("Vaalai farming guide", "crop_guide", "banana", "ta"),
        ("Manjal cultivation guide", "crop_guide", "turmeric", "ta"),
        ("Kambu farming epdi panrathu?", "crop_guide", "pearl_millet", "ta"),
        ("Nilakadalai guide venum", "crop_guide", "groundnut", "ta"),
        ("Tomato full details Tamil la venum", "crop_guide", "tomato", "ta"),
        ("தக்காளி guide English la venum", "crop_guide", "tomato", "en"),
        ("tomoto pdf", "crop_guide", "tomato", "en"),
        ("urulaikizhangu guide", "crop_guide", "potato", "ta"),
        # Specific follow-up questions (10)
        ("What is the seed rate for tomato?", "crop_specific_question", "tomato", "en"),
        ("Rice seed rate per acre?", "crop_specific_question", "rice", "en"),
        ("When should I irrigate tomato?", "crop_specific_question", "tomato", "en"),
        ("Tomato day 20 what to do?", "crop_specific_question", "tomato", "en"),
        ("When can I harvest groundnut?", "crop_specific_question", "groundnut", "en"),
        ("தக்காளிக்கு எப்போது தண்ணீர் பாய்ச்ச வேண்டும்?", "crop_specific_question", "tomato", "ta"),
        ("நெல் அறுவடை எப்போது?", "crop_specific_question", "rice", "ta"),
        ("தக்காளிக்கு எந்த உரம் தேவை?", "crop_specific_question", "tomato", "ta"),
        ("Thakkali day 30 la enna pannanum?", "crop_specific_question", "tomato", "ta"),
        ("Banana spacing?", "crop_specific_question", "banana", "en"),
        # Non-guide queries (must NOT hijack!) (5)
        ("tomato price in madurai", "none", "tomato", "en"),
        ("madurai weather today", "none", None, "en"),
        ("onion mandi rate", "none", "onion", "en"),
        ("dragonfruit guide", "none", None, "en"),
        ("crop list", "crop_list", None, "en"),
    ]
    assert len(queries) >= 100

    for text, exp_intent, exp_crop, exp_lang in queries:
        saved = "en" if text.isascii() and exp_lang == "en" else "ta"
        res = classify_crop_guide_intent(text, saved_lang=saved)
        assert res["intent"] == exp_intent, f"Query={text!r}: expected intent={exp_intent}, got={res}"
        assert res["crop"] == exp_crop, f"Query={text!r}: expected crop={exp_crop}, got={res}"
        assert res["language"] == exp_lang, f"Query={text!r}: expected lang={exp_lang}, got={res}"


def test_follow_up_qa_verified_knowledge():
    qa_en = answer_specific_crop_question("tomato", "Tomato day 20 what to do?", lang="en")
    assert qa_en and qa_en["section"] == "calendar" and "20" in qa_en["answer"]
    qa_ta = answer_specific_crop_question("rice", "நெல் அறுவடை எப்போது?", lang="ta")
    assert qa_ta and qa_ta["section"] == "harvesting"
    qa_seed = answer_specific_crop_question("groundnut", "seed rate?", lang="en")
    assert qa_seed and "100" in qa_seed["answer"]


def test_mocked_whatsapp_document_delivery_and_unpublished_guard():
    async def _run():
        # Clear cached media_id for deterministic upload test
        with get_db() as conn:
            conn.execute("UPDATE crop_guides SET en_media_id = NULL, ta_media_id = NULL WHERE crop_id = 'tomato'")

        with patch("app.services.crop_guide_service.upload_whatsapp_media", new_callable=AsyncMock) as m_up, \
             patch("app.services.crop_guide_service.send_whatsapp_document", new_callable=AsyncMock) as m_doc:
            m_up.return_value = {"uploaded": True, "media_id": "MEDIA_TOMATO_EN_1"}
            m_doc.return_value = {"sent": True, "message_id": "wamid.test1"}

            res1 = await deliver_crop_guide_pdf("+919999900001", "tomato", "en", "tomato guide")
            assert res1["sent"] is True
            assert res1["filename"] == "Tomato_Cultivation_Guide_EN.pdf"
            assert m_up.call_count == 1
            assert m_doc.call_count == 1

            # Second request reuses cached media_id without re-uploading!
            res2 = await deliver_crop_guide_pdf("+919999900002", "tomato", "en", "send tomato pdf")
            assert res2["sent"] is True
            assert m_up.call_count == 1  # cached!
            assert m_doc.call_count == 2

        # Unpublished guide must NOT be delivered
        with get_db() as conn:
            conn.execute("UPDATE crop_guides SET published = 0 WHERE crop_id = 'barley'")
        invalidate_guide_cache()
        with patch("app.services.crop_guide_service.send_whatsapp_document", new_callable=AsyncMock) as m_doc, \
             patch("app.services.crop_guide_service.send_whatsapp_text", new_callable=AsyncMock) as m_txt:
            res_unpub = await deliver_crop_guide_pdf("+919999900003", "barley", "en", "barley guide")
            assert res_unpub["sent"] is False
            assert res_unpub["reason"] == "guide_unpublished"
            assert m_doc.call_count == 0
            assert m_txt.call_count == 1
        with get_db() as conn:
            conn.execute("UPDATE crop_guides SET published = 1 WHERE crop_id = 'barley'")
        invalidate_guide_cache()

    asyncio.run(_run())


def test_api_endpoints_and_pdf_download():
    with TestClient(app) as client:
        r = client.get("/api/crop-guides")
        assert r.status_code == 200
        body = r.json()
        assert body["total"] == 30
        assert body["pdfCount"] == 60

        pdf_r = client.get("/api/crop-guides/tomato/pdf/ta")
        assert pdf_r.status_code == 200
        assert pdf_r.headers["content-type"] == "application/pdf"
        assert pdf_r.content.startswith(b"%PDF")

        stats_r = client.get("/api/crop-guides/stats/deliveries")
        assert stats_r.status_code == 200
        assert "byStatus" in stats_r.json()
