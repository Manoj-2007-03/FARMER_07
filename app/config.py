from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Farmer Helpline (Two Doors, One Brain)"
    database_url: str = "farmer_helpline.db"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_vision_model: str = "qwen/qwen3.8-27b"
    openai_api_key: str = ""
    data_gov_api_key: str = ""

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""

    whatsapp_verify_token: str = "farmer-helpline-verify-2026"
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    # Meta App Secret (App settings > Basic). When set, webhook signatures are enforced.
    whatsapp_app_secret: str = ""
    admin_dashboard_webhook_url: str = "http://127.0.0.1:5000/api/integrations/whatsapp/complaints"
    admin_dashboard_webhook_secret: str = "agri-whatsapp-bridge-secret-2026"

    tamil_tts_voice: str = "ta-IN-PallaviNeural"
    tamil_tts_rate: str = "-4%"
    sarvam_api_key: str = ""
    sarvam_tts_model: str = "bulbul:v4-flash"
    sarvam_tamil_speaker: str = "gokul_ta_narration"
    elevenlabs_api_key: str = ""
    elevenlabs_tamil_voice_id: str = "gCr8TeSJgJaeaIoV4RWH"
    elevenlabs_model_id: str = "eleven_multilingual_v2"
    english_tts_voice: str = "en-IN-NeerjaNeural"
    english_tts_rate: str = "-3%"

    # Voice conversation (incoming WhatsApp voice notes)
    telugu_tts_voice: str = "te-IN-ShrutiNeural"
    kannada_tts_voice: str = "kn-IN-SapnaNeural"
    malayalam_tts_voice: str = "ml-IN-SobhanaNeural"
    hindi_tts_voice: str = "hi-IN-SwaraNeural"
    indic_tts_rate: str = "-4%"
    voice_max_bytes: int = 5_000_000
    voice_max_seconds: int = 90
    voice_max_spoken_chars: int = 900
    voice_stt_timeout_sec: float = 25.0
    voice_also_send_text: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
