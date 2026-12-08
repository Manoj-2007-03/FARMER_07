"""Unified Premium Final Response Builder for all WhatsApp Bot Workflows.

Every final response follows a clean, mobile-readable 5-part UX structure:
A. Success / Action Confirmation
B. Structured Key-Value Details (empty fields automatically omitted)
C. Backend-Verified Status
D. Next Steps
E. Short Friendly Closing
"""

from typing import Any

_DIVIDER = "━━━━━━━━━━━━━━━━"


def build_final_response(
    *,
    lang: str,
    confirmation: str,
    details_title: str,
    details: list[tuple[str, str, str | None]],
    status_line: str,
    next_steps: str,
    closing: str = "",
) -> str:
    """Render any workflow's final response with consistent hierarchy and spacing.

    `details` is a list of `(emoji, label, value)` tuples. Empty/None values are omitted.
    """
    is_ta = lang == "ta"
    rows = [
        f"{emoji} {label}: *{val.strip()}*"
        for emoji, label, val in details
        if val and str(val).strip()
    ]

    parts = [f"✅ *{confirmation.strip()}*"]

    if rows:
        parts.append(
            f"📋 *{details_title.strip()}*\n\n"
            f"{_DIVIDER}\n\n"
            + "\n\n".join(rows)
            + f"\n\n{_DIVIDER}"
        )

    parts.append(status_line.strip())

    if next_steps.strip():
        next_hdr = "📌 *அடுத்த கட்டம்*" if is_ta else "📌 *Next Steps*"
        parts.append(f"{next_hdr}\n{next_steps.strip()}")

    if closing.strip():
        parts.append(closing.strip())

    return "\n\n".join(parts)


def format_complaint_final(
    *,
    lang: str,
    complaint_id: str,
    category: str,
    district: str,
    village: str,
    description: str,
) -> str:
    is_ta = lang == "ta"
    return build_final_response(
        lang=lang,
        confirmation=(
            "உங்கள் புகார் வெற்றிகரமாகப் பதிவு செய்யப்பட்டது!"
            if is_ta
            else "Your complaint has been successfully registered!"
        ),
        details_title="புகார் விவரங்கள்" if is_ta else "COMPLAINT DETAILS",
        details=[
            ("🆔", "புகார் எண்" if is_ta else "Complaint ID", f"#{complaint_id}"),
            ("📂", "வகை" if is_ta else "Category", category),
            ("📍", "மாவட்டம்" if is_ta else "District", district),
            ("🏡", "கிராமம்" if is_ta else "Village", village),
            ("📝", "விவரம்" if is_ta else "Description", description),
        ],
        status_line=(
            "🟡 *நிலை:* பதிவு செய்யப்பட்டது"
            if is_ta
            else "🟡 *Status:* Submitted"
        ),
        next_steps=(
            "எங்கள் வேளாண் துறை குழு உங்கள் புகாரை விரைவில் பரிசீலிக்கும். புகார் நிலையை அறிய உங்கள் புகார் எண்ணைப் பயன்படுத்தலாம்."
            if is_ta
            else "Our agriculture support team will review your complaint. You can use your Complaint ID to check its status anytime."
        ),
        closing=(
            "🌾 உழவர் உதவி மையத்தைத் தொடர்பு கொண்டதற்கு நன்றி."
            if is_ta
            else "🌾 Thank you for contacting the Farmer Assistance Platform."
        ),
    )


SCHEME_DETAILS: dict[str, dict[str, Any]] = {
    "pm_kisan": {
        "title_ta": "பிஎம்-கிசான் சம்மான் நிதி (PM-KISAN)",
        "title_en": "PM-KISAN Scheme",
        "about_ta": "தகுதியுள்ள விவசாயக் குடும்பங்களுக்கு ஆண்டுதோறும் நேரடி நிதியுதவி வழங்கும் மத்திய அரசுத் திட்டம்.",
        "about_en": "Central Government scheme providing direct income support to eligible farmer families.",
        "benefit_ta": "ஆண்டுக்கு ₹6,000 (₹2,000 வீதம் 3 தவணைகள்)",
        "benefit_en": "₹6,000/year (3 installments of ₹2,000)",
        "elig_ta": "சொந்த சாகுபடி நிலம் (பட்டா/சிட்டா) உள்ள விவசாயிகள் (e-KYC கட்டாயம்)",
        "elig_en": "Landholding farmer families with Patta/Chitta (e-KYC mandatory)",
        "docs_ta": "ஆதார் அட்டை, நிலப் பட்டா/சிட்டா, வங்கி கணக்குப் புத்தகம்",
        "docs_en": "Aadhaar Card, Land Patta/Chitta, Bank Passbook",
        "steps_ta": "1. pmkisan.gov.in அல்லது இ-சேவை மையம் செல்லவும்.\n2. புதிய விவசாயி பதிவு (New Farmer Registration) செய்யவும்.\n3. e-KYC சரிபார்ப்பை முடிக்கவும்.",
        "steps_en": "1. Visit pmkisan.gov.in or nearest CSC center.\n2. Select New Farmer Registration.\n3. Complete Aadhaar & e-KYC verification.",
        "url": "https://pmkisan.gov.in/",
    },
    "pmfby": {
        "title_ta": "பிரதமர் பயிர் காப்பீட்டுத் திட்டம் (PMFBY)",
        "title_en": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "about_ta": "வறட்சி, வெள்ளம் மற்றும் புயல் சேதங்களிலிருந்து பயிர்களுக்குப் பாதுகாப்பு அளிக்கும் காப்பீட்டுத் திட்டம்.",
        "about_en": "Crop insurance protecting farmers against drought, flood, storm, and yield loss.",
        "benefit_ta": "காரீப் 2% மற்றும் ரபி 1.5% பிரிமியம் மட்டும்",
        "benefit_en": "Farmer premium capped at 2% (Kharif) and 1.5% (Rabi)",
        "elig_ta": "அறிவிக்கப்பட்ட பயிர்களைச் சாகுபடி செய்யும் அனைத்து விவசாயிகள்",
        "elig_en": "All farmers including tenant farmers growing notified crops",
        "docs_ta": "ஆதார் அட்டை, சிட்டா / அடங்கல், வங்கி கணக்குப் புத்தகம்",
        "docs_en": "Aadhaar Card, Chitta / Adangal, Bank Passbook",
        "steps_ta": "1. காலக்கெடுவுக்குள் கூட்டுறவு சங்கம் (PACS), வங்கி அல்லது இ-சேவை மையம் செல்லவும்.\n2. பயிர் மற்றும் நில விவரங்களைப் பதிவு செய்து ரசீது பெறவும்.",
        "steps_en": "1. Visit PACS, bank, or CSC before cut-off date.\n2. Register crop & land details and save receipt.",
        "url": "https://pmfby.gov.in/",
    },
    "kcc": {
        "title_ta": "கிசான் கிரெடிட் கார்டு (KCC)",
        "title_en": "Kisan Credit Card (KCC)",
        "about_ta": "விதை, உரம் மற்றும் சாகுபடி செலவுகளுக்குக் குறைந்த வட்டியில் பயிர்க்கடன் வழங்கும் திட்டம்.",
        "about_en": "Low-interest working capital credit for seeds, fertilizers, and farm operations.",
        "benefit_ta": "சரியான நேரத்தில் திருப்பிச் செலுத்தினால் சுமார் 4% வட்டிச் சலுகை",
        "benefit_en": "Effective ~4% interest rate with prompt repayment subvention",
        "elig_ta": "சொந்த நிலம், குத்தகை மற்றும் கால்நடை/மீன்வளர்ப்பு விவசாயிகள்",
        "elig_en": "Owner cultivators, tenant farmers, and allied dairy/fisheries farmers",
        "docs_ta": "ஆதார் அட்டை, பட்டா / சிட்டா, புகைப்படம்",
        "docs_en": "Aadhaar Card, Patta / Chitta, Passport Photo",
        "steps_ta": "1. அருகிலுள்ள வங்கி அல்லது கூட்டுறவு சங்கம் (PACS) செல்லவும்.\n2. ஆவணங்களுடன் KCC படிவத்தைச் சமர்ப்பிக்கவும்.",
        "steps_en": "1. Visit nearest bank or PACS.\n2. Submit KCC application with KYC and land records.",
        "url": "https://www.myscheme.gov.in/schemes/kcc",
    },
    "drip_subsidy": {
        "title_ta": "நுண்ணீர் பாசன மானியம் (PMKSY)",
        "title_en": "Micro-Irrigation Subsidy (PMKSY)",
        "about_ta": "தண்ணீரைச் சேமிக்கச் சொட்டுநீர் மற்றும் தெளிப்புநீர் பாசனம் அமைக்க வழங்கப்படும் அரசு மானியம்.",
        "about_en": "Government subsidy to install drip and sprinkler irrigation systems.",
        "benefit_ta": "சிறு/குறு விவசாயிகளுக்கு 100% வரை; பிறருக்கு 75% வரை மானியம்",
        "benefit_en": "Up to 100% subsidy for small/marginal farmers; up to 75% for others",
        "elig_ta": "சொந்த நிலம் மற்றும் கிணறு / போர்வெல் உள்ள தமிழ்நாடு விவசாயிகள்",
        "elig_en": "Tamil Nadu farmers with land records and borewell/well source",
        "docs_ta": "ஆதார், பட்டா, சிட்டா, அடங்கல், FMB வரைபடம்",
        "docs_en": "Aadhaar, Patta, Chitta, Adangal, FMB Sketch",
        "steps_ta": "1. உழவன் (Uzhavan) செயலி அல்லது tnhorticulture.tn.gov.in தளத்தில் பதிவு செய்யவும்.\n2. வட்டார தோட்டக்கலை அலுவலகத்தில் ஆவணங்களைச் சரிபார்க்கவும்.",
        "steps_en": "1. Register on Uzhavan App or tnhorticulture.tn.gov.in.\n2. Verify documents at block Horticulture office.",
        "url": "https://tnhorticulture.tn.gov.in/",
    },
}


def format_scheme_response(scheme_key: str, lang: str = "ta") -> str:
    s = SCHEME_DETAILS.get(scheme_key, SCHEME_DETAILS["pm_kisan"])
    is_ta = lang == "ta"
    return build_final_response(
        lang=lang,
        confirmation=(
            "தேர்வு செய்யப்பட்ட அரசு திட்ட விவரம் தயாராக உள்ளது!"
            if is_ta
            else "Government scheme details retrieved!"
        ),
        details_title=s["title_ta"] if is_ta else s["title_en"],
        details=[
            ("📌", "விளக்கம்" if is_ta else "Overview", s["about_ta"] if is_ta else s["about_en"]),
            ("💰", "முக்கிய பயன்" if is_ta else "Key Benefit", s["benefit_ta"] if is_ta else s["benefit_en"]),
            ("👨‍🌾", "தகுதி" if is_ta else "Eligibility", s["elig_ta"] if is_ta else s["elig_en"]),
            ("📄", "தேவையான ஆவணங்கள்" if is_ta else "Documents", s["docs_ta"] if is_ta else s["docs_en"]),
            ("🔗", "அதிகாரப்பூர்வ தளம்" if is_ta else "Official Portal", s["url"]),
        ],
        status_line=(
            "🟢 *நிலை:* சரிபார்க்கப்பட்ட அரசு திட்ட தகவல்"
            if is_ta
            else "🟢 *Status:* Verified Official Scheme Info"
        ),
        next_steps=s["steps_ta"] if is_ta else s["steps_en"],
        closing=(
            "ℹ️ விதிமுறைகள் மற்றும் காலக்கெடுவை அதிகாரப்பூர்வ தளத்தில் உறுதிப்படுத்தவும்."
            if is_ta
            else "ℹ️ Verify current deadlines and norms on the official portal."
        ),
    )


def format_crop_topic_response(manual: dict[str, Any], topic_key: str, topic_label: str, lang: str = "ta") -> str:
    is_ta = lang == "ta"
    crop_name = manual["name_ta"] if is_ta else manual["name_en"]
    val = manual.get(topic_key) or manual.get("disease_mgmt") or ""
    return build_final_response(
        lang=lang,
        confirmation=(
            f"{crop_name} பயிர் வழிகாட்டி தகவல் தயாராக உள்ளது!"
            if is_ta
            else f"{crop_name} cultivation guide retrieved!"
        ),
        details_title="பயிர் களஞ்சியம் விவரம்" if is_ta else "CROP GUIDE DETAILS",
        details=[
            ("🌱", "பயிர்" if is_ta else "Crop", crop_name),
            ("📌", "தலைப்பு" if is_ta else "Topic", topic_label),
            ("📝", "பரிந்துரை" if is_ta else "Guidance", val),
            ("🧪", "ஏற்ற மண் pH" if is_ta else "Ideal Soil pH", manual.get("soil_ph")),
            ("🌦️", "தட்பவெப்பநிலை" if is_ta else "Climate", manual.get("climate")),
        ],
        status_line=(
            "🟢 *நிலை:* வேளாண் வழிகாட்டி தகவல்"
            if is_ta
            else "🟢 *Status:* Verified Agronomic Guide"
        ),
        next_steps=(
            "உங்கள் மாவட்ட மண் பரிசோதனை மற்றும் வட்டார வேளாண் அலுவலக ஆலோசனைப்படி அளவுகளைப் பின்பற்றவும்."
            if is_ta
            else "Adjust exact dosages using your Soil Health Card and local KVK/AO guidance."
        ),
        closing="🌾 வேறு தலைப்பைப் பார்க்க 'பின்செல்' பொத்தானை அழுத்தவும்." if is_ta else "🌾 Tap 'Back' to view another topic.",
    )


def split_long_whatsapp_messages(text: str, limit: int = 3600) -> list[str]:
    """Divide extensive responses cleanly at paragraph boundaries instead of truncating."""
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    current = ""
    for para in text.split("\n\n"):
        candidate = f"{current}\n\n{para}".strip() if current else para
        if len(candidate) <= limit:
            current = candidate
        else:
            if current:
                parts.append(current)
            current = para[:limit]
    if current:
        parts.append(current)
    return parts
