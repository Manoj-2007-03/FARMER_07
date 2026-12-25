"""SCCGS API Router: List/Inspect/Download 60 pre-generated PDFs, Delivery Stats & Admin Approval."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.database import get_db, now_iso
from app.services.crop_guide_service import (
    answer_specific_crop_question,
    classify_crop_guide_intent,
    get_guide_by_id,
    invalidate_guide_cache,
    list_all_guides,
)

router = APIRouter(prefix="/api/crop-guides", tags=["SCCGS - Smart Crop Cultivation Guides"])


class GuidePublishRequest(BaseModel):
    published: bool
    review_status: str | None = None


class IntentTestRequest(BaseModel):
    text: str
    saved_lang: str = "ta"


@router.get("")
def list_crop_guides(published_only: bool = False):
    guides = list_all_guides(published_only=published_only)
    items = []
    for g in guides:
        items.append({
            "cropId": g["crop_id"],
            "name": {"en": g["name_en"], "ta": g["name_ta"]},
            "scientificName": g["scientific_name"],
            "botanicalFamily": g["botanical_family"],
            "aliases": json.loads(g["aliases_json"]),
            "tanglishAliases": json.loads(g["tanglish_aliases_json"]),
            "version": g["version"],
            "validationStatus": g["validation_status"],
            "reviewStatus": g["review_status"],
            "published": bool(g["published"]),
            "lastReviewedAt": g["last_reviewed_at"],
            "approvedAt": g["approved_at"],
            "referencesCount": len(json.loads(g["references_json"] or "[]")),
            "guides": {
                "en": {
                    "filePath": g["en_pdf_path"],
                    "fileSize": g["en_file_size"],
                    "pages": g["en_pages"],
                    "sha256": g["en_sha256"],
                    "downloadUrl": f"/api/crop-guides/{g['crop_id']}/pdf/en",
                },
                "ta": {
                    "filePath": g["ta_pdf_path"],
                    "fileSize": g["ta_file_size"],
                    "pages": g["ta_pages"],
                    "sha256": g["ta_sha256"],
                    "downloadUrl": f"/api/crop-guides/{g['crop_id']}/pdf/ta",
                },
            },
        })
    return {"total": len(items), "pdfCount": len(items) * 2, "items": items}


@router.get("/stats/deliveries")
def get_delivery_stats():
    with get_db() as conn:
        totals = conn.execute(
            "SELECT delivery_status, COUNT(*) AS cnt FROM crop_guide_deliveries GROUP BY delivery_status"
        ).fetchall()
        popular = conn.execute(
            "SELECT crop_id, COUNT(*) AS cnt FROM crop_guide_deliveries GROUP BY crop_id ORDER BY cnt DESC LIMIT 10"
        ).fetchall()
        langs = conn.execute(
            "SELECT language, COUNT(*) AS cnt FROM crop_guide_deliveries GROUP BY language"
        ).fetchall()
        recent = conn.execute(
            "SELECT farmer_phone, crop_id, language, delivery_status, query_text, error_reason, created_at "
            "FROM crop_guide_deliveries ORDER BY id DESC LIMIT 25"
        ).fetchall()
    return {
        "byStatus": {r["delivery_status"]: r["cnt"] for r in totals},
        "popularCrops": [dict(r) for r in popular],
        "byLanguage": {r["language"]: r["cnt"] for r in langs},
        "recentDeliveries": [dict(r) for r in recent],
    }


@router.get("/{crop_id}")
def get_crop_guide_detail(crop_id: str):
    g = get_guide_by_id(crop_id)
    if not g:
        raise HTTPException(status_code=404, detail="Crop guide not found")
    return {
        **g,
        "published": bool(g["published"]),
        "aliases": json.loads(g["aliases_json"]),
        "tanglish_aliases": json.loads(g["tanglish_aliases_json"]),
        "references": json.loads(g["references_json"] or "[]"),
    }


@router.get("/{crop_id}/pdf/{lang}")
def download_crop_guide_pdf(crop_id: str, lang: str):
    if lang not in ("en", "ta"):
        raise HTTPException(status_code=400, detail="Language must be 'en' or 'ta'")
    g = get_guide_by_id(crop_id)
    if not g:
        raise HTTPException(status_code=404, detail="Crop guide not found")
    pdf_path = Path(g[f"{lang}_pdf_path"])
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF file missing from storage")
    filename = f"{g['name_en'].replace(' ', '_')}_Cultivation_Guide_{lang.upper()}.pdf"
    return FileResponse(path=pdf_path, media_type="application/pdf", filename=filename)


@router.patch("/{crop_id}/status")
def update_guide_status(crop_id: str, req: GuidePublishRequest):
    g = get_guide_by_id(crop_id)
    if not g:
        raise HTTPException(status_code=404, detail="Crop guide not found")
    new_review = req.review_status or g["review_status"]
    approved_at = now_iso() if new_review == "approved" else g["approved_at"]
    with get_db() as conn:
        conn.execute(
            "UPDATE crop_guides SET published = ?, review_status = ?, approved_at = ?, updated_at = ? WHERE crop_id = ?",
            (1 if req.published else 0, new_review, approved_at, now_iso(), crop_id),
        )
    invalidate_guide_cache()
    return {"cropId": crop_id, "published": req.published, "reviewStatus": new_review, "approvedAt": approved_at}


@router.post("/intent-test")
def test_crop_intent(req: IntentTestRequest):
    res = classify_crop_guide_intent(req.text, req.saved_lang)
    ans = None
    if res["intent"] == "crop_specific_question" and res["crop"]:
        ans = answer_specific_crop_question(res["crop"], req.text, res["language"])
    return {**res, "followUpAnswer": ans}
