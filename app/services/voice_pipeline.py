"""WhatsApp voice conversation: voice note in -> STT -> shared Brain -> TTS voice note out.

The agriculture logic is NOT duplicated here: the transcript goes through the same
`handle_query` used by text messages, so prompts, tools, history and logging are shared.
"""

import asyncio
import base64
import logging
import os
import re
import tempfile
from typing import Any

import edge_tts
import imageio_ffmpeg

from app.config import get_settings
from app.services.brain import handle_query
from app.services.http_pool import get_http_client
from app.services.multilingual import save_last_reply_for_farmer
from app.services.voice_stt import SUPPORTED_VOICE_LANGS, transcribe_audio
from app.services.whatsapp_menu_engine import get_session
from app.services.voice_tts import (
    _transcode_mp3_to_ogg_opus,
    build_spoken_english_weather,
    build_spoken_tamil_weather,
)
from app.services.whatsapp_client import (
    download_whatsapp_media,
    send_whatsapp_audio,
    send_whatsapp_text,
    upload_whatsapp_media,
)
from app.services.whatsapp_formatter import render_whatsapp_message

logger = logging.getLogger("farmer_helpline.voice.pipeline")

MIN_STT_CONFIDENCE = 0.5

# Formats Gemini accepts directly (no conversion needed). Everything else is converted to WAV.
_GEMINI_NATIVE = {
    "audio/ogg": "audio/ogg",
    "audio/mpeg": "audio/mp3",
    "audio/mp3": "audio/mp3",
    "audio/aac": "audio/aac",
    "audio/wav": "audio/wav",
    "audio/x-wav": "audio/wav",
    "audio/flac": "audio/flac",
}
_EXT = {
    "audio/ogg": ".ogg", "audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/aac": ".aac",
    "audio/amr": ".amr", "audio/mp4": ".m4a", "audio/wav": ".wav", "audio/x-wav": ".wav",
}

_RUPEE_WORD = {"ta": "ரூபாய்", "en": "rupees", "te": "రూపాయలు", "kn": "ರೂಪಾಯಿ", "ml": "രൂപ", "hi": "रुपये"}

# ---------- farmer-facing messages (never expose internal errors) ----------
_MSG_TECH = (
    "⚠️ தற்காலிக தொழில்நுட்பப் பிழை ஏற்பட்டது. தயவுசெய்து சற்று நேரம் கழித்து மீண்டும் முயற்சிக்கவும்.\n"
    "Sorry, there was a temporary problem. Please try again shortly."
)
_MSG_DOWNLOAD = (
    "குரல் செய்தியைப் பெற முடியவில்லை. தயவுசெய்து மீண்டும் அனுப்பவும் அல்லது உரையாக எழுதவும்.\n"
    "I couldn't receive your voice message. Please send it again or type your question."
)
_MSG_UNSUPPORTED = (
    "இந்த ஆடியோவைப் புரிந்துகொள்ள முடியவில்லை. WhatsApp-இல் நேரடியாக குரல் பதிவு செய்து அனுப்பவும்.\n"
    "I couldn't read this audio. Please record a voice message directly in WhatsApp."
)
_MSG_STT_UNAVAILABLE = (
    "தற்போது குரல் புரிதல் கிடைக்கவில்லை. தயவுசெய்து உங்கள் கேள்வியை உரையாக எழுதவும்.\n"
    "Voice understanding is unavailable right now. Please type your question."
)
_UNCLEAR = {
    "ta": "மன்னிக்கவும், உங்கள் குரல் தெளிவாகக் கேட்கவில்லை. அமைதியான இடத்தில் மெதுவாக மீண்டும் குரல் செய்தி அனுப்பவும் அல்லது உரையாக எழுதவும்.",
    "en": "Sorry, I couldn't hear your voice message clearly. Please send it again slowly from a quiet place, or type your question.",
    "te": "క్షమించండి, మీ వాయిస్ సందేశం స్పష్టంగా వినిపించలేదు. దయచేసి నిశ్శబ్ద ప్రదేశం నుండి నెమ్మదిగా మళ్లీ పంపండి లేదా టైప్ చేయండి.",
    "kn": "ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಧ್ವನಿ ಸಂದೇಶ ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಶಾಂತ ಸ್ಥಳದಿಂದ ನಿಧಾನವಾಗಿ ಮತ್ತೆ ಕಳುಹಿಸಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ.",
    "ml": "ക്ഷമിക്കണം, നിങ്ങളുടെ വോയ്സ് സന്ദേശം വ്യക്തമായി കേൾക്കാനായില്ല. ശാന്തമായ സ്ഥലത്തു നിന്ന് പതുക്കെ വീണ്ടും അയയ്ക്കുക അല്ലെങ്കിൽ ടൈപ്പ് ചെയ്യുക.",
    "hi": "क्षमा करें, आपका वॉइस संदेश साफ़ सुनाई नहीं दिया। कृपया शांत जगह से धीरे बोलकर दोबारा भेजें या लिखकर पूछें।",
}
_UNCLEAR_BILINGUAL = f"{_UNCLEAR['ta']}\n{_UNCLEAR['en']}"


def _msg_too_long(max_seconds: int) -> str:
    return (
        f"உங்கள் குரல் செய்தி மிக நீளமாக உள்ளது. தயவுசெய்து {max_seconds} வினாடிகளுக்குள் அனுப்பவும்.\n"
        f"Your voice message is too long. Please keep it under {max_seconds} seconds."
    )


class VoiceInputError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _mask(phone: str) -> str:
    return f"***{phone[-4:]}" if len(phone) > 4 else "***"


# ---------- ffmpeg helpers ----------
async def _run_ffmpeg(args: list[str], timeout: float) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_exec(
        imageio_ffmpeg.get_ffmpeg_exe(),
        *args,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise
    return proc.returncode or 0, err.decode("utf-8", "ignore")


_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_AUDIO_RE = re.compile(r"Audio:\s*([A-Za-z0-9_]+)")
_INPUT_RE = re.compile(r"Input #0,\s*([^,]+),")


async def probe_audio(path: str) -> dict[str, Any] | None:
    """Inspect the REAL container/codec/duration (never trust file extension or declared mime)."""
    try:
        _, err = await _run_ffmpeg(["-hide_banner", "-i", path], timeout=10.0)
    except Exception:
        return None
    audio = _AUDIO_RE.search(err)
    if not audio:
        return None
    dur = _DURATION_RE.search(err)
    seconds = (int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))) if dur else 0.0
    container = _INPUT_RE.search(err)
    return {"codec": audio.group(1).lower(), "container": container.group(1).lower() if container else "", "seconds": seconds}


async def prepare_audio_for_stt(data: bytes, mime_type: str) -> tuple[bytes, str]:
    """Validate size/duration/codec; convert only when Gemini cannot read the format directly."""
    settings = get_settings()
    if not data:
        raise VoiceInputError("empty")
    if len(data) > settings.voice_max_bytes:
        raise VoiceInputError("too_long")

    base = (mime_type or "").split(";")[0].strip().lower()
    with tempfile.TemporaryDirectory(prefix="fh_stt_") as tmp:
        src = os.path.join(tmp, "in" + _EXT.get(base, ".bin"))
        with open(src, "wb") as f:
            f.write(data)

        info = await probe_audio(src)
        if not info:
            raise VoiceInputError("unsupported")
        if info["seconds"] > settings.voice_max_seconds:
            raise VoiceInputError("too_long")

        if base in _GEMINI_NATIVE:
            return data, _GEMINI_NATIVE[base]

        dst = os.path.join(tmp, "out.wav")
        try:
            rc, _ = await _run_ffmpeg(
                ["-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", dst], timeout=30.0
            )
        except Exception:
            raise VoiceInputError("convert_failed")
        if rc != 0 or not os.path.exists(dst) or os.path.getsize(dst) == 0:
            raise VoiceInputError("convert_failed")
        with open(dst, "rb") as f:
            return f.read(), "audio/wav"


# ---------- spoken text ----------
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d\u2022\u2501]")
_TABLE_SEP_RE = re.compile(r"^\s*\|[\s:\-|]+\|\s*$")


def build_spoken_text(card: str, lang: str, intent: str, live: bool = False) -> str:
    """Turn a formatted WhatsApp card into clean, short text that sounds natural when spoken."""
    settings = get_settings()
    if intent == "weather" and live and lang == "ta":
        spoken = build_spoken_tamil_weather(card)
    elif intent == "weather" and live and lang == "en":
        spoken = build_spoken_english_weather(card)
    else:
        lines = []
        for raw in card.splitlines():
            if not raw.strip() or _TABLE_SEP_RE.match(raw):
                continue
            line = raw.replace("|", ", ").replace("`", "").replace("*", "").replace("_", " ")
            line = _EMOJI_RE.sub(" ", line)
            line = re.sub(r"^\s*[-•]\s*", "", line).strip(" ,")
            if not line:
                continue
            if line[-1] not in ".!?:;।":
                line += "."
            lines.append(line)
        spoken = " ".join(lines)

    rupee = _RUPEE_WORD.get(lang, "rupees")
    spoken = re.sub(r"₹\s*([\d,]+(?:\.\d+)?)", rf"\1 {rupee}", spoken)
    if lang == "en":
        spoken = re.sub(r"/\s*kg\b", " per kilogram", spoken, flags=re.IGNORECASE)
        spoken = spoken.replace("°C", " degrees Celsius").replace("%", " percent")
    elif lang == "ta":
        spoken = spoken.replace("°C", " டிகிரி செல்சியஸ்").replace("%", " சதவீதம்")
    spoken = re.sub(r"\s+", " ", spoken).strip()

    limit = settings.voice_max_spoken_chars
    if len(spoken) > limit:
        window = spoken[:limit]
        cut = max(window.rfind(". "), window.rfind("। "), window.rfind("? "), window.rfind("! "))
        spoken = window[: cut + 1] if cut > limit * 0.5 else window.rsplit(" ", 1)[0]
    return spoken.strip()


# ---------- TTS ----------
def _voice_and_rate(lang: str) -> tuple[str, str]:
    s = get_settings()
    voices = {
        "ta": (s.tamil_tts_voice, s.tamil_tts_rate),
        "en": (s.english_tts_voice, s.english_tts_rate),
        "te": (s.telugu_tts_voice, s.indic_tts_rate),
        "kn": (s.kannada_tts_voice, s.indic_tts_rate),
        "ml": (s.malayalam_tts_voice, s.indic_tts_rate),
        "hi": (s.hindi_tts_voice, s.indic_tts_rate),
    }
    return voices.get(lang, voices["ta"])


async def _synthesize_sarvam_wav(spoken_text: str, out_wav: str) -> bool:
    """Synthesize natural Tamil speech via Sarvam AI Bulbul v4 Flash (gokul_ta_narration)."""
    s = get_settings()
    if not s.sarvam_api_key:
        return False
    try:
        client = get_http_client(timeout=20.0)
        resp = await client.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": s.sarvam_api_key, "Content-Type": "application/json"},
            json={
                "text": spoken_text[:2500],
                "target_language_code": "ta-IN",
                "speaker": s.sarvam_tamil_speaker,
                "model": s.sarvam_tts_model,
                "pace": 1,
                "speech_sample_rate": 24000,
            },
        )
        if resp.is_success:
            audios = resp.json().get("audios") or []
            if audios:
                wav_bytes = base64.b64decode(audios[0])
                if len(wav_bytes) > 500:
                    with open(out_wav, "wb") as f:
                        f.write(wav_bytes)
                    return True
        logger.warning("Sarvam TTS returned status=%s; falling back", resp.status_code)
    except Exception as exc:
        logger.warning("Sarvam TTS failed (%s); falling back", type(exc).__name__)
    return False


async def _synthesize_elevenlabs_mp3(spoken_text: str, out_mp3: str) -> bool:
    """Try ElevenLabs Tamil TTS when configured; returns False on quota/plan limits so Edge TTS fallback runs."""
    s = get_settings()
    if not s.elevenlabs_api_key or not s.elevenlabs_tamil_voice_id:
        return False
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{s.elevenlabs_tamil_voice_id}"
    try:
        client = get_http_client(timeout=20.0)
        resp = await client.post(
            url,
            headers={"xi-api-key": s.elevenlabs_api_key, "Content-Type": "application/json"},
            json={"text": spoken_text, "model_id": s.elevenlabs_model_id},
        )
        if resp.is_success and len(resp.content) > 500:
            with open(out_mp3, "wb") as f:
                f.write(resp.content)
            return True
        logger.warning("ElevenLabs TTS returned status=%s; falling back to Edge TTS", resp.status_code)
    except Exception as exc:
        logger.warning("ElevenLabs TTS failed (%s); falling back to Edge TTS", type(exc).__name__)
    return False


async def synthesize_reply_audio(spoken_text: str, lang: str) -> tuple[bytes, str, str] | None:
    """Sarvam AI (Tamil) / ElevenLabs / edge-tts -> OGG/Opus (verified with codec probe)."""
    if not spoken_text.strip():
        return None
    voice, rate = _voice_and_rate(lang)
    for attempt in range(2):
        with tempfile.TemporaryDirectory(prefix="fh_vn_") as tmp:
            wav = os.path.join(tmp, "reply.wav")
            mp3 = os.path.join(tmp, "reply.mp3")
            ogg = os.path.join(tmp, "reply.ogg")
            src_audio = None
            if lang == "ta" and attempt == 0:
                if await _synthesize_sarvam_wav(spoken_text, wav):
                    src_audio = wav
                elif await _synthesize_elevenlabs_mp3(spoken_text, mp3):
                    src_audio = mp3
            if not src_audio:
                try:
                    await asyncio.wait_for(
                        edge_tts.Communicate(text=spoken_text, voice=voice, rate=rate).save(mp3), timeout=25.0
                    )
                    if os.path.exists(mp3) and os.path.getsize(mp3) > 0:
                        src_audio = mp3
                except Exception as exc:
                    logger.warning("TTS attempt %d failed lang=%s: %s", attempt + 1, lang, type(exc).__name__)
                    await asyncio.sleep(0.5)
                    continue
            if not src_audio:
                continue
            if await _transcode_mp3_to_ogg_opus(src_audio, ogg):
                info = await probe_audio(ogg)
                if info and info["codec"] == "opus" and "ogg" in info["container"]:
                    with open(ogg, "rb") as f:
                        return f.read(), "audio/ogg", "reply.ogg"
                logger.warning("Transcoded file failed codec check; sending fallback audio")
            if os.path.exists(mp3) and os.path.getsize(mp3) > 0:
                with open(mp3, "rb") as f:
                    return f.read(), "audio/mpeg", "reply.mp3"
    return None


async def _send_voice(sender: str, audio: tuple[bytes, str, str]) -> bool:
    data, mime, filename = audio
    up = await upload_whatsapp_media(data, mime, filename)
    if not up.get("uploaded"):
        logger.warning("Voice upload failed to=%s status=%s", _mask(sender), up.get("status_code"))
        return False
    res = await send_whatsapp_audio(sender, up["media_id"], is_voice_note=(mime == "audio/ogg"))
    if not res.get("sent"):
        logger.warning("Voice send failed to=%s status=%s", _mask(sender), res.get("status_code"))
    return bool(res.get("sent"))


async def _text(sender: str, body: str) -> dict:
    res = await send_whatsapp_text(sender, body)
    if not res.get("sent"):
        logger.warning("Text send failed to=%s status=%s", _mask(sender), res.get("status_code"))
    return res


# ---------- main entry ----------
async def process_voice_message(msg: dict, sender: str) -> dict[str, Any]:
    """Handle one incoming WhatsApp audio message end to end. Always answers the farmer."""
    settings = get_settings()
    tag = _mask(sender)
    out: dict[str, Any] = {"to": sender, "type": "audio"}

    media_id = (msg.get("audio") or {}).get("id", "")
    if not media_id:
        out["status"] = "invalid_media_id"
        out["delivery"] = await _text(sender, _MSG_DOWNLOAD)
        return out

    # 1. download (one retry)
    audio_bytes, mime = b"", ""
    for attempt in range(2):
        try:
            audio_bytes, mime = await asyncio.wait_for(download_whatsapp_media(media_id), timeout=30.0)
            break
        except Exception as exc:
            logger.warning("Voice download attempt %d failed from=%s: %s", attempt + 1, tag, type(exc).__name__)
            await asyncio.sleep(0.5)
    if not audio_bytes:
        out["status"] = "download_failed"
        out["delivery"] = await _text(sender, _MSG_DOWNLOAD)
        return out

    # 2. validate + convert only if needed
    try:
        stt_bytes, stt_mime = await prepare_audio_for_stt(audio_bytes, mime)
    except VoiceInputError as err:
        out["status"] = f"input_{err.code}"
        message = _msg_too_long(settings.voice_max_seconds) if err.code == "too_long" else (
            _MSG_UNSUPPORTED if err.code in {"unsupported", "convert_failed"} else _MSG_DOWNLOAD
        )
        out["delivery"] = await _text(sender, message)
        return out

    # 3. speech to text (with optional session context for cross-checking place/crop names)
    context_parts: list[str] = []
    try:
        sess = get_session(sender)
        st = sess.get("state") or {}
        if st.get("district_en"):
            context_parts.append(f"District: {st['district_en']}")
        if st.get("village"):
            context_parts.append(f"Village: {st['village']}")
        if st.get("category_label"):
            context_parts.append(f"Topic: {st['category_label']}")
    except Exception:
        pass
    context_hint = ", ".join(context_parts)
    stt = await (transcribe_audio(stt_bytes, stt_mime, context_hint=context_hint) if context_hint else transcribe_audio(stt_bytes, stt_mime))
    if not stt.ok:
        out["status"] = f"stt_{stt.reason}"
        if stt.reason == "no_api_key":
            message = _MSG_STT_UNAVAILABLE
        elif stt.reason in {"api_error", "bad_response"}:
            message = _MSG_TECH
        else:
            message = _UNCLEAR_BILINGUAL
        out["delivery"] = await _text(sender, message)
        return out

    lang = stt.language
    if lang not in SUPPORTED_VOICE_LANGS or stt.confidence < MIN_STT_CONFIDENCE or not re.search(r"\w", stt.transcript):
        out["status"] = "unclear_or_unknown_language"
        message = _UNCLEAR.get(lang, _UNCLEAR_BILINGUAL) if lang in SUPPORTED_VOICE_LANGS else _UNCLEAR_BILINGUAL
        out["delivery"] = await _text(sender, message)
        return out

    if getattr(stt, "needs_clarification", False) and getattr(stt, "clarification_question", None):
        out["status"] = "needs_clarification"
        out["delivery"] = await _text(sender, str(stt.clarification_question))
        return out

    logger.info("Voice transcribed from=%s lang=%s chars=%d conf=%.2f", tag, lang, len(stt.transcript), stt.confidence)

    # 4. shared brain (same logic, history and logging as text messages)
    try:
        reply = await handle_query(text=stt.transcript, channel="whatsapp_voice", farmer_phone=sender)
    except Exception as exc:
        logger.exception("Brain failed for voice query from=%s: %s", tag, type(exc).__name__)
        out["status"] = "brain_failed"
        out["delivery"] = await _text(sender, _MSG_TECH)
        return out

    # 5. render the reply in the farmer's language (also the text fallback)
    try:
        card = await render_whatsapp_message(
            payload_type="reply", payload=reply, user_text=stt.transcript, target_lang=lang, include_footer=False
        )
    except Exception as exc:
        logger.warning("Render failed lang=%s: %s", lang, type(exc).__name__)
        card = reply.get("reply_ta") if lang == "ta" else reply.get("reply_en", "")
    save_last_reply_for_farmer(sender, "reply", reply, stt.transcript)

    # 6. voice reply, with text fallback
    voice_sent = False
    try:
        spoken = build_spoken_text(card, lang, reply.get("intent", ""), live=bool(reply.get("live")))
        audio = await synthesize_reply_audio(spoken, lang)
        if audio:
            voice_sent = await _send_voice(sender, audio)
    except Exception as exc:
        logger.warning("Voice reply failed from=%s: %s", tag, type(exc).__name__)

    out.update({"status": "voice_sent" if voice_sent else "text_fallback", "lang": lang, "reply": reply})
    if not voice_sent or settings.voice_also_send_text:
        out["delivery"] = await _text(sender, card)
    return out
