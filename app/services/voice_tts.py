"""Professional Human-Like Tamil & Indian English Voice Narration (edge-tts + OGG Opus)."""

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
from app.services.brain import detect_intent
from app.services.http_pool import get_http_client

logger = logging.getLogger("farmer_helpline.voice")

_VOICE_PREFIX_RE = re.compile(r"^V(?:\s+|[:\-]\s*)(.+)$", re.DOTALL)


def parse_voice_weather_trigger(text: str) -> dict[str, Any]:
    """Activate voice mode ONLY when text starts with uppercase 'V ' and is a weather query."""
    raw = text.strip()
    m = _VOICE_PREFIX_RE.match(raw)
    if not m:
        return {"is_voice_weather": False, "clean_query": raw}

    remainder = m.group(1).strip()
    is_weather = detect_intent(remainder) == "weather"
    return {"is_voice_weather": is_weather, "clean_query": remainder}


def _clean_units_for_tamil_speech(text: str) -> str:
    text = text.replace("*", "").replace("_", "").replace("•", "")
    text = re.sub(r"━+", ". ", text)
    text = re.sub(r"[^\w\s\u0b80-\u0bff.,:%°/\-]", " ", text)
    text = text.replace("°C", " டிகிரி செல்சியஸ்")
    text = text.replace("%", " சதவீதம்")
    text = text.replace("கி.மீ/மணி", " கிலோமீட்டர்")
    text = text.replace("மி.மீ", " மில்லிமீட்டர்")
    return re.sub(r"\s+", " ", text).strip()


def build_spoken_tamil_weather(tamil_weather_card: str) -> str:
    """Transform the Tamil weather card into fluent, natural human-like Tamil speech."""
    loc_m = re.search(r"இடம்:\*?\s*([^\n]+)", tamil_weather_card)
    temp_m = re.search(r"வெப்பநிலை:\*?\s*\*?([^*\n]+)", tamil_weather_card)
    hum_m = re.search(r"ஈரப்பதம்:\*?\s*([^\n]+)", tamil_weather_card)
    wind_m = re.search(r"காற்றின் வேகம்:\*?\s*([^\n]+)", tamil_weather_card)
    rain_m = re.search(r"மழை வாய்ப்பு:\*?\s*([^\n]+)", tamil_weather_card)
    adv_m = re.search(r"வேளாண் ஆலோசனை:\*?\s*\n\s*[•\-]?\s*([^\n]+)", tamil_weather_card)
    alert_m = re.search(r"வானிலை எச்சரிக்கை:\*?\s*\*?([^*\n]+)", tamil_weather_card)

    # If structured fields exist, craft connected conversational sentences with natural pauses
    if loc_m and temp_m:
        parts = [f"வணக்கம். {loc_m.group(1).strip()} பகுதிக்கான இன்றைய வானிலை நிலவரம்."]
        metrics = [f"தற்போது வெப்பநிலை {_clean_units_for_tamil_speech(temp_m.group(1))}"]
        if hum_m:
            metrics.append(f"காற்றின் ஈரப்பதம் {_clean_units_for_tamil_speech(hum_m.group(1))}")
        if wind_m:
            metrics.append(f"காற்றின் வேகம் மணிக்கு {_clean_units_for_tamil_speech(wind_m.group(1))} ஆகும்")
        parts.append(", ".join(metrics) + ".")

        if rain_m:
            rain_clean = _clean_units_for_tamil_speech(rain_m.group(1))
            parts.append(f"நாளைய மழை வாய்ப்பு {rain_clean} ஆக உள்ளது.")

        if alert_m:
            parts.append(f"குறிப்பாக, இது {_clean_units_for_tamil_speech(alert_m.group(1))} நிலையாகும்.")

        if adv_m:
            parts.append(f"விவசாயிகளுக்கான ஆலோசனை: {_clean_units_for_tamil_speech(adv_m.group(1))}")

        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    # General clean fallback preserving meaning and natural pauses
    spoken = _clean_units_for_tamil_speech(tamil_weather_card)
    spoken = re.sub(r"\b\d{4}-\d{2}-\d{2}\s+(\d{1,2}:\d{2})\s*(?:IST)?", r"\1 மணி நிலவரப்படி,", spoken)
    spoken = re.sub(r"\bIST\b", "", spoken)
    spoken = spoken.replace(":", ", ")
    return re.sub(r"\s+", " ", spoken).strip()


def build_spoken_english_weather(english_weather_card: str) -> str:
    """Transform an English weather card into fluent neutral Indian English speech."""
    loc_m = re.search(r"Location:\*?\s*([^\n]+)", english_weather_card)
    temp_m = re.search(r"Temperature:\*?\s*\*?([^*\n]+)", english_weather_card)
    hum_m = re.search(r"Humidity:\*?\s*([^\n]+)", english_weather_card)
    wind_m = re.search(r"Wind:\*?\s*([^\n]+)", english_weather_card)
    rain_m = re.search(r"Rainfall Forecast:\*?\s*([^\n]+)", english_weather_card)
    adv_m = re.search(r"Agricultural Advisory:\*?\s*\n\s*[•\-]?\s*([^\n]+)", english_weather_card)

    if loc_m and temp_m:
        parts = [f"Hello. Here is today's live weather update for {loc_m.group(1).strip()}."]
        temp_clean = temp_m.group(1).replace("°C", " degrees Celsius").strip()
        line = f"The current temperature is {temp_clean}"
        if hum_m:
            line += f", with humidity at {hum_m.group(1).replace('%', ' percent').strip()}"
        if wind_m:
            line += f", and wind speed around {wind_m.group(1).replace('km/h', 'kilometers per hour').strip()}"
        parts.append(line + ".")
        if rain_m:
            rain_clean = rain_m.group(1).replace("*", "").replace("%", " percent").replace("mm", "millimeters").strip()
            parts.append(f"For tomorrow, the rainfall probability is {rain_clean}.")
        if adv_m:
            parts.append(f"For your crops, {adv_m.group(1).strip()}")
        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    cleaned = english_weather_card.replace("*", "").replace("_", "").replace("•", ", ")
    cleaned = re.sub(r"[^\w\s.,:%/\-]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


async def _transcode_mp3_to_ogg_opus(mp3_path: str, ogg_path: str) -> bool:
    """Transcode MP3 to broadcast-normalized OGG Opus for crisp WhatsApp voice-note playback."""
    try:
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        proc = await asyncio.create_subprocess_exec(
            ffmpeg_exe,
            "-y",
            "-i",
            mp3_path,
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:a",
            "libopus",
            "-b:a",
            "48k",
            "-vbr",
            "on",
            "-application",
            "voip",
            "-ar",
            "48000",
            "-ac",
            "1",
            ogg_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await asyncio.wait_for(proc.wait(), timeout=12.0)
        return proc.returncode == 0 and os.path.exists(ogg_path) and os.path.getsize(ogg_path) > 0
    except Exception as exc:
        logger.warning("OGG Opus transcode failed, falling back to MP3: %s", exc)
        return False


async def synthesize_voice_note(spoken_text: str, lang: str = "ta") -> tuple[bytes, str, str] | None:
    """Generate natural neural voice audio (Sarvam AI Gokul for Tamil / Edge TTS) and clean temp files."""
    if not spoken_text.strip():
        return None
    settings = get_settings()
    voice = settings.english_tts_voice if lang == "en" else settings.tamil_tts_voice
    rate = settings.english_tts_rate if lang == "en" else settings.tamil_tts_rate
    stem = f"weather_{lang}"

    try:
        with tempfile.TemporaryDirectory(prefix="fh_tts_") as tmpdir:
            wav_path = os.path.join(tmpdir, f"{stem}.wav")
            mp3_path = os.path.join(tmpdir, f"{stem}.mp3")
            ogg_path = os.path.join(tmpdir, f"{stem}.ogg")
            src_path = None

            if lang == "ta" and settings.sarvam_api_key:
                try:
                    client = get_http_client(timeout=20.0)
                    resp = await client.post(
                        "https://api.sarvam.ai/text-to-speech",
                        headers={"api-subscription-key": settings.sarvam_api_key, "Content-Type": "application/json"},
                        json={
                            "text": spoken_text[:2500],
                            "target_language_code": "ta-IN",
                            "speaker": settings.sarvam_tamil_speaker,
                            "model": settings.sarvam_tts_model,
                            "pace": 1,
                            "speech_sample_rate": 24000,
                        },
                    )
                    if resp.is_success and (resp.json().get("audios") or []):
                        wav_bytes = base64.b64decode(resp.json()["audios"][0])
                        if len(wav_bytes) > 500:
                            with open(wav_path, "wb") as wf:
                                wf.write(wav_bytes)
                            src_path = wav_path
                except Exception as sarv_exc:
                    logger.warning("Sarvam weather TTS failed (%s); falling back to Edge TTS", type(sarv_exc).__name__)

            if not src_path:
                communicate = edge_tts.Communicate(
                    text=spoken_text,
                    voice=voice,
                    rate=rate,
                )
                await asyncio.wait_for(communicate.save(mp3_path), timeout=25.0)
                if not os.path.exists(mp3_path) or os.path.getsize(mp3_path) == 0:
                    return None
                src_path = mp3_path

            if await _transcode_mp3_to_ogg_opus(src_path, ogg_path):
                with open(ogg_path, "rb") as f:
                    return f.read(), "audio/ogg", f"{stem}.ogg"

            if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0:
                with open(mp3_path, "rb") as f:
                    return f.read(), "audio/mpeg", f"{stem}.mp3"
            return None
    except Exception as exc:
        logger.warning("Voice TTS synthesis failed (%s): %r", lang, exc)
        return None


async def synthesize_tamil_voice_note(spoken_text: str) -> tuple[bytes, str, str] | None:
    """Backward-compatible wrapper for Tamil voice-note generation."""
    return await synthesize_voice_note(spoken_text, lang="ta")
