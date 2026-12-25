"""Meta WhatsApp Cloud API client for sending real messages, interactive lists & downloading media."""

import asyncio

import httpx

from app.config import get_settings
from app.services.http_pool import get_http_client

GRAPH_BASE = "https://graph.facebook.com/v21.0"

LANGUAGE_LIST_ROWS = [
    {"id": "translate_english", "title": "English"},
    {"id": "translate_telugu", "title": "తెలుగు (Telugu)"},
    {"id": "translate_kannada", "title": "ಕನ್ನಡ (Kannada)"},
    {"id": "translate_malayalam", "title": "മലയാളം (Malayalam)"},
    {"id": "translate_hindi", "title": "हिन्दी (Hindi)"},
    {"id": "translate_marathi", "title": "मराठी (Marathi)"},
    {"id": "translate_bengali", "title": "বাংলা (Bengali)"},
    {"id": "translate_gujarati", "title": "ગુજરાતી (Gujarati)"},
    {"id": "translate_punjabi", "title": "ਪੰਜਾਬੀ (Punjabi)"},
    {"id": "translate_odia", "title": "ଓଡ଼ିଆ (Odia)"},
]


async def _post_whatsapp_message(payload: dict) -> dict:
    settings = get_settings()
    if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
        return {"sent": False, "reason": "WHATSAPP_ACCESS_TOKEN or WHATSAPP_PHONE_NUMBER_ID not set"}

    url = f"{GRAPH_BASE}/{settings.whatsapp_phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }
    client = get_http_client(timeout=15.0)
    for attempt in range(2):
        try:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code >= 500 and attempt == 0:
                await asyncio.sleep(0.25)
                continue
            data = resp.json()
            msg_id = ""
            if resp.is_success:
                msgs = data.get("messages") or []
                if msgs:
                    msg_id = msgs[0].get("id", "")
            return {
                "sent": resp.is_success,
                "status_code": resp.status_code,
                "message_id": msg_id,
                "response": data,
            }
        except httpx.RequestError as exc:
            if attempt == 0:
                await asyncio.sleep(0.25)
                continue
            return {"sent": False, "status_code": 0, "message_id": "", "reason": str(exc)}
    return {"sent": False, "status_code": 0, "message_id": "", "reason": "retry_exhausted"}


async def send_whatsapp_text(to_phone: str, body: str) -> dict:
    """Send a real WhatsApp text message via Meta Cloud API."""
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": body[:4096]},
    }
    return await _post_whatsapp_message(payload)


async def send_whatsapp_buttons(
    to_phone: str,
    body_text: str,
    buttons: list[dict[str, str]],
    header_text: str = "",
    footer_text: str = "",
) -> dict:
    """Send a WhatsApp Cloud API interactive Reply Buttons message (max 3 buttons, 20-char titles)."""
    safe_buttons = [
        {
            "type": "reply",
            "reply": {
                "id": str(b["id"])[:256],
                "title": str(b["title"])[:20],
            },
        }
        for b in buttons[:3]
    ]
    interactive: dict = {
        "type": "button",
        "body": {"text": body_text[:1024]},
        "action": {"buttons": safe_buttons},
    }
    if header_text:
        interactive["header"] = {"type": "text", "text": header_text[:60]}
    if footer_text:
        interactive["footer"] = {"text": footer_text[:60]}

    return await _post_whatsapp_message(
        {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_phone,
            "type": "interactive",
            "interactive": interactive,
        }
    )


async def send_whatsapp_list(
    to_phone: str,
    body_text: str,
    button_label: str,
    sections: list[dict],
    header_text: str = "",
    footer_text: str = "",
) -> dict:
    """Send a WhatsApp Cloud API interactive List message (max 10 rows total, 24-char row titles)."""
    safe_sections = []
    remaining = 10
    for sec in sections:
        if remaining <= 0:
            break
        rows = []
        for r in sec.get("rows", [])[:remaining]:
            row_obj: dict = {
                "id": str(r["id"])[:200],
                "title": str(r["title"])[:24],
            }
            if r.get("description"):
                row_obj["description"] = str(r["description"])[:72]
            rows.append(row_obj)
            remaining -= 1
        if rows:
            safe_sections.append({"title": str(sec.get("title", "Options"))[:24], "rows": rows})

    interactive: dict = {
        "type": "list",
        "body": {"text": body_text[:1024]},
        "action": {
            "button": str(button_label)[:20],
            "sections": safe_sections,
        },
    }
    if header_text:
        interactive["header"] = {"type": "text", "text": header_text[:60]}
    if footer_text:
        interactive["footer"] = {"text": footer_text[:60]}

    return await _post_whatsapp_message(
        {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_phone,
            "type": "interactive",
            "interactive": interactive,
        }
    )


async def send_whatsapp_language_list(
    to_phone: str,
    prompt_text: str = "Select a language to read this agricultural information.",
) -> dict:
    """Send an actual clickable WhatsApp Cloud API interactive LIST message for 10 languages."""
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "header": {"type": "text", "text": "🌐 Choose Your Preferred Language"},
            "body": {"text": prompt_text[:1024]},
            "action": {
                "button": "🌐 Select Language",
                "sections": [
                    {
                        "title": "Indian Languages",
                        "rows": LANGUAGE_LIST_ROWS,
                    }
                ],
            },
        },
    }
    return await _post_whatsapp_message(payload)


async def upload_whatsapp_media(file_bytes: bytes, mime_type: str, filename: str) -> dict:
    """Upload audio/media bytes to Meta WhatsApp Cloud API and return media ID."""
    settings = get_settings()
    if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
        return {"uploaded": False, "reason": "WHATSAPP_ACCESS_TOKEN or WHATSAPP_PHONE_NUMBER_ID not set"}

    url = f"{GRAPH_BASE}/{settings.whatsapp_phone_number_id}/media"
    headers = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}
    client = get_http_client(timeout=20.0)
    try:
        resp = await client.post(
            url,
            headers=headers,
            data={"messaging_product": "whatsapp"},
            files={"file": (filename, file_bytes, mime_type)},
        )
        data = resp.json()
        return {
            "uploaded": resp.is_success and "id" in data,
            "status_code": resp.status_code,
            "media_id": data.get("id", ""),
            "response": data,
        }
    except httpx.RequestError as exc:
        return {"uploaded": False, "status_code": 0, "media_id": "", "reason": str(exc)}


async def send_whatsapp_audio(to_phone: str, media_id: str, is_voice_note: bool = True) -> dict:
    """Send a WhatsApp audio/voice-note message using an uploaded media ID."""
    audio_obj: dict = {"id": media_id}
    if is_voice_note:
        audio_obj["voice"] = True
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "audio",
        "audio": audio_obj,
    }
    res = await _post_whatsapp_message(payload)
    if not res.get("sent") and is_voice_note and res.get("status_code") == 400:
        # Fallback if non-Opus format rejects voice=true flag
        payload["audio"] = {"id": media_id}
        res = await _post_whatsapp_message(payload)
    return res


async def send_whatsapp_document(
    to_phone: str,
    media_id: str,
    filename: str,
    caption: str = "",
) -> dict:
    """Send a pre-generated PDF document via Meta WhatsApp Cloud API using an uploaded media ID."""
    doc_obj: dict = {"id": media_id, "filename": filename[:240]}
    if caption:
        doc_obj["caption"] = caption[:1024]
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "document",
        "document": doc_obj,
    }
    return await _post_whatsapp_message(payload)


async def download_whatsapp_media(media_id: str) -> tuple[bytes, str]:
    """Download an incoming image or voice note from Meta WhatsApp Cloud API."""
    settings = get_settings()
    headers = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}
    client = get_http_client(timeout=20.0)
    meta_resp = await client.get(f"{GRAPH_BASE}/{media_id}", headers=headers)
    meta_resp.raise_for_status()
    meta = meta_resp.json()
    media_url = meta["url"]
    mime_type = meta.get("mime_type", "application/octet-stream")

    file_resp = await client.get(media_url, headers=headers)
    file_resp.raise_for_status()
    return file_resp.content, mime_type
