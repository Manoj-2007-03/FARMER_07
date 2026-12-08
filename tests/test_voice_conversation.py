"""Phase 4 Tests: Alexa-like Multilingual WhatsApp Voice Conversation (12 Scenarios + Signature)."""

import asyncio
import hashlib
import hmac
import json
import uuid

import imageio_ffmpeg
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.services import voice_pipeline
from app.services.voice_stt import TranscriptionResult


def _make_sample_ogg(duration_sec: float = 1.0) -> bytes:
    """Generate a tiny real OGG/Opus audio sample using bundled ffmpeg."""
    import os
    import subprocess
    import tempfile

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="fh_test_ogg_") as tmp:
        out = os.path.join(tmp, "sample.ogg")
        subprocess.run(
            [
                ffmpeg, "-y",
                "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration_sec}",
                "-c:a", "libopus", "-b:a", "24k",
                out,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with open(out, "rb") as f:
            return f.read()


def _audio_webhook_payload(media_id: str, msg_id: str, sender: str = "919876543210") -> dict:
    return {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": sender,
                                    "id": msg_id,
                                    "type": "audio",
                                    "audio": {"id": media_id, "mime_type": "audio/ogg; codecs=opus"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }


def test_voice_conversation_all_6_languages_and_edge_cases(monkeypatch):
    sample_ogg = _make_sample_ogg(1.0)
    sent_texts: list[tuple[str, str]] = []
    sent_audios: list[tuple[str, str, bool]] = []
    uploaded_files: list[tuple[str, str, int]] = []

    async def fake_download(media_id: str) -> tuple[bytes, str]:
        if media_id == "bad_audio":
            return b"NOT_AN_AUDIO_FILE_BYTES", "audio/ogg"
        if media_id == "download_fail":
            raise RuntimeError("network error")
        return sample_ogg, "audio/ogg; codecs=opus"

    async def fake_upload(file_bytes: bytes, mime_type: str, filename: str) -> dict:
        uploaded_files.append((filename, mime_type, len(file_bytes)))
        return {"uploaded": True, "status_code": 200, "media_id": f"media_out_{len(uploaded_files)}"}

    async def fake_send_audio(to_phone: str, media_id: str, is_voice_note: bool = True) -> dict:
        sent_audios.append((to_phone, media_id, is_voice_note))
        return {"sent": True, "status_code": 200, "message_id": f"wamid.aud.{len(sent_audios)}"}

    async def fake_send_text(to_phone: str, body: str) -> dict:
        sent_texts.append((to_phone, body))
        return {"sent": True, "status_code": 200, "message_id": f"wamid.txt.{len(sent_texts)}"}

    monkeypatch.setattr(voice_pipeline, "download_whatsapp_media", fake_download)
    monkeypatch.setattr(voice_pipeline, "upload_whatsapp_media", fake_upload)
    monkeypatch.setattr(voice_pipeline, "send_whatsapp_audio", fake_send_audio)
    monkeypatch.setattr(voice_pipeline, "send_whatsapp_text", fake_send_text)
    monkeypatch.setattr("app.routers.whatsapp_bot.send_whatsapp_text", fake_send_text)

    # Return native-script agricultural text per language so real edge-tts voices synthesize cleanly
    _NATIVE_SAMPLE_REPLIES = {
        "te": "వరి ఆకులు పసుపు రంగులోకి మారితే నత్రజని లోపం కావచ్చు.",
        "kn": "ಭತ್ತದ ಎಲೆಗಳು ಹಳದಿಯಾದರೆ ಸಾರಜನಕ ಕೊರತೆ ಇರಬಹುದು.",
        "ml": "നെല്ലിന്റെ ഇലകൾ മഞ്ഞളിച്ചാൽ നൈട്രജൻ കുറവാകാം.",
        "hi": "धान के पत्ते पीले होने पर नाइट्रोजन की जांच करें।",
    }

    async def fake_render(payload_type: str, payload: dict, user_text: str = "", target_lang: str = "ta", include_footer: bool = False) -> str:
        if target_lang == "ta":
            return payload.get("reply_ta", "")
        if target_lang in _NATIVE_SAMPLE_REPLIES:
            return _NATIVE_SAMPLE_REPLIES[target_lang]
        return payload.get("reply_en", "")

    monkeypatch.setattr(voice_pipeline, "render_whatsapp_message", fake_render)

    run_id = uuid.uuid4().hex[:8]
    with TestClient(app) as client:
        # Scenarios 1-6: Tamil, English, Telugu, Kannada, Malayalam, Hindi voice questions -> voice answers
        lang_cases = [
            ("ta", "என் நெல் பயிரில் இலைகள் மஞ்சளாக மாறுகிறது. என்ன செய்ய வேண்டும்?", "m_ta"),
            ("en", "What is the weather in Madurai today?", "m_en"),
            ("te", "వరి ఆకులు పసుపు రంగులోకి మారుతున్నాయి", "m_te"),
            ("kn", "ಭತ್ತದ ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತಿವೆ ಏನು ಮಾಡಬೇಕು", "m_kn"),
            ("ml", "നെല്ലിന്റെ ഇലകൾ മഞ്ഞളിക്കുന്നു എന്തുചെയ್ಯണം", "m_ml"),
            ("hi", "धान के पत्ते पीले हो रहे हैं क्या करें", "m_hi"),
        ]

        for idx, (lang, transcript, mid) in enumerate(lang_cases, start=1):
            async def fake_stt(data: bytes, mime: str, _lang=lang, _tr=transcript) -> TranscriptionResult:
                return TranscriptionResult(ok=True, transcript=_tr, language=_lang, confidence=0.95)

            monkeypatch.setattr(voice_pipeline, "transcribe_audio", fake_stt)
            res = client.post(
                "/api/webhooks/whatsapp",
                json=_audio_webhook_payload(mid, f"wamid.{run_id}.{idx}", sender=f"91900000010{idx}"),
            )
            assert res.status_code == 200
            item = res.json()["responses"][0]
            assert item["status"] == "voice_sent"
            assert item["lang"] == lang
            # Verify real OGG Opus voice-note bubble was uploaded & sent
            assert uploaded_files[-1][1] == "audio/ogg"
            assert sent_audios[-1][2] is True

        # Scenario 7: Unclear voice recording -> Helpful clarification
        async def fake_stt_unclear(data: bytes, mime: str) -> TranscriptionResult:
            return TranscriptionResult(ok=False, reason="no_speech")

        monkeypatch.setattr(voice_pipeline, "transcribe_audio", fake_stt_unclear)
        res7 = client.post("/api/webhooks/whatsapp", json=_audio_webhook_payload("m_unclear", f"wamid.{run_id}.7")).json()
        assert res7["responses"][0]["status"] == "stt_no_speech"
        assert "தெளிவாகக் கேட்கவில்லை" in sent_texts[-1][1]

        # Scenario 8: Invalid audio -> Graceful error message
        res8 = client.post("/api/webhooks/whatsapp", json=_audio_webhook_payload("bad_audio", f"wamid.{run_id}.8")).json()
        assert res8["responses"][0]["status"] == "input_unsupported"
        assert "புரிந்துகொள்ள முடியவில்லை" in sent_texts[-1][1]

        # Scenario 9: TTS failure -> Text response fallback
        async def fake_stt_ok(data: bytes, mime: str) -> TranscriptionResult:
            return TranscriptionResult(ok=True, transcript="தக்காளி வளர்ப்பு முறை", language="ta", confidence=0.92)

        async def fake_tts_fail(spoken_text: str, lang: str):
            return None

        monkeypatch.setattr(voice_pipeline, "transcribe_audio", fake_stt_ok)
        monkeypatch.setattr(voice_pipeline, "synthesize_reply_audio", fake_tts_fail)
        res9 = client.post("/api/webhooks/whatsapp", json=_audio_webhook_payload("m_tts_fail", f"wamid.{run_id}.9")).json()
        assert res9["responses"][0]["status"] == "text_fallback"
        assert len(sent_texts[-1][1]) > 10

        # Scenario 11: Duplicate webhook event -> No duplicate response
        dup = client.post("/api/webhooks/whatsapp", json=_audio_webhook_payload("m_tts_fail", f"wamid.{run_id}.9")).json()
        assert dup["deduplicated"] == 1
        assert dup["processed"] == 0

        # Scenario 12: Long voice recording -> Duration-limit message
        async def fake_probe_long(path: str):
            return {"codec": "opus", "container": "ogg", "seconds": 125.0}

        monkeypatch.setattr(voice_pipeline, "probe_audio", fake_probe_long)
        res12 = client.post("/api/webhooks/whatsapp", json=_audio_webhook_payload("m_long", f"wamid.{run_id}.12")).json()
        assert res12["responses"][0]["status"] == "input_too_long"
        assert "90" in sent_texts[-1][1]


def test_webhook_signature_enforcement(monkeypatch):
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "test-app-secret-123")
    get_settings.cache_clear()
    payload = json.dumps({"entry": []}).encode()
    sig = "sha256=" + hmac.new(b"test-app-secret-123", payload, hashlib.sha256).hexdigest()

    try:
        with TestClient(app) as client:
            bad = client.post("/api/webhooks/whatsapp", content=payload, headers={"X-Hub-Signature-256": "sha256=deadbeef"})
            assert bad.status_code == 403

            good = client.post("/api/webhooks/whatsapp", content=payload, headers={"X-Hub-Signature-256": sig})
            assert good.status_code == 200
    finally:
        monkeypatch.setenv("WHATSAPP_APP_SECRET", "")
        get_settings.cache_clear()
