"""Door 2: The WhatsApp Bot (Async Webhook, Deduplication, Interactive Language List & Simulator)."""

import asyncio
import hashlib
import hmac
import json
import logging
import time
import weakref

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.config import get_settings
from app.database import claim_webhook_message
from app.services.brain import handle_query
from app.services.crop_guide_service import (
    answer_specific_crop_question,
    classify_crop_guide_intent,
    deliver_crop_guide_pdf,
    format_supported_crops_list,
)
from app.services.farmer_profile import format_profile_context, get_farmer_profile
from app.services.multilingual import (
    INTERACTIVE_LANG_MAP,
    SUPPORTED_LANGUAGES,
    get_farmer_language_state,
    parse_language_request,
    save_last_reply_for_farmer,
    set_farmer_preferred_lang,
    update_farmer_bot_msg_id,
)
from app.services.perf import inc_counter, record_metric
from app.services.vision import diagnose_plant_photo
from app.services.voice_pipeline import process_voice_message
from app.services.whatsapp_menu_engine import (
    handle_interactive_action,
    handle_menu_text_input,
)
from app.services.voice_tts import (
    build_spoken_tamil_weather,
    parse_voice_weather_trigger,
    synthesize_tamil_voice_note,
)
from app.services.whatsapp_client import (
    download_whatsapp_media,
    send_whatsapp_audio,
    send_whatsapp_language_list,
    send_whatsapp_text,
    upload_whatsapp_media,
)
from app.services.whatsapp_formatter import render_whatsapp_message

logger = logging.getLogger("farmer_helpline.whatsapp")

router = APIRouter(tags=["Door 2 - WhatsApp Bot"])

_SLOW_QUERY_NOTICE_TA = "🌱 உங்கள் கேள்வியைப் பரிசீலித்து வருகிறேன். விரைவில் பதில் அனுப்புகிறேன்."
_SLOW_QUERY_THRESHOLD_SEC = 2.5

# Per-loop, per-sender locks so rapid messages from one farmer stay ordered without blocking others
_SENDER_LOCKS: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, dict[str, asyncio.Lock]] = (
    weakref.WeakKeyDictionary()
)


def _get_sender_lock(sender: str) -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    locks = _SENDER_LOCKS.setdefault(loop, {})
    if sender not in locks:
        locks[sender] = asyncio.Lock()
    return locks[sender]


def _valid_signature(raw_body: bytes, header: str) -> bool:
    """Verify Meta's X-Hub-Signature-256. Skipped until WHATSAPP_APP_SECRET is configured."""
    secret = get_settings().whatsapp_app_secret
    if not secret:
        return True
    if not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[len("sha256="):])


class WhatsAppSimRequest(BaseModel):
    text: str
    farmer_phone: str = "+91-9876543210"
    district: str = "madurai"
    is_voice_note: bool = False


async def _deliver_reply(sender: str, outbound_text: str, msg_type: str) -> dict:
    """Send outbound WhatsApp text message, record latency, and log delivery status."""
    t0 = time.perf_counter()
    delivery = await send_whatsapp_text(sender, outbound_text)
    record_metric("whatsapp_send_ms", (time.perf_counter() - t0) * 1000.0)
    if delivery.get("sent"):
        inc_counter("delivery_sent")
    else:
        inc_counter("delivery_failed")
        logger.warning("WhatsApp %s reply failed for %s: %s", msg_type, sender, delivery)
    return delivery


async def _deliver_language_list(sender: str) -> dict:
    """Send clickable WhatsApp interactive language-selection list."""
    t0 = time.perf_counter()
    list_delivery = await send_whatsapp_language_list(sender)
    record_metric("whatsapp_send_ms", (time.perf_counter() - t0) * 1000.0)
    if not list_delivery.get("sent"):
        logger.warning("WhatsApp language list send failed for %s: %s", sender, list_delivery)
    return list_delivery


async def _handle_translation_request(sender: str, target_lang: str, persistent: bool = False) -> dict:
    """Translate the farmer's exact stored original response and resend interactive options."""
    if persistent:
        set_farmer_preferred_lang(sender, target_lang)

    state = get_farmer_language_state(sender)
    if state["last_payload"] and state["last_payload_type"]:
        outbound_text = await render_whatsapp_message(
            payload_type=state["last_payload_type"],
            payload=state["last_payload"],
            user_text=state["last_user_text"],
            target_lang=target_lang,
            include_footer=False,
        )
        delivery = await _deliver_reply(sender, outbound_text, f"translate:{target_lang}")
        list_delivery = await _deliver_language_list(sender)
        return {
            "to": sender,
            "type": "translation",
            "target_lang": target_lang,
            "source_msg_id": state.get("last_bot_msg_id", ""),
            "delivery": delivery,
            "language_list_delivery": list_delivery,
        }

    lang_label = SUPPORTED_LANGUAGES.get(target_lang, target_lang)
    outbound_text = (
        "🌾 *உழவர் உதவி மையம்*\n\n"
        f"நீங்கள் தேர்வு செய்த மொழி: *{lang_label}*.\n"
        "தற்போது மொழிபெயர்க்க முந்தைய பதில் எதுவும் இல்லை. தயவுசெய்து உங்கள் விவசாயக் கேள்வியை அனுப்புங்கள் — உடனே பதில் அளிக்கிறேன்."
    )
    delivery = await _deliver_reply(sender, outbound_text, "language_prompt")
    return {
        "to": sender,
        "type": "language_prompt",
        "target_lang": target_lang,
        "delivery": delivery,
    }


async def _deliver_weather_voice_note(sender: str, tamil_weather_text: str) -> dict:
    """Synthesize Tamil speech from the exact weather text, upload, and send as WhatsApp voice note."""
    try:
        spoken = build_spoken_tamil_weather(tamil_weather_text)
        audio_bundle = await synthesize_tamil_voice_note(spoken)
        if not audio_bundle:
            return {"sent": False, "reason": "tts_synthesis_failed"}

        audio_bytes, mime_type, filename = audio_bundle
        upload_res = await upload_whatsapp_media(audio_bytes, mime_type, filename)
        if not upload_res.get("uploaded"):
            logger.warning("WhatsApp audio upload failed for %s: %s", sender, upload_res)
            return {"sent": False, "reason": "media_upload_failed", "upload": upload_res}

        t0 = time.perf_counter()
        audio_res = await send_whatsapp_audio(
            sender,
            upload_res["media_id"],
            is_voice_note=(mime_type == "audio/ogg"),
        )
        record_metric("whatsapp_send_ms", (time.perf_counter() - t0) * 1000.0)
        if not audio_res.get("sent"):
            logger.warning("WhatsApp audio send failed for %s: %s", sender, audio_res)
        return audio_res
    except Exception as exc:
        logger.warning("Unexpected error delivering Tamil voice note to %s: %s", sender, exc)
        return {"sent": False, "reason": str(exc)}


async def _process_single_message(msg: dict, send_waiting_hint: bool = False) -> dict | None:
    """Process one validated, deduplicated WhatsApp message cleanly with ordering & fallback."""
    sender = msg.get("from", "unknown")
    msg_type = msg.get("type", "text")
    t_msg = time.perf_counter()

    async with _get_sender_lock(sender):
        ack_task: asyncio.Task | None = None
        if send_waiting_hint and msg_type in {"text", "image", "audio"}:
            async def _delayed_wait_notice() -> None:
                await asyncio.sleep(_SLOW_QUERY_THRESHOLD_SEC)
                await send_whatsapp_text(sender, _SLOW_QUERY_NOTICE_TA)

            ack_task = asyncio.create_task(_delayed_wait_notice())

        try:
            logger.info("Inbound WhatsApp message from=%s type=%s", sender, msg_type)

            if msg_type == "interactive":
                interactive = msg.get("interactive", {})
                itype = interactive.get("type")
                action_id = ""
                if itype == "list_reply":
                    action_id = interactive.get("list_reply", {}).get("id", "")
                elif itype == "button_reply":
                    action_id = interactive.get("button_reply", {}).get("id", "")

                if action_id:
                    target_lang = INTERACTIVE_LANG_MAP.get(action_id)
                    if target_lang:
                        res = await _handle_translation_request(sender, target_lang, persistent=False)
                        res["selected_row_id"] = action_id
                        return res
                    res = await handle_interactive_action(sender, action_id)
                    return {"to": sender, "type": "interactive", "action_id": action_id, **res}
                logger.warning("Unknown interactive payload type=%s from=%s", itype, sender)
                return None

            if msg_type == "location":
                loc = msg.get("location", {})
                lat, lon = loc.get("latitude"), loc.get("longitude")
                if lat is not None and lon is not None:
                    from app.services.weather_live import fetch_live_weather
                    w = await fetch_live_weather(f"{lat},{lon}")
                    msg_txt = f"📍 {w['district_ta']}: {w['today_ta']}\n💡 {w['action_ta']}"
                    delivery = await _deliver_reply(sender, msg_txt, "location")
                    return {"to": sender, "type": "location", "delivery": delivery}
                return None

            if msg_type == "text":
                text_body = msg.get("text", {}).get("body", "")
                lang_req = parse_language_request(text_body)
                if lang_req["is_language_request"]:
                    return await _handle_translation_request(
                        sender,
                        lang_req["target_lang"],
                        persistent=lang_req["persistent"],
                    )

                menu_res = await handle_menu_text_input(sender, text_body)
                if menu_res is not None:
                    return {"to": sender, "type": "menu", **menu_res}

                # SCCGS: Pre-generated visual PDF crop guide delivery & verified Q&A
                state = get_farmer_language_state(sender)
                saved_lang = state.get("preferred_lang") or "ta"
                guide_intent = classify_crop_guide_intent(text_body, saved_lang=saved_lang)
                if guide_intent["intent"] == "crop_list":
                    list_msg = format_supported_crops_list(guide_intent["language"])
                    delivery = await _deliver_reply(sender, list_msg, "crop_list")
                    return {"to": sender, "type": "crop_list", "lang": guide_intent["language"], "delivery": delivery}
                if guide_intent["intent"] == "crop_guide" and guide_intent["crop"]:
                    pdf_res = await deliver_crop_guide_pdf(
                        sender=sender,
                        crop_id=guide_intent["crop"],
                        lang=guide_intent["language"],
                        query_text=text_body,
                    )
                    return {"to": sender, "type": "crop_guide_pdf", **pdf_res}
                if guide_intent["intent"] == "crop_specific_question" and guide_intent["crop"]:
                    qa = answer_specific_crop_question(
                        guide_intent["crop"], text_body, lang=guide_intent["language"]
                    )
                    if qa:
                        delivery = await _deliver_reply(sender, qa["answer"], f"crop_qa:{qa['section']}")
                        return {
                            "to": sender,
                            "type": "crop_qa",
                            "lang": guide_intent["language"],
                            "crop_id": guide_intent["crop"],
                            "section": qa["section"],
                            "answer": qa["answer"],
                            "delivery": delivery,
                        }

                voice_req = parse_voice_weather_trigger(text_body)
                effective_query = voice_req["clean_query"]
                is_voice_weather = voice_req["is_voice_weather"]

                reply = await handle_query(
                    text=effective_query,
                    channel="whatsapp",
                    farmer_phone=sender,
                )
                state = get_farmer_language_state(sender)
                active_lang = "ta" if is_voice_weather else (state.get("preferred_lang") or "ta")
                outbound_text = await render_whatsapp_message(
                    payload_type="reply",
                    payload=reply,
                    user_text=effective_query,
                    target_lang=active_lang,
                    include_footer=False,
                )
                delivery = await _deliver_reply(sender, outbound_text, "text")
                bot_msg_id = delivery.get("message_id", "")
                save_last_reply_for_farmer(sender, "reply", reply, effective_query, bot_msg_id=bot_msg_id)

                voice_delivery = None
                if is_voice_weather and reply.get("live"):
                    voice_delivery = await _deliver_weather_voice_note(sender, outbound_text)

                list_delivery = await _deliver_language_list(sender)
                if not bot_msg_id and list_delivery.get("message_id"):
                    update_farmer_bot_msg_id(sender, list_delivery["message_id"])
                res_obj = {
                    "to": sender,
                    "type": "text",
                    "lang": active_lang,
                    "reply": reply,
                    "delivery": delivery,
                    "language_list_delivery": list_delivery,
                }
                if voice_delivery is not None:
                    res_obj["voice_delivery"] = voice_delivery
                return res_obj

            if msg_type == "image":
                image_info = msg.get("image", {})
                media_id = image_info.get("id", "")
                caption = image_info.get("caption", "")
                if media_id:
                    img_bytes, mime_type = await download_whatsapp_media(media_id)
                    profile_ctx = format_profile_context(get_farmer_profile(sender))
                    diag = await diagnose_plant_photo(
                        image_bytes=img_bytes,
                        filename=f"whatsapp_{media_id}.jpg",
                        mime_type=mime_type,
                        note=caption,
                        farmer_phone=sender,
                        channel="whatsapp",
                        context_summary=profile_ctx,
                    )
                    state = get_farmer_language_state(sender)
                    active_lang = state.get("preferred_lang") or "ta"
                    outbound_text = await render_whatsapp_message(
                        payload_type="diagnosis",
                        payload=diag,
                        user_text=caption,
                        target_lang=active_lang,
                        include_footer=False,
                    )
                    delivery = await _deliver_reply(sender, outbound_text, "image")
                    bot_msg_id = delivery.get("message_id", "")
                    save_last_reply_for_farmer(sender, "diagnosis", diag, caption, bot_msg_id=bot_msg_id)
                    list_delivery = await _deliver_language_list(sender)
                    return {
                        "to": sender,
                        "type": "image",
                        "lang": active_lang,
                        "diagnosis": diag,
                        "delivery": delivery,
                        "language_list_delivery": list_delivery,
                    }
                return None

            if msg_type == "audio":
                return await process_voice_message(msg, sender)

            return None
        except Exception as exc:
            logger.exception("Failed processing WhatsApp message from=%s: %s", sender, exc)
            await _deliver_reply(
                sender,
                "⚠️ தற்காலிக தொழில்நுட்பப் பிழை ஏற்பட்டது. தயவுசெய்து சற்று நேரம் கழித்து மீண்டும் முயற்சிக்கவும்.",
                "error_fallback",
            )
            return None
        finally:
            if ack_task and not ack_task.done():
                ack_task.cancel()
            record_metric("total_e2e_ms", (time.perf_counter() - t_msg) * 1000.0)


@router.post("/api/whatsapp/simulate")
async def simulate_whatsapp_message(req: WhatsAppSimRequest):
    return await handle_query(
        text=req.text,
        channel="whatsapp_voice" if req.is_voice_note else "whatsapp",
        farmer_phone=req.farmer_phone,
        district=req.district,
    )


@router.get("/api/webhooks/whatsapp")
def verify_whatsapp_webhook(
    hub_mode: str = Query("", alias="hub.mode"),
    hub_verify_token: str = Query("", alias="hub.verify_token"),
    hub_challenge: str = Query("", alias="hub.challenge"),
):
    """Meta WhatsApp Cloud API verification endpoint."""
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return PlainTextResponse(content=hub_challenge, status_code=200)
    raise HTTPException(status_code=403, detail="Invalid WhatsApp verify token")


@router.post("/api/webhooks/whatsapp")
async def receive_whatsapp_webhook(request: Request):
    """Meta WhatsApp Cloud API incoming message webhook (async fast-ack + dedup + backward-compatible sync)."""
    t_ack = time.perf_counter()
    raw_body = await request.body()
    if not _valid_signature(raw_body, request.headers.get("X-Hub-Signature-256", "")):
        raise HTTPException(status_code=403, detail="Invalid signature")
    try:
        payload = json.loads(raw_body or b"{}")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    messages_to_process: list[dict] = []
    dedup_skipped = 0

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                msg_id = msg.get("id", "")
                sender = msg.get("from", "unknown")
                if not claim_webhook_message(msg_id, sender):
                    dedup_skipped += 1
                    inc_counter("dedup_skipped")
                    continue
                messages_to_process.append(msg)

    # Real Meta Cloud API webhooks include "object": "whatsapp_business_account" -> return <50ms ack immediately!
    is_live_async_webhook = payload.get("object") == "whatsapp_business_account"
    if is_live_async_webhook:
        for msg in messages_to_process:
            asyncio.create_task(_process_single_message(msg, send_waiting_hint=True))
        ack_ms = (time.perf_counter() - t_ack) * 1000.0
        record_metric("webhook_ack_ms", ack_ms)
        return {
            "status": "accepted",
            "queued": len(messages_to_process),
            "deduplicated": dedup_skipped,
            "ack_ms": round(ack_ms, 2),
        }

    # Backward-compatible inline execution for direct simulator/unit-test payloads
    responses = []
    for msg in messages_to_process:
        res = await _process_single_message(msg, send_waiting_hint=False)
        if res is not None:
            responses.append(res)

    ack_ms = (time.perf_counter() - t_ack) * 1000.0
    record_metric("webhook_ack_ms", ack_ms)
    return {
        "status": "ok",
        "processed": len(responses),
        "deduplicated": dedup_skipped,
        "responses": responses,
    }
