"""Door 1: The Dial System (IVR + Tamil Voice Webhook & Simulator)."""

from html import escape

from fastapi import APIRouter, Form, Response
from pydantic import BaseModel

from app.services.brain import (
    get_market_price_response,
    get_scheme_response,
    get_weather_response,
    handle_query,
    register_complaint,
)

router = APIRouter(tags=["Door 1 - Dial IVR"])

IVR_WELCOME_TA = (
    "வணக்கம்! உழவர் உதவி மையத்திற்கு நல்வரவு. "
    "வானிலைக்கு 1 அழுத்தவும். மார்க்கெட் விலைக்கு 2 அழுத்தவும். "
    "அரசு திட்டங்களுக்கு 3 அழுத்தவும். புகார் பதிவு செய்ய 4 அழுத்தவும். "
    "அல்லது உங்கள் கேள்வியைத் தமிழில் நேரடியாகப் பேசுங்கள்."
)
IVR_WELCOME_EN = (
    "Vanakkam! Welcome to Farmer Helpline. "
    "Press 1 for Weather, 2 for Market Prices, 3 for Government Schemes, "
    "4 to Register a Complaint, or speak your question in Tamil."
)


class DialSimRequest(BaseModel):
    digit: str | None = None
    speech_text: str | None = None
    farmer_phone: str = "+91-9443012345"
    district: str = "madurai"


async def _process_ivr_turn(
    digit: str | None,
    speech_text: str | None,
    farmer_phone: str,
    district: str,
) -> dict:
    if digit == "1":
        res = await get_weather_response(district)
    elif digit == "2":
        res = await get_market_price_response("tomato")
    elif digit == "3":
        res = get_scheme_response("pm-kisan")
    elif digit == "4":
        res = register_complaint(
            channel="dial_ivr",
            farmer_phone=farmer_phone,
            district=district.title(),
            category="Fake Seed / Fertilizer (IVR)",
            description="Reported via Dial IVR Press 4",
        )
    elif speech_text and speech_text.strip():
        res = await handle_query(
            text=speech_text.strip(),
            channel="dial_ivr",
            farmer_phone=farmer_phone,
            district=district,
        )
    else:
        return {
            "intent": "ivr_welcome",
            "reply_ta": IVR_WELCOME_TA,
            "reply_en": IVR_WELCOME_EN,
        }
    return res


@router.post("/api/dial/simulate")
async def simulate_dial_call(req: DialSimRequest):
    return await _process_ivr_turn(
        digit=req.digit,
        speech_text=req.speech_text,
        farmer_phone=req.farmer_phone,
        district=req.district,
    )


@router.post("/api/webhooks/twilio/voice")
def twilio_voice_entry():
    """Real Twilio Voice webhook returning TwiML for Tamil IVR + Speech."""
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="dtmf speech" language="ta-IN" numDigits="1" action="/api/webhooks/twilio/gather" method="POST" timeout="6">
        <Say language="ta-IN">{escape(IVR_WELCOME_TA)}</Say>
    </Gather>
    <Say language="ta-IN">பதில் கிடைக்கவில்லை. மீண்டும் அழைக்கவும். நன்றி.</Say>
</Response>"""
    return Response(content=twiml, media_type="application/xml")


@router.post("/api/webhooks/twilio/gather")
async def twilio_voice_gather(
    Digits: str = Form(""),
    SpeechResult: str = Form(""),
    From: str = Form("+91-0000000000"),
):
    """Handles DTMF keypress or Tamil SpeechResult from Twilio."""
    result = await _process_ivr_turn(
        digit=Digits.strip() or None,
        speech_text=SpeechResult.strip() or None,
        farmer_phone=From,
        district="madurai",
    )
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say language="ta-IN">{escape(result['reply_ta'])}</Say>
    <Pause length="1"/>
    <Say language="ta-IN">வேறொரு உதவிக்கு 1 முதல் 4 வரை அழுத்தவும் அல்லது பேசவும்.</Say>
    <Redirect method="POST">/api/webhooks/twilio/voice</Redirect>
</Response>"""
    return Response(content=twiml, media_type="application/xml")
