"""Smart Crop Cultivation Guide System (SCCGS) core service.

Handles:
- Syncing all 30 pre-generated PDFs & metadata into SQLite `crop_guides`
- Deterministic crop detection (English, Tamil, Tanglish, spelling variations)
- Intent classification (crop_guide / full_pdf vs crop_specific_question vs crop_list)
- Language priority selection (explicit request -> saved pref -> message script -> default 'ta')
- Direct WhatsApp document delivery with media_id caching & delivery logging
- Verified structured knowledge Q&A for follow-up questions
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.database import get_db, now_iso
from app.services.whatsapp_client import send_whatsapp_document, send_whatsapp_text, upload_whatsapp_media

logger = logging.getLogger("sccgs.service")

STORAGE_ROOT = Path("storage/crop_guides")
KB_ROOT = Path("app/data/crop_guides_kb")

_PDF_REQUEST_HINTS = [
    "guide", "pdf", "handbook", "book", "manual", "cultivation", "farming",
    "how to grow", "how to cultivate", "full details", "complete", "details",
    "வழிகாட்டி", "புத்தகம்", "சாகுபடி", "விவசாயம்", "முறை", "முழு விவரம்",
    "அனுப்பு", "pdf", "guide", "saagupadi", "sagupadi", "venum", "anuppunga",
    "epdi panrathu", "eppadi seyvathu", "full details", "details venum",
]

_SPECIFIC_QUESTION_HINTS = [
    "seed rate", "how much seed", "spacing", "irrigat", "water",
    "fertilizer", "urea", "npk", "deficiency", "yellow", "spot", "pest",
    "disease", "harvest", "when can i harvest", "yield", "storage", "day ",
    "விதை அளவு", "எவ்வளவு விதை", "இடைவெளி", "தண்ணீர்", "நீர்", "உரம்",
    "மஞ்சள் இலை", "மஞ்சளாக", "பூச்சி", "நோய்", "அறுவடை", "மகசூல்", "சேமிப்பு",
    "eppo", "evvalavu", "enna pannanum", "thanni", "uram", "aruvadai", "poochi",
]

_CROP_LIST_HINTS = [
    "crop list", "supported crops", "available guides", "all guides", "list of crops",
    "பயிர் பட்டியல்", "என்ன பயிர்கள்", "வழிகாட்டிகள் பட்டியல்",
]

_CACHE_GUIDES: list[dict[str, Any]] | None = None
_KB_CACHE: dict[str, dict[str, Any]] = {}


def invalidate_guide_cache() -> None:
    global _CACHE_GUIDES
    _CACHE_GUIDES = None


def sync_crop_guides_to_db(storage_root: Path = STORAGE_ROOT) -> int:
    """Register all pre-generated crop guide metadata.json records into SQLite."""
    if not storage_root.exists():
        return 0
    synced = 0
    ts = now_iso()
    with get_db() as conn:
        for meta_file in sorted(storage_root.glob("*/metadata.json")):
            try:
                m = json.loads(meta_file.read_text(encoding="utf-8"))
                en = m["guides"]["en"]
                ta = m["guides"]["ta"]
                conn.execute(
                    """
                    INSERT INTO crop_guides (
                        crop_id, name_en, name_ta, scientific_name, botanical_family,
                        aliases_json, tanglish_aliases_json,
                        en_pdf_path, en_file_size, en_pages, en_sha256,
                        ta_pdf_path, ta_file_size, ta_pages, ta_sha256,
                        version, references_json, validation_status, review_status,
                        published, last_reviewed_at, approved_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(crop_id) DO UPDATE SET
                        name_en=excluded.name_en, name_ta=excluded.name_ta,
                        scientific_name=excluded.scientific_name,
                        aliases_json=excluded.aliases_json,
                        tanglish_aliases_json=excluded.tanglish_aliases_json,
                        en_pdf_path=excluded.en_pdf_path, en_file_size=excluded.en_file_size,
                        en_pages=excluded.en_pages, en_sha256=excluded.en_sha256,
                        ta_pdf_path=excluded.ta_pdf_path, ta_file_size=excluded.ta_file_size,
                        ta_pages=excluded.ta_pages, ta_sha256=excluded.ta_sha256,
                        version=excluded.version, references_json=excluded.references_json,
                        validation_status=excluded.validation_status,
                        updated_at=excluded.updated_at
                    """,
                    (
                        m["cropId"], m["name"]["en"], m["name"]["ta"],
                        m["scientificName"], m.get("botanicalFamily", ""),
                        json.dumps(m.get("aliases", []), ensure_ascii=False),
                        json.dumps(m.get("tanglishAliases", []), ensure_ascii=False),
                        en["filePath"], en.get("fileSize", 0), en.get("pages", 0), en.get("sha256", ""),
                        ta["filePath"], ta.get("fileSize", 0), ta.get("pages", 0), ta.get("sha256", ""),
                        m.get("version", en.get("version", "1.0")),
                        json.dumps(m.get("references", []), ensure_ascii=False),
                        "validated" if m.get("validation", {}).get("valid") else "invalid",
                        m.get("reviewStatus", "pending_expert_review"),
                        1 if m.get("published", True) else 0,
                        m.get("lastReviewedAt"), m.get("approvedAt"), ts, ts,
                    ),
                )
                synced += 1
            except Exception as exc:
                logger.warning("Failed syncing %s: %s", meta_file, exc)
    invalidate_guide_cache()
    return synced


def list_all_guides(published_only: bool = False) -> list[dict[str, Any]]:
    global _CACHE_GUIDES
    if _CACHE_GUIDES is None:
        with get_db() as conn:
            rows = conn.execute("SELECT * FROM crop_guides ORDER BY name_en").fetchall()
        _CACHE_GUIDES = [dict(r) for r in rows]
    if published_only:
        return [g for g in _CACHE_GUIDES if g.get("published")]
    return list(_CACHE_GUIDES)


def get_guide_by_id(crop_id: str) -> dict[str, Any] | None:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM crop_guides WHERE crop_id = ?", (crop_id,)).fetchone()
    return dict(row) if row else None


def get_kb_json(crop_id: str) -> dict[str, Any] | None:
    if crop_id in _KB_CACHE:
        return _KB_CACHE[crop_id]
    p = KB_ROOT / f"{crop_id}.json"
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    _KB_CACHE[crop_id] = data
    return data


def _matches_alias(text_lower: str, alias: str) -> bool:
    al = alias.strip().lower()
    if not al:
        return False
    if al.isascii():
        return bool(re.search(rf"(?<![a-z0-9]){re.escape(al)}(?![a-z0-9])", text_lower))
    return al in text_lower


def detect_crop_for_guide(text: str) -> str | None:
    """Detect exact crop_id from English, Tamil, or Tanglish text using longest-alias match."""
    lowered = text.lower().strip()
    if not lowered:
        return None
    best: tuple[int, str] | None = None
    for g in list_all_guides(published_only=False):
        aliases = json.loads(g["aliases_json"]) + json.loads(g["tanglish_aliases_json"])
        for al in aliases:
            if _matches_alias(lowered, al):
                score = len(al)
                if best is None or score > best[0]:
                    best = (score, g["crop_id"])
    return best[1] if best else None


def _detect_explicit_language(text: str) -> str | None:
    low = text.lower()
    if re.search(r"\b(in\s+english|english\s+la|english\s+pdf|english\s+guide|english)\b", low) or "ஆங்கில" in text:
        return "en"
    if re.search(r"\b(in\s+tamil|tamil\s+la|tamil\s+pdf|tamil\s+guide|tamizh)\b", low) or "தமிழில்" in text or "தமிழ்" in text:
        return "ta"
    return None


def _has_tamil_script(text: str) -> bool:
    return any("\u0b80" <= ch <= "\u0bff" for ch in text)


def select_guide_language(text: str, saved_lang: str = "ta") -> str:
    """Priority: 1. Explicit request, 2. Saved pref, 3. Message script, 4. Default 'ta'."""
    explicit = _detect_explicit_language(text)
    if explicit:
        return explicit
    if _has_tamil_script(text):
        return "ta"
    low = text.lower()
    if saved_lang in ("en", "ta"):
        # Explicit Tanglish clues default to Tamil unless user saved EN
        if any(w in low for w in ("venum", "anuppunga", "epdi", "saagupadi", "sagupadi", "panrathu")):
            return "ta"
        return saved_lang
    return "en" if low.isascii() else "ta"


def classify_crop_guide_intent(text: str, saved_lang: str = "ta") -> dict[str, Any]:
    """Classify farmer message into crop_guide / crop_specific_question / crop_list / none."""
    low = text.lower().strip()
    if any(h in low for h in _CROP_LIST_HINTS):
        return {"intent": "crop_list", "crop": None, "language": select_guide_language(text, saved_lang), "requestType": "list"}

    crop_id = detect_crop_for_guide(text)
    if not crop_id:
        return {"intent": "none", "crop": None, "language": select_guide_language(text, saved_lang), "requestType": "none"}

    # Do NOT hijack market price or weather queries (but allow "seed rate"!)
    if "seed rate" not in low and any(w in low for w in ("price", "rate", "mandi", "market", "vilai", "விலை", "சந்தை", "weather", "rain", "mazhai", "வானிலை", "மழை")):
        return {"intent": "none", "crop": crop_id, "language": select_guide_language(text, saved_lang), "requestType": "other"}

    has_pdf_hint = any(h in low for h in _PDF_REQUEST_HINTS)
    has_spec_hint = any(h in low for h in _SPECIFIC_QUESTION_HINTS)

    lang = select_guide_language(text, saved_lang)
    # Explicit PDF/guide request always wins
    if "pdf" in low or "புத்தகம்" in text or "வழிகாட்டி" in text or "book" in low or "handbook" in low or "manual" in low:
        return {"intent": "crop_guide", "crop": crop_id, "language": lang, "requestType": "full_pdf"}
    if has_spec_hint:
        return {"intent": "crop_specific_question", "crop": crop_id, "language": lang, "requestType": "question"}
    if has_pdf_hint or len(low.split()) <= 3:
        return {"intent": "crop_guide", "crop": crop_id, "language": lang, "requestType": "full_pdf"}
    return {"intent": "none", "crop": crop_id, "language": lang, "requestType": "none"}


def answer_specific_crop_question(crop_id: str, question: str, lang: str = "ta") -> dict[str, Any] | None:
    """Answer a crop-specific follow-up question directly from verified structured JSON knowledge."""
    kb = get_kb_json(crop_id)
    if not kb:
        return None
    low = question.lower()
    use_ta = lang == "ta"
    name = kb["name_ta"] if use_ta else kb["name_en"]

    # Day-specific question e.g. "day 20" / "day 30"
    m_day = re.search(r"\bday\s*(\d{1,3})\b", low)
    if m_day:
        day_num = int(m_day.group(1))
        for row in kb.get("calendar", []):
            nums = [int(x) for x in re.findall(r"\d+", row["day_range"])]
            if len(nums) >= 2 and nums[0] <= day_num <= nums[1]:
                st = row["stage"]["ta" if use_ta else "en"]
                act = row["activities"]["ta" if use_ta else "en"]
                irr = row["irrigation"]["ta" if use_ta else "en"]
                nut = row["nutrient_mgmt"]["ta" if use_ta else "en"]
                txt = (
                    f"📅 *{name} — நாள் {day_num} ({st})*\n\n"
                    f"• *செயல்பாடுகள்:* {act}\n• *நீர்ப்பாசனம்:* {irr}\n• *ஊட்டச்சத்து:* {nut}"
                    if use_ta else
                    f"📅 *{name} — Day {day_num} ({st})*\n\n"
                    f"• *Activities:* {act}\n• *Irrigation:* {irr}\n• *Nutrients:* {nut}"
                )
                return {"crop_id": crop_id, "section": "calendar", "answer": txt}

    if any(w in low for w in ("seed rate", "how much seed", "விதை அளவு", "எவ்வளவு விதை", "seed")):
        return {"crop_id": crop_id, "section": "seed_selection", "answer": f"🌱 *{name}*\n{kb['seed_selection']['ta' if use_ta else 'en']}"}
    if any(w in low for w in ("spacing", "இடைவெளி")):
        return {"crop_id": crop_id, "section": "sowing_transplanting", "answer": f"📏 *{name}*\n{kb['sowing_transplanting']['ta' if use_ta else 'en']}"}
    if any(w in low for w in ("irrigat", "water", "தண்ணீர்", "நீர்", "thanni")):
        return {"crop_id": crop_id, "section": "irrigation", "answer": f"💧 *{name}*\n{kb['irrigation']['ta' if use_ta else 'en']}"}
    if any(w in low for w in ("fertiliz", "urea", "npk", "உரம்", "uram")):
        return {"crop_id": crop_id, "section": "fertilizer", "answer": f"🧪 *{name}*\n{kb['fertilizer_notes']['ta' if use_ta else 'en']}"}
    if any(w in low for w in ("harvest", "அறுவடை", "aruvadai")):
        return {"crop_id": crop_id, "section": "harvesting", "answer": f"🧺 *{name}*\n{kb['harvesting']['ta' if use_ta else 'en']}"}
    if any(w in low for w in ("yield", "மகசூல்")):
        return {"crop_id": crop_id, "section": "yield_economics", "answer": f"📊 *{name}*\n{kb['yield_economics']['ta' if use_ta else 'en']}"}
    if any(w in low for w in ("pest", "பூச்சி", "poochi")):
        items = "\n".join(
            f"• *{p['name_ta' if use_ta else 'name_en']}*: {p['management']['ta' if use_ta else 'en']}"
            for p in kb.get("pests", [])[:3]
        )
        return {"crop_id": crop_id, "section": "pests", "answer": f"🐛 *{name} — {'பூச்சி மேலாண்மை' if use_ta else 'Pest Management'}*\n{items}"}
    if any(w in low for w in ("disease", "நோய்", "blight", "wilt", "virus")):
        items = "\n".join(
            f"• *{d['name_ta' if use_ta else 'name_en']}*: {d['management']['ta' if use_ta else 'en']}"
            for d in kb.get("diseases", [])[:3]
        )
        return {"crop_id": crop_id, "section": "diseases", "answer": f"🦠 *{name} — {'நோய் மேலாண்மை' if use_ta else 'Disease Management'}*\n{items}"}
    return None


def _format_guide_caption(guide: dict[str, Any], lang: str) -> str:
    if lang == "ta":
        return (
            f"🌱 *{guide['name_ta']} சாகுபடி வழிகாட்டி*\n\n"
            f"{guide['name_ta']} சாகுபடி செய்வதற்கான படங்களுடன் கூடிய முழுமையான தமிழ் PDF வழிகாட்டி தயாராக உள்ளது!\n\n"
            f"• நிலம் தயாரித்தல் & விதைத் தேர்வு\n"
            f"• எளிய சாகுபடி செயல்முறைப் படம்\n"
            f"• நாள் வாரியான அட்டவணை\n"
            f"• நீர்ப்பாசனம் & உர மேலாண்மை\n"
            f"• பூச்சி & நோய் கண்டறியும் படம்\n"
            f"• அறுவடை & சேமிப்பு முறைகள்\n\n"
            f"மேலும் ஏதேனும் சந்தேகம் இருந்தால் கேளுங்கள்."
        )
    return (
        f"🌱 *{guide['name_en']} Cultivation Guide*\n\n"
        f"Here is your complete visual {guide['name_en']} cultivation handbook PDF.\n\n"
        f"• Soil, climate & suitable varieties\n"
        f"• Step-by-step visual cultivation flowchart\n"
        f"• Stage-wise cultivation calendar\n"
        f"• Irrigation & fertilizer management\n"
        f"• Pest & disease decision flowchart\n"
        f"• Harvesting, storage & farmer checklist\n\n"
        f"Feel free to ask any specific questions about {guide['name_en']}!"
    )


def _log_delivery(farmer_phone: str, crop_id: str, lang: str, message_id: str, query_text: str, status: str, error_reason: str = "") -> None:
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO crop_guide_deliveries (farmer_phone, crop_id, language, message_id, query_text, delivery_status, error_reason, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (farmer_phone, crop_id, lang, message_id, query_text[:300], status, error_reason[:300], now_iso()),
        )


def _media_id_is_fresh(updated_at: str | None) -> bool:
    if not updated_at:
        return False
    try:
        dt = datetime.fromisoformat(updated_at)
        return datetime.now(timezone.utc) - dt < timedelta(days=25)
    except Exception:
        return False


async def deliver_crop_guide_pdf(sender: str, crop_id: str, lang: str, query_text: str = "") -> dict[str, Any]:
    """Retrieve pre-generated stored PDF and send directly as a WhatsApp document (with media ID cache)."""
    guide = get_guide_by_id(crop_id)
    if not guide:
        _log_delivery(sender, crop_id, lang, "", query_text, "not_found", "crop_not_in_db")
        await send_whatsapp_text(sender, "Sorry, this crop guide is not currently available. Please ask for one of our 30 supported crop guides.")
        return {"sent": False, "reason": "crop_not_found"}

    if not guide.get("published"):
        _log_delivery(sender, crop_id, lang, "", query_text, "unpublished", "guide_unpublished")
        msg = (
            f"⚠️ {guide['name_ta']} வழிகாட்டி தற்போது நிபுணர் மதிப்பாய்வில் உள்ளது. விரைவில் வெளியிடப்படும்."
            if lang == "ta" else
            f"⚠️ The {guide['name_en']} guide is currently under review and will be available soon."
        )
        await send_whatsapp_text(sender, msg)
        return {"sent": False, "reason": "guide_unpublished"}

    pdf_path = Path(guide[f"{lang}_pdf_path"])
    if not pdf_path.exists():
        _log_delivery(sender, crop_id, lang, "", query_text, "missing_file", str(pdf_path))
        await send_whatsapp_text(sender, "⚠️ The requested PDF file is temporarily unavailable. Our team has been notified.")
        return {"sent": False, "reason": "missing_pdf_file"}

    media_id = guide.get(f"{lang}_media_id") if _media_id_is_fresh(guide.get(f"{lang}_media_updated_at")) else None
    if not media_id:
        filename = f"{guide['name_en'].replace(' ', '_')}_Cultivation_Guide_{lang.upper()}.pdf"
        up = await upload_whatsapp_media(pdf_path.read_bytes(), "application/pdf", filename)
        if not up.get("uploaded"):
            _log_delivery(sender, crop_id, lang, "", query_text, "upload_failed", str(up.get("reason", "")))
            return {"sent": False, "reason": "media_upload_failed", "upload": up}
        media_id = up["media_id"]
        with get_db() as conn:
            conn.execute(
                f"UPDATE crop_guides SET {lang}_media_id = ?, {lang}_media_updated_at = ? WHERE crop_id = ?",
                (media_id, now_iso(), crop_id),
            )

    caption = _format_guide_caption(guide, lang)
    filename = f"{guide['name_en'].replace(' ', '_')}_Cultivation_Guide_{lang.upper()}.pdf"
    doc_res = await send_whatsapp_document(sender, media_id, filename, caption=caption)
    status = "sent" if doc_res.get("sent") else "delivery_failed"
    _log_delivery(sender, crop_id, lang, doc_res.get("message_id", ""), query_text, status, str(doc_res.get("reason", "")))
    return {"sent": bool(doc_res.get("sent")), "crop_id": crop_id, "language": lang, "filename": filename, "delivery": doc_res}


def format_supported_crops_list(lang: str = "ta") -> str:
    guides = list_all_guides(published_only=True)
    if lang == "ta":
        lines = [f"{i}. {g['name_ta']} ({g['name_en']})" for i, g in enumerate(guides, start=1)]
        return "📚 *கிடைக்கும் 30 பயிர் சாகுபடி வழிகாட்டிகள் (PDF):*\n\n" + "\n".join(lines) + "\n\nஎ.கா: \"தக்காளி வழிகாட்டி\" அல்லது \"Rice PDF\""
    lines = [f"{i}. {g['name_en']} ({g['name_ta']})" for i, g in enumerate(guides, start=1)]
    return "📚 *Available 30 Crop Cultivation Guides (PDF):*\n\n" + "\n".join(lines) + "\n\nExample: \"Tomato guide\" or \"Rice PDF in Tamil\""
